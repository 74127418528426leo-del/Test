// Single-thread, batch-one, causal SmolLM2-135M CPU inference from exact archives.
#include "direct.hpp"
#include <cstdio>
#include <chrono>
#include <fstream>
#include <iostream>
#include <iomanip>
#include <sstream>

namespace {
using namespace direct;
using clock_type=std::chrono::steady_clock;
double elapsed(clock_type::time_point start) {
    return std::chrono::duration<double>(clock_type::now()-start).count();
}

void rms(const float* x, const float* w,float* y) {
    const float factor=1.f/std::sqrt(dot(x,x,D)/D+1e-5f);
    for(unsigned j=0;j<D;++j) y[j]=w[j]*(x[j]*factor);
}
void rotate(float* row,const float* cosine,const float* sine) {
    for(int j=0;j<32;++j) {
        const float a=row[j], b=row[j+32];
        row[j]=a*cosine[j]-b*sine[j];
        row[j+32]=b*cosine[j]+a*sine[j];
    }
}

struct Decoder {
    Store weights;
    int context;
    std::vector<float> cache, scores, logits;
    float freq[32];
    Decoder(Mode how,const char* path, int maxctx):weights(how,path),context(maxctx),
        cache(L*2*192*maxctx),scores(maxctx),logits(V) {
        for(unsigned j=0;j<32;++j) freq[j]=1.f/std::pow(100000.f,float(j)/32);
    }
    int step(int id,int t,bool project=true) {
        require(id>=0 && id<int(V) && t>=0 && t<context);
        alignas(64) float x[D], h[D], q[D], mix[D], gate[M], up[M], cs[32],sn[32];
        weights.embedding(unsigned(id),x);
        for(unsigned j=0;j<32;++j) {
            const float angle=t*freq[j];
            cs[j]=std::cos(angle);sn[j]=std::sin(angle);
        }
        for(unsigned i=0;i<L;++i) {
            int b=49+int(i)*9;
            rms(x,weights.norm(b),h);
            float* keys=cache.data()+i*context*384;
            float* values=keys+context*192;
            weights.matrix(b+2,D,h,q);
            weights.matrix(b+3,D,h,keys+t*192);
            weights.matrix(b+4,D,h,values+t*192);
            for(int j=0;j<3;++j) rotate(keys+t*192+j*64,cs,sn);
            for(int j=0;j<9;++j) {
                float* query=q+j*64;
                rotate(query,cs,sn);
                const int head=(j/3)*64;
                float max_score=-INFINITY;
                for(int s=0;s<=t;++s) {
                    scores[s]=dot(query,keys+192*s+head,64)*.125f;
                    max_score=std::max(max_score,scores[s]);
                }
                float denom=0;
                for(int s=0;s<=t;++s) {
                    scores[s]=std::exp(scores[s]-max_score);
                    denom+=scores[s];
                }
                float* out=mix+64*j;
                std::fill_n(out,64,0.f);
                for(int s=0;s<=t;++s) {
                    const float p=scores[s]/denom;
                    const float* val=values+192*s+head;
                    for(int d=0;d<64;d++) out[d]+=val[d]*p;
                }
            }
            weights.matrix(b+5,D,mix,h);
            for(unsigned j=0;j<D;++j) x[j]+=h[j];
            rms(x,weights.norm(b+1),h);
            weights.matrix(b+6,D,h,up);
            weights.matrix(b+7,D,h,gate);
            for(unsigned j=0;j<M;++j) gate[j]=gate[j]*(1.f/(1.f+std::exp(-gate[j])))*up[j];
            weights.matrix(b+8,M,gate,h);
            for(unsigned j=0;j<D;++j) x[j]+=h[j];
        }
        if(!project) return -1;
        rms(x,weights.norm(48),h);
        for(int tile=0;tile<48;++tile) weights.matrix(tile,D,h,logits.data()+tile*1024);
        return int(std::max_element(logits.begin(),logits.end())-logits.begin());
    }
};

long memory(const std::string& target) {
    std::ifstream f("/proc/self/status");
    std::string s;
    while(std::getline(f,s)) if(s.rfind(target+":",0)==0) {
        std::istringstream in(s.substr(target.size()+1));long result=0;in>>result;return result;
    }
    throw std::runtime_error("Linux process metrics unavailable");
}

template<class T> void array(const std::vector<T>& a) {
    std::cout<<"[";
    for(size_t i=0;i<a.size();++i) std::cout<<(i?",":"")<<a[i];
    std::cout<<"]";
}

int execute(int argc, char** argv) {
    if(argc!=7) throw std::runtime_error("usage: engine MODE ARCHIVE INPUT_IDS NEW_TOKENS REPEATS LOGITS_OR_DASH");
    std::string name=argv[1];
    Mode mode;
    if(name=="dense")mode=Mode::dense;
    else if(name=="bf16")mode=Mode::bf16;
    else if(name=="packed")mode=Mode::packed;
    else if(name=="stream")mode=Mode::stream;
    else throw std::runtime_error("unknown mode");
    std::ifstream input(argv[3]);
    std::vector<int> ids;
    int id;
    while(input>>id) {require(id>=0 && id<int(V) && ids.size()<8192);ids.push_back(id);}
    const int generate=std::stoi(argv[4]), repeats=std::stoi(argv[5]);
    require(input.eof() && !ids.empty() && generate>=0 && generate<=8192 &&
            ids.size()+generate<=8192 && repeats>=0 && repeats<=100);
    const auto begin=clock_type::now();
    Decoder net(mode,argv[2],int(ids.size())+generate);
    const double setup=elapsed(begin);
    const long load_kib=memory("VmRSS");
    const bool dump=std::string(argv[6])!="-";
    std::vector<double> times;
    std::vector<int> predicted;
    // Untimed pass captures scores for independent equality checks.
    std::ofstream scores;
    if(dump) {scores.open(argv[6],std::ios::binary); if(!scores)throw std::runtime_error("score output");}
    auto run=[&](bool warm) {
        int next=0;
        const int n=int(ids.size())+std::max(0,generate-1);
        int ix=0;
        for(int j=0;j<n;++j) {
            bool need=generate==0 || j>=int(ids.size())-1;
            next=net.step(j<int(ids.size())?ids[j]:next,j,need);
            if(need) {
                if(warm) {
                    if(dump) scores.write(reinterpret_cast<char*>(net.logits.data()),V*sizeof(float));
                    predicted.push_back(next);
                } else if(next!=predicted.at(ix)) throw std::runtime_error("nondeterministic result");
                ++ix;
            }
        }
    };
    run(true);
    if(dump) {scores.close(); if(!scores) throw std::runtime_error("score write");}
    const auto before=net.weights.io;
    for(int i=0;i<repeats;++i) {
        auto t=clock_type::now();
        run(false);
        times.push_back(elapsed(t));
    }
    std::cout<<std::setprecision(12)<<"{\"mode\":\""<<name<<"\",\"load_seconds\":"<<setup
             <<",\"rss_loaded_kib\":"<<load_kib<<",\"peak_kib\":"<<memory("VmHWM")
             <<",\"rss_end_kib\":"<<memory("VmRSS")<<",\"weight_bytes\":"<<net.weights.active_bytes
             <<",\"read_bytes_per_pass\":"<<(repeats?(net.weights.io-before)/repeats:0)
             <<",\"seconds\":";
    array(times);std::cout<<",\"ids\":";array(predicted);std::cout<<"}\n";
    return 0;
}
}
int main(int argc,char** argv) {
    try {return execute(argc,argv);}
    catch(const std::exception& e){std::cerr<<e.what()<<"\n";return 1;}
}
