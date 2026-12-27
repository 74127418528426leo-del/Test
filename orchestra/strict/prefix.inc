// Net methods. A known prefix can be traversed layer by layer. Keys for
// future positions are outside every attention view, even within a chunk.
// This path is never used to predict two unknown output tokens at once.
static constexpr int span=8;
struct alignas(64) PrefixRow {
    float x[D],q[D],y[D],up[M],gate[M];
    Tensor hidden,h,cs,sn;
};

using Inputs=std::array<const float*,span>;
using Outputs=std::array<float*,span>;

void share(int k, int count, const Inputs& input,const Outputs& output, int cols=D) {
    auto &b=store.blocks[k];
    int rows=int(b.info.n)/cols;
    if(tiled_layout()){
        for(int j=0;j<count;j++)project(k,input[j],output[j],cols);
        return;
    }
    int groups=rows/(wide?fusion::R:B);
    #pragma omp parallel for if(threads>1) num_threads(threads) schedule(static)
    for(int ix=0;ix<groups;ix++){
#if defined(__AVX512BW__) && defined(__AVX512DQ__)
        if(wide){
            for(int j=0;j<count;j++)rotated[k].group(ix,input[j],output[j]);
        }else
#endif
        {
            int j=0;
            for(;j+1<count;j+=2)
                pair_group(panel[k],ix,input[j],input[j+1],output[j],output[j+1]);
            if(j<count)panel[k].group(ix,input[j],output[j]);
        }
    }
}

// Compute only the requested scores. For generation that is the last
// position of the prompt. For scoring each row contributes a full vector.
void prefix(const int* ids,int start,int count,int from,float* scores){
    require(kind==Kind::fused&&count>0&&count<=span&&start>=0&&start+count<=cap);
    require(from>=0&&from<=count);
    PrefixRow rows[span];
    Inputs input{};
    Outputs q{},y{},ka{},va{},up{},gate{},out{};
    for(int j=0;j<count;j++){
        require(ids[j]>=0&&ids[j]<int(V));
        auto& r=rows[j];
        embedding(ids[j],r.x);
        r.hidden=at::from_blob(r.x,{1,1,D},at::kFloat);
        auto a=inv*float(start+j);
        auto angle=at::cat({a,a});
        r.cs=at::cos(angle);
        r.sn=at::sin(angle);
        q[j]=r.q;y[j]=r.y;up[j]=r.up;gate[j]=r.gate;
    }
    for(int layer=0;layer<int(L);layer++){
        int k=49+9*layer;
        float* keys=kv.data()+size_t(layer)*384*cap;
        float* values=keys+192*cap;
        for(int j=0;j<count;j++){
            auto& r=rows[j];
            r.h=rms(r.hidden,k);
            input[j]=r.h.data_ptr<float>();
            ka[j]=keys+(start+j)*192;
            va[j]=values+(start+j)*192;
        }
        share(k+2,count,input,q);
        share(k+3,count,input,ka);
        share(k+4,count,input,va);
        for(int j=0;j<count;j++){
            const int t=start+j;
            auto& r=rows[j];
            auto c=r.cs.data_ptr<float>(),s=r.sn.data_ptr<float>();
            for(int h=0;h<3;h++)rotate(ka[j]+64*h,c,s);
            for(int h=0;h<9;h++)rotate(q[j]+64*h,c,s);
            auto heads=[t](float* data){
                return at::from_blob(data,{t+1,3,64},at::kFloat).transpose(0,1)
                      .unsqueeze(1).expand({3,3,t+1,64}).reshape({9,t+1,64});
            };
            auto query=at::from_blob(q[j],{9,1,64},at::kFloat);
            auto dot=at::bmm(query,heads(keys).transpose(1,2))*.125f;
            r.h=at::bmm(at::softmax(dot,-1),heads(values));
            input[j]=r.h.data_ptr<float>();
        }
        share(k+5,count,input,y);
        for(int j=0;j<count;j++){
            auto& r=rows[j];
            for(unsigned d=0;d<D;d++)r.x[d]+=r.y[d];
            r.h=rms(r.hidden,k+1);
            input[j]=r.h.data_ptr<float>();
        }
        share(k+6,count,input,up);
        share(k+7,count,input,gate);
        for(int j=0;j<count;j++){
            auto act=at::silu(at::from_blob(gate[j],{M},at::kFloat));
            const auto v=act.data_ptr<float>();
            for(unsigned d=0;d<M;d++)up[j][d]*=v[d];
            input[j]=up[j];
        }
        share(k+8,count,input,y,M);
        for(int j=0;j<count;j++)for(unsigned d=0;d<D;d++)rows[j].x[d]+=y[j][d];
    }
    if(from==count)return;
    for(int j=from;j<count;j++){
        auto& r=rows[j];
        r.h=rms(r.hidden,48);
        input[j-from]=r.h.data_ptr<float>();
    }
    for(int i=0;i<48;i++){
        for(int j=0;j<count-from;j++)out[j]=scores+size_t(j)*V+1024*i;
        share(i,count-from,input,out);
    }
}
