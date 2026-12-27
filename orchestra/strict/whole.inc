// Net methods for the original framework's whole-prompt execution order.
// Materialize only the current FP32 matrix and release it after use.
// During greedy decoding, use the fast single-token projections.
bool vector_prompt=true;
Tensor prompt_linear(int k,const Tensor& x,int cols=D){
    auto& block=store.blocks[k];
    int rows=int(block.info.n)/cols;
    auto matrix=at::empty({rows,cols},at::kFloat);
    auto dst=matrix.data_ptr<float>();
    if(tiled_layout()){
        // The prompt needs a single FP32 matrix. Expand directly from the
        // compressed lanes into its final location and apply every correction.
        auto p=store.get(block);
        fusion::Pieces data(p,block.info.size,block.info.n);
        #pragma omp parallel num_threads(threads)
        {
            int id=omp_get_thread_num(),jobs=omp_get_num_threads();
            int groups=rows/fusion::R;
            int a=groups*id/jobs,b=groups*(id+1)/jobs,n=fusion::R*cols;
            auto patch=data.start(a*n);
            alignas(64) u16 tmp[fusion::R*M];
            for(int g=a;g<b;g++){
                data.rows(tmp,g*n,n,patch);
                for(int j=0;j<n;j+=8){
                    auto words=_mm_load_si128(reinterpret_cast<const __m128i*>(tmp+j));
                    _mm256_storeu_ps(dst+g*n+j,Sum::convert(words));
                }
            }
        }
    }else if(vector_prompt){
        int groups=rows/(wide?fusion::R:B);
        #pragma omp parallel for if(threads>1) num_threads(threads) schedule(static)
        for(int g=0;g<groups;g++){
#if defined(__AVX512BW__) && defined(__AVX512DQ__)
            if(kind==Kind::stripe)stripe[k].unpack(g,dst+g*stripe[k].height()*cols);
            else if(wide)unrotate(rotated[k],g,dst);
            else
#endif
            unpanel(panel[k],g,dst);
        }
    }else{
        #pragma omp parallel for if(threads>1) num_threads(threads) schedule(static)
        for(int r=0;r<rows;r++){
#if defined(__AVX512BW__) && defined(__AVX512DQ__)
            if(wide)rotated[k].embedding(r,dst+r*cols);
            else
#endif
            panel[k].embedding(r,dst+r*cols);
        }
    }
    return at::linear(x,matrix);
}

int whole(const std::vector<int>& ids){
    const int n=int(ids.size());
    require((kind==Kind::fused||kind==Kind::stripe||kind==Kind::window)&&n>=1&&n<=cap&&n<=512);
    if(n==1)return step(ids[0],0,true);
    auto x=at::empty({1,n,D},at::kFloat);
    for(int i=0;i<n;i++)embedding(ids[i],x.data_ptr<float>()+D*i);
    auto t=at::arange(n,at::TensorOptions().dtype(at::kFloat)).reshape({n,1});
    auto f=t*inv;
    auto angles=at::cat({f,f},1);
    auto cs=at::cos(angles),sn=at::sin(angles);
    auto mask=at::full({n,n},-std::numeric_limits<float>::max(),at::kFloat).triu(1);
    for(int layer=0;layer<int(L);layer++){
        int k=49+9*layer;
        auto h=rms(x,k);
        auto query=prompt_linear(k+2,h);
        auto key=prompt_linear(k+3,h);
        auto value=prompt_linear(k+4,h);
        for(int i=0;i<n;i++){
            auto c=cs.data_ptr<float>()+i*64;
            auto s=sn.data_ptr<float>()+i*64;
            for(int j=0;j<9;j++)rotate(query.data_ptr<float>()+i*D+j*64,c,s);
            for(int j=0;j<3;j++)rotate(key.data_ptr<float>()+i*192+j*64,c,s);
        }
        auto keys=kv.data()+size_t(layer)*384*cap;
        std::copy_n(key.data_ptr<float>(),192*n,keys);
        std::copy_n(value.data_ptr<float>(),192*n,keys+192*cap);
        auto heads=[n](const Tensor& v){
            return v.view({n,3,64}).transpose(0,1).unsqueeze(1)
                .expand({3,3,n,64}).reshape({9,n,64});
        };
        auto q=query.view({n,9,64}).transpose(0,1);
        auto scores=at::bmm(q,heads(key).transpose(1,2))*.125f+mask;
        auto mix=at::bmm(at::softmax(scores,-1),heads(value)).transpose(0,1).contiguous();
        x=x+prompt_linear(k+5,mix.view({1,n,D}));
        auto mid=rms(x,k+1);
        auto up=prompt_linear(k+6,mid);
        auto gate=prompt_linear(k+7,mid);
        x=x+prompt_linear(k+8,at::silu(gate)*up,M);
    }
    auto final=rms(x,48);
    vocabulary(final.data_ptr<float>()+D*(n-1));
    for(float v:logits)require(std::isfinite(v));
    return int(std::max_element(logits.begin(),logits.end())-logits.begin());
}
