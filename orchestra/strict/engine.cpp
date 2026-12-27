// Single-sequence incremental decoding. Run through the verified launcher.
#include "stream.hpp"
#include "integrity.hpp"
#include "wide.hpp"
#include "reuse.hpp"
#include "unpanel.hpp"
#include "../fusion/fused.hpp"
#include "../fusion/stripe.hpp"
#include <ATen/ATen.h>
#include <ATen/Parallel.h>
#include <c10/core/InferenceMode.h>
#include <chrono>
#include <fstream>
#include <iostream>
#include <exception>
#include <iomanip>
#include <sstream>
#include <omp.h>

namespace {
using namespace strict;
using at::Tensor;
using Clock=std::chrono::steady_clock;
double elapsed(Clock::time_point start){
    return std::chrono::duration<double>(Clock::now()-start).count();
}
long peak(){
    std::ifstream f("/proc/self/status");
    std::string line;
    while(std::getline(f,line))if(line.rfind("VmHWM:",0)==0)
        return std::stol(line.substr(6));
    throw std::runtime_error("Linux peak RSS unavailable");
}
enum class Kind {control,bf16,packed,stream,fused,tiled,window,stripe};

struct Net {
    Store store;
    std::array<Panel,N> panel;
    std::array<Tensor,N> norm,dense;
    Kind kind;
    bool wide=false;
#if defined(__AVX512BW__) && defined(__AVX512DQ__)
    std::array<fusion::Aligned,N> rotated;
    std::array<fusion::Stripe,N> stripe;
#endif
    bool rotated_layout() const{
#if defined(__AVX512BW__) && defined(__AVX512DQ__)
        return wide && kind==Kind::fused;
#else
        return false;
#endif
    }
    bool tiled_layout() const{
        return kind==Kind::tiled||kind==Kind::window||
               (wide&&kind==Kind::fused&&!rotated_layout());
    }
    int threads,cap;
    uint64_t bytes=0;
    Tensor inv;
    std::vector<float> kv,logits;
    Integrity* proof;
    #include "load.inc"
    Net(const char* path,Kind how,int jobs,int limit,bool concurrent,Integrity* verify):
      store(Mode::stream,path),kind(how),threads(jobs),cap(limit),
      kv(size_t(L)*384*cap),logits(V),proof(verify) {
        if(proof)proof->norms(store);
        auto f=at::arange(0,64,2,at::TensorOptions().dtype(at::kFloat))/64.f;
        inv=at::reciprocal(at::pow(100000.,f));
#if !defined(__AVX512BW__) || !defined(__AVX512DQ__)
        if(kind==Kind::stripe)throw std::runtime_error("stripe requires AVX-512 BW and DQ");
#endif
        if(kind!=Kind::control)wide=detect_order();
#if defined(__AVX512BW__) && defined(__AVX512DQ__)
        if(kind==Kind::stripe&&concurrent){
            parallel_stripes();
            return;
        }
#endif
        for(unsigned i=0;i<N;++i){
            auto &b=store.blocks[i];
            const auto count=b.info.n;
            if(count==D) {
                norm[i]=at::from_blob(b.fp.data(),{D},at::kFloat);
                bytes+=D*4;
            } else if(kind!=Kind::stream&&kind!=Kind::window) {
                int cols=i>=49&&((i-49)%9==8)?M:D;
                int rows=int(count)/cols;
                decode(store.get(b),b.info.size,store.temp.data(),count);
                if(proof)proof->record(i,store.temp.data(),count);
                if(kind==Kind::control){
                    dense[i]=at::empty({rows,cols},at::kFloat);
                    auto p=dense[i].data_ptr<float>();
                    for(unsigned j=0;j<count;j++)p[j]=expand(store.temp[j]);
                    bytes+=count*4;
                }
#if defined(__AVX512BW__) && defined(__AVX512DQ__)
                else if(kind==Kind::stripe){
                    stripe[i].build(store.temp.data(),rows,cols,wide);
                    bytes+=stripe[i].size();
                }
                else if(rotated_layout()){
                    rotated[i].build(store.temp.data(),rows,cols);
                    bytes+=rotated[i].size();
                }
#endif
                else if(wide||kind==Kind::tiled){
                    if(kind==Kind::bf16){
                        b.bf.assign(store.temp.begin(),store.temp.begin()+count);
                        bytes+=count*2;
                    }else{
                        auto lanes=encode(store.temp.data(),count,2);
                        std::vector<u16> proof(count);
                        materialize(lanes.data(),lanes.size(),proof.data(),count);
                        require(std::equal(proof.begin(),proof.end(),store.temp.begin()));
                        b.data.assign(lanes.begin(),lanes.end());
                        b.info.size=u32(b.data.size());
                        bytes+=b.data.size();
                    }
                }else{
                    panel[i].build(store.temp.data(),rows,cols,how==Kind::packed||how==Kind::fused);
                    bytes+=panel[i].bytes();
                }
            }
        }
    }
    bool detect_order(){
        constexpr int rows=192,cols=576;
        auto& b=store.blocks[52];
        require(b.info.n==rows*cols);
        decode(store.get(b),b.info.size,store.temp.data(),b.info.n);
        auto w=at::empty({rows,cols},at::kFloat);
        auto p=w.data_ptr<float>();
        for(int j=0;j<rows*cols;++j)p[j]=expand(store.temp[j]);
        alignas(64) float x[cols],a[rows],v[rows];
        uint32_t seed=5813;
        for(float& value:x){
            seed=seed*1664525u+1013904223u;
            value=float(int(seed>>8)-8388608)*1.1920928955078125e-7f;
        }
        for(int i=0;i<rows;i+=8){
            stream_rows(store.temp.data()+i*cols,x,cols,a+i);
            wide_rows(store.temp.data()+i*cols,x,cols,v+i);
        }
        auto expected=at::linear(at::from_blob(x,{1,1,cols},at::kFloat),w);
        if(!std::memcmp(expected.data_ptr<float>(),a,rows*4))return false;
        if(!std::memcmp(expected.data_ptr<float>(),v,rows*4))return true;
        throw std::runtime_error("Unrecognized CPU reduction. Use reference mode.");
    }
    // A different BLAS implementation may use a different reduction.
    // Refuse the fast path if any actual trial projection differs.
    void check_order(){
        alignas(64) float x[M],actual[M];
        uint32_t seed=376627;
        for(auto& v:x){
            seed=1664525u*seed+1013904223u;
            v=float(int(seed>>8)-8388608)*1.1920928955078125e-7f;
        }
        for(int k:{0,51,52,55,57}){
            auto& block=store.blocks[k];
            int cols=k==57?M:D;
            int rows=int(block.info.n)/cols;
            project(k,x,actual,cols);
            decode(store.get(block),block.info.size,store.temp.data(),block.info.n);
            auto w=at::empty({rows,cols},at::kFloat);
            auto dst=w.data_ptr<float>();
            for(unsigned j=0;j<block.info.n;++j)dst[j]=expand(store.temp[j]);
            auto expected=at::linear(at::from_blob(x,{1,1,cols},at::kFloat),w);
            if(std::memcmp(expected.data_ptr<float>(),actual,size_t(rows)*4))
                throw std::runtime_error("CPU projection arithmetic differs. Use reference mode.");
        }
    }
    void embedding(int id,float* x){
        int slot=id/1024,row=id%1024;
        if(kind==Kind::control)std::copy_n(dense[slot].data_ptr<float>()+row*D,D,x);
#if defined(__AVX512BW__) && defined(__AVX512DQ__)
        else if(kind==Kind::stripe)stripe[slot].embedding(row,x);
        else if(rotated_layout())rotated[slot].embedding(row,x);
#endif
        else if(wide||tiled_layout()||kind==Kind::stream)store.embedding(id,x);
        else panel[slot].embedding(row,x);
    }
    void project(int k,const float* x,float* out,int cols=D){
        auto& b=store.blocks[k];
        int rows=int(b.info.n)/cols;
        if(kind==Kind::control) {
            auto a=at::from_blob(const_cast<float*>(x),{1,1,cols},at::kFloat);
            auto y=at::linear(a,dense[k]);
            std::copy_n(y.data_ptr<float>(),rows,out);
        }
#if defined(__AVX512BW__) && defined(__AVX512DQ__)
        else if(kind==Kind::stripe){
            const auto& p=stripe[k];
            int groups=rows/p.height();
            #pragma omp parallel for num_threads(threads) schedule(static)
            for(int ix=0;ix<groups;ix++)p.group(ix,x,out);
        }
        else if(rotated_layout()){
            const auto& p=rotated[k];
            if(threads==1)for(int ix=0;ix<rows/fusion::R;ix++)p.group(ix,x,out);
            else{
                #pragma omp parallel for num_threads(threads) schedule(static)
                for(int ix=0;ix<rows/fusion::R;ix++)p.group(ix,x,out);
            }
        }
#endif
        else if(tiled_layout()){
            auto p=store.get(b);
            if(p[b.info.size-1]!=2)throw std::runtime_error("tiled reader requires exact lane coding");
            fusion::Pieces data(p,b.info.size,b.info.n);
            const int groups=rows/fusion::R;
            if(threads==1)fusion::process(data,0,groups,cols,x,out,wide);
            else{
                #pragma omp parallel num_threads(threads)
                {
                    const int id=omp_get_thread_num(),jobs=omp_get_num_threads();
                    fusion::process(data,groups*id/jobs,groups*(id+1)/jobs,cols,x,out,wide);
                }
            }
        }
        else if(wide||kind==Kind::stream){
            const auto* data=b.bf.data();
            if(b.bf.empty()){
                materialize(store.get(b),b.info.size,store.temp.data(),b.info.n);
                data=store.temp.data();
            }
            #pragma omp parallel for if(threads>1) num_threads(threads) schedule(static)
            for(int r=0;r<rows;r+=8){
                if(wide)wide_rows(data+r*cols,x,cols,out+r);
                else stream_rows(data+r*cols,x,cols,out+r);
            }
        }else{
            const auto &p=panel[k];
            if(threads==1) for(int g=0;g<rows/B;g++)p.group(g,x,out);
            else{
                #pragma omp parallel for num_threads(threads) schedule(static)
                for(int g=0;g<rows/B;g++)p.group(g,x,out);
            }
        }
    }
    // The query, key and value projections read the same activation. So do
    // the MLP gate and up projection. Share one team launch per set without
    // ever combining partial sums from different workers.
    bool shared_groups()const{
        return threads>1&&(kind==Kind::stripe||(kind==Kind::fused&&(!wide||rotated_layout())));
    }
    void grouped(int k,const float* x,float* first,float* second,float* third=nullptr)const {
        int stride=wide?fusion::R:B;
        int a=third?D:M;
        int b=third?192:M;
        int n=(a+b+(third?b:0))/stride;
        #pragma omp parallel for num_threads(threads) schedule(static)
        for(int g=0;g<n;g++){
            int r=g*stride;
            int j=r<a?0:r<a+b?1:2;
            int row=j==0?r:j==1?r-a:r-a-b;
            float* out=j==0?first:j==1?second:third;
#if defined(__AVX512BW__) && defined(__AVX512DQ__)
            if(kind==Kind::stripe)stripe[k+j].group(row/stride,x,out);
            else if(wide)rotated[k+j].group(row/stride,x,out);
            else
#endif
            panel[k+j].group(row/stride,x,out);
        }
    }
    void vocabulary(const float* x){
        if(!shared_groups()){
            for(int i=0;i<48;i++)project(i,x,logits.data()+1024*i);
            return;
        }
        #pragma omp parallel for num_threads(threads) schedule(static)
        for(int tile=0;tile<48;tile++){
            float* out=logits.data()+tile*1024;
#if defined(__AVX512BW__) && defined(__AVX512DQ__)
            if(kind==Kind::stripe){
                const auto& p=stripe[tile];
                for(int ix=0;ix<1024/p.height();ix++)p.group(ix,x,out);
            }else if(wide){
                for(int ix=0;ix<1024/fusion::R;ix++)rotated[tile].group(ix,x,out);
            }else
#endif
            for(int ix=0;ix<1024/B;ix++)panel[tile].group(ix,x,out);
        }
    }
    Tensor rms(const Tensor& x,int layer) const {
        return (x*at::rsqrt(x.pow(2).mean(-1,true)+1e-5))*norm[layer];
    }
    static void rotate(float* r,const float* c,const float* s){
        for(int j=0;j<32;j++){
            float a=r[j],b=r[j+32];
            r[j]=a*c[j]-b*s[j];
            r[j+32]=b*c[j]+a*s[j];
        }
    }
    #include "prefix.inc"
    #include "whole.inc"
    int step(int id,int t,bool need){
        require(id>=0 && id<int(V) && t>=0 && t<cap);
        alignas(64) float x[D],q[D],y[D],gate[M],up[M];
        embedding(id,x);
        auto hidden=at::from_blob(x,{1,1,D},at::kFloat);
        auto angle=inv*float(t);
        auto angles=at::cat({angle,angle});
        auto cosines=at::cos(angles),sines=at::sin(angles);
        auto c=cosines.data_ptr<float>(),s=sines.data_ptr<float>();
        for(int layer=0;layer<int(L);layer++){
            int k=49+9*layer;
            auto h=rms(hidden,k);
            auto a=h.data_ptr<float>();
            float* keys=kv.data()+size_t(layer)*384*cap;
            float* values=keys+192*cap;
            if(shared_groups())grouped(k+2,a,q,keys+t*192,values+t*192);
            else{
                project(k+2,a,q);
                project(k+3,a,keys+t*192);
                project(k+4,a,values+t*192);
            }
            for(int j=0;j<3;j++)rotate(keys+t*192+64*j,c,s);
            for(int j=0;j<9;j++)rotate(q+64*j,c,s);
            auto repeat_heads=[t](float* base){
                return at::from_blob(base,{t+1,3,64},at::kFloat).transpose(0,1)
                    .unsqueeze(1).expand({3,3,t+1,64}).reshape({9,t+1,64});
            };
            auto query=at::from_blob(q,{9,1,64},at::kFloat);
            auto scores=at::bmm(query,repeat_heads(keys).transpose(1,2))*.125f;
            auto mix=at::bmm(at::softmax(scores,-1),repeat_heads(values));
            project(k+5,mix.data_ptr<float>(),y);
            for(unsigned j=0;j<D;++j)x[j]+=y[j];
            auto mid=rms(hidden,k+1);
            if(shared_groups())grouped(k+6,mid.data_ptr<float>(),up,gate);
            else{
                project(k+6,mid.data_ptr<float>(),up);
                project(k+7,mid.data_ptr<float>(),gate);
            }
            auto act=at::silu(at::from_blob(gate,{M},at::kFloat));
            const float* v=act.data_ptr<float>();
            for(unsigned j=0;j<M;++j)up[j]*=v[j];
            project(k+8,up,y,M);
            for(unsigned j=0;j<D;++j)x[j]+=y[j];
        }
        if(!need)return -1;
        auto last=rms(hidden,48);
        vocabulary(last.data_ptr<float>());
        for(float v:logits)require(std::isfinite(v));
        return int(std::max_element(logits.begin(),logits.end())-logits.begin());
    }
};

template<class T> void print(const std::vector<T>& v){
    std::cout<<"[";
    for(size_t i=0;i<v.size();++i)std::cout<<(i?",":"")<<v[i];
    std::cout<<"]";
}

int execute(int argc,char** argv){
    bool verify=argc==9&&std::string(argv[8])=="--verify-resident";
    if(argc!=8&&!verify)throw std::runtime_error("expected MODE ARCHIVE IDS NEW_TOKENS REPEATS DUMP_OR_DASH THREADS");
    c10::InferenceMode no_autograd;
    std::string mode=argv[1];
    if(verify&&mode!="whole"&&mode!="stripe"&&mode!="parallel")
        throw std::runtime_error("verification requires a whole-prompt resident reader");
    Kind kind;
    if(mode=="control")kind=Kind::control;
    else if(mode=="bf16")kind=Kind::bf16;
    else if(mode=="packed")kind=Kind::packed;
    else if(mode=="stream")kind=Kind::stream;
    else if(mode=="fused"||mode=="prefix"||mode=="whole"||mode=="scalar")kind=Kind::fused;
    else if(mode=="tiled")kind=Kind::tiled;
    else if(mode=="window"||mode=="paged")kind=Kind::window;
    else if(mode=="stripe"||mode=="parallel")kind=Kind::stripe;
    else throw std::runtime_error("unknown mode");
    int gen=std::stoi(argv[4]), reps=std::stoi(argv[5]),threads=std::stoi(argv[7]);
    require(threads>0 && threads<=16 && gen>=0 && gen<=512 && reps>=0 && reps<=32);
    std::ifstream ids(argv[3]);
    std::vector<std::vector<int>> all;
    std::string line;
    int cap=0;
    while(std::getline(ids,line)){
        std::istringstream s(line);
        std::vector<int> row;
        int n;
        while(s>>n){require(n>=0 && n<int(V) && row.size()<8192);row.push_back(n);}
        require(s.eof()&&!row.empty()&&row.size()+gen<=8192&&all.size()<64);
        cap=std::max(cap,int(row.size())+gen);
        all.push_back(row);
    }
    require(ids.eof()&&!all.empty());
    at::set_num_threads(threads);
    at::set_num_interop_threads(1);
    omp_set_dynamic(0);
    std::ofstream output;
    bool dump=std::string(argv[6])!="-";
    if(dump){output.open(argv[6],std::ios::binary);require(bool(output));}
    auto start=Clock::now();
    Integrity proof;
    Net net(argv[2],kind,threads,cap,mode=="parallel",verify?&proof:nullptr);
    if(verify)proof.verify();
    net.vector_prompt=mode!="scalar";
    if(kind!=Kind::control)net.check_order();
    std::vector<float> batch(mode=="prefix"?Net::span*V:0);
    double load=elapsed(start);
    std::cout<<std::setprecision(12)<<"{\"mode\":\""<<mode<<"\",\"threads\":"<<threads
        <<",\"reduction\":\""<<(kind==Kind::control?"aten":net.wide?"fused16":"separate4")<<"\""
        <<",\"rotated\":"<<(net.rotated_layout()?"true":"false")
        <<",\"shared_groups\":"<<(net.shared_groups()?"true":"false")
        <<",\"tiled\":"<<(net.tiled_layout()?"true":"false")
        <<",\"vector_bits\":"<<U*32<<",\"weights\":"<<net.bytes
        <<",\"verified_root\":\"" <<(verify?Integrity::expected:"")<<"\""
        <<",\"load_s\":"<<load<<",\"samples\":[";
    for(size_t i=0;i<all.size();++i){
        auto &input=all[i];
        int steps=int(input.size())+std::max(0,gen-1);
        std::vector<int> choices;
        std::vector<double> times;
        for(int r=0;r<=reps;++r){
            int next=0,j=0;
            auto record=[&](const float* scores){
                if(!r){
                    choices.push_back(next);
                    if(dump)output.write(reinterpret_cast<const char*>(scores),V*4);
                }else if(choices.at(j)!=next)throw std::runtime_error("token mismatch on repeat");
                j++;
            };
            start=Clock::now();
            int t=0;
            if(mode=="whole"||mode=="scalar"||mode=="stripe"||mode=="parallel"||mode=="paged"){
                require(gen>0);
                next=net.whole(input);
                record(net.logits.data());
                t=int(input.size());
            }else if(mode=="prefix"){
                while(t<int(input.size())){
                    const int count=std::min(Net::span,int(input.size())-t);
                    const int from=gen ? count-int(t+count==int(input.size())) : 0;
                    net.prefix(input.data()+t,t,count,from,batch.data());
                    for(int z=0;z<count-from;z++){
                        const float* values=batch.data()+z*V;
                        for(unsigned c=0;c<V;c++)require(std::isfinite(values[c]));
                        next=int(std::max_element(values,values+V)-values);
                        record(values);
                    }
                    t+=count;
                }
            }
            for(;t<steps;++t){
                bool need=!gen || t+1>=int(input.size());
                next=net.step(t<int(input.size())?input[t]:next,t,need);
                if(need)record(net.logits.data());
            }
            if(r)times.push_back(elapsed(start));
        }
        std::cout<<(i?",":"")<<"{\"ids\":";
        print(choices);std::cout<<",\"seconds\":";print(times);std::cout<<"}";
    }
    if(dump){output.close();require(bool(output));}
    std::cout<<"],\"peak_kib\":"<<peak()<<",\"read_bytes\":"<<net.store.io<<"}\n";
    return 0;
}
}
int main(int argc,char** argv){
    try{return execute(argc,argv);}
    catch(const std::exception& ex){std::cerr<<ex.what()<<"\n";return 1;}
}
