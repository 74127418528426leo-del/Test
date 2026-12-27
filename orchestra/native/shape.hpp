#pragma once
// Included in namespace tiles after the common rANS helpers.
// Generic probability model for BF16. No fitted model weights in the decoder.
// A shared scale for each row and column predicts magnitude. A column's
// signed mean predicts asymmetry. All predictors and exceptions travel in
// the tile. Only the encoder estimates scales with floating-point arithmetic.
namespace shape {
constexpr int first=-13,last=3, stride=8*(last-first+1), escape=stride*2;
constexpr int alphabet_size=escape+1, precision=16, norm=1<<precision;
constexpr int means=17;
constexpr u32 inv_scale[8]={1048576,961548,881744,808563,741455,679917,623487,571740};

// Smooth bell curve using only fixed-point integer operations. x is Q16.
// Return (1-x*x/1024)^512 in Q30 over [-32,32].
inline uint64_t bell(int x) {
    if(x<=-32*65536||x>=32*65536)return 0;
    const int64_t a=x;
    uint64_t v=(1ULL<<30)-uint64_t((a*a)>>12);
    for(int i=0;i<9;++i)v=(v*v+(1ULL<<29))>>30;
    return v;
}
struct Model {
    u32 cdf[alphabet_size+1];
    u16 start[2048];
    void init(int scale,int shift){
        uint64_t running=0,counts[alphabet_size];
        for(int j=0;j<escape;j++){
            const int k=j%stride,e=k/8+first;
            // Each bin describes the upper three explicit fraction bits.
            int mid=int((uint64_t(17+2*(k%8))*inv_scale[scale])>>(8-e));
            int x=(j>=stride?-mid:mid)-shift*16384;
            const auto mass=48*bell(x)+bell(x/2);
            counts[j]=(mass<<unsigned(e-first));
            running+=counts[j];
        }
        // Reserve a literal path for arbitrarily small, large or unusual words.
        counts[escape]=running/8192+1;
        running+=counts[escape];
        uint64_t seen=0;
        cdf[0]=0;
        for(int j=0;j<alphabet_size;j++){
            seen+=counts[j];
            auto t=(__uint128_t(seen)*(norm-alphabet_size)+running/2)/running;
            cdf[j+1]=u32(t)+j+1;
        }
        for(int j=0,k=0;j<2048;j++){
            while(cdf[k+1]<=u32(j*32))++k;
            start[j]=u16(k);
        }
    }
    unsigned symbol(u32 code) const {
        unsigned i=start[code>>5];
        while(cdf[i+1]<=code)++i;
        return i;
    }
};
struct Models {
    Model t[means][8];
    Models(){for(int m=0;m<means;++m)for(int s=0;s<8;++s)t[m][s].init(s,m);}
};
inline const Models& tables(){
    static const Models models;
    return models;
}
struct Stats {
    int rows,cols;
    Bytes row,col,mu;
    Stats(size_t n,int width):rows(int(n)/width),cols(width),row(rows),col(cols),mu(cols){}
    static u8 clip(double x) {
        return u8(128+int(std::round(std::clamp(x,-127.,127.))));
    }
    bool fit(const u16* w){
        std::vector<double> rr(rows),cc(cols),avg(cols);
        double power=0;
        for(int i=0;i<rows;i++) for(int j=0;j<cols;j++){
            const u16 a=w[i*cols+j];
            if(((a>>7)&255)==255)return false;
            u32 raw=u32(a)<<16;
            float f;std::memcpy(&f,&raw,4);
            const double z=f;
            avg[j]+=z;
            cc[j]+=z*z;
            rr[i]+=z*z;
            power+=z*z;
        }
        if(power<1e-40)return false;
        for(int i=0;i<rows;i++)
            row[i]=clip(4*std::log2(std::max(1.e-12,rr[i]*rows/power)));
        for(int j=0;j<cols;j++){
            const double mean=avg[j]/rows;
            double var=std::max(1.e-30,cc[j]/rows-mean*mean);
            col[j]=clip(4*std::log2(var));
            mu[j]=clip(std::clamp(4*mean/std::sqrt(var),-16.,16.));
        }
        return true;
    }
    struct Context { const Model* model; int offset; int flip; };
    Context get(int i,int j) const {
        const int scale=127*8+(int(row[i])-128)+(int(col[j])-128);
        const int m=int(mu[j])-128;
        return {&tables().t[std::abs(m)][scale%8],(scale/8+first)*8,m<0?0x8000:0};
    }
};

// Small signed scale arrays have a much narrower distribution than BF16.
inline void put_array(Bytes& out,const Bytes& a){
    Table counts{},start{};
    for(auto v:a)counts[v]++;
    const auto freq=normalize(counts);
    u32 cumulative=0;
    for(int i=0;i<256;i++)if(freq[i]){
        append(out,u8(i));append(out,u16(freq[i]));
        start[i]=cumulative;cumulative+=freq[i];
    }
    Bytes payload;
    u32 x=low;
    for(size_t i=a.size();i-->0;){
        u32 f=freq[a[i]];
        while(x>=((low>>bits)<<8)*f){payload.push_back(u8(x));x>>=8;}
        x=(x/f)*total+(x%f)+start[a[i]];
    }
    append(out,x);
    out.insert(out.end(),payload.rbegin(),payload.rend());
}
inline void read_array(Reader& in,Bytes& a){
    std::array<Entry,total> lut;
    u32 sum=0;
    int prev=-1;
    while(sum<total){
        auto val=in.read<u8>();auto f=in.read<u16>();
        require(val>prev&&f&&sum+f<=total);prev=val;
        for(u16 j=0;j<f;++j)lut[sum++]={f,j,val};
    }
    u32 x=in.read<u32>();require(x>=low&&x<(low<<8));
    for(auto& val:a){
        auto e=lut[x&(total-1)];
        val=u8(e.exponent);
        x=e.f*(x>>bits)+e.offset;
        while(x<low)x=(x<<8)|in.read<u8>();
    }
    require(x==low);
}
inline Bytes serialize(const u16* w,size_t n,const Stats& s){
    const int width=s.cols;
    Bytes stream;
    stream.reserve(n*4/5);
    u32 state[4]={low,low,low,low};
    for(int i=s.rows;i-->0;) for(int j=s.cols;j-->0;){
        const auto ctx=s.get(i,j);
        const int p=i*s.cols+j;
        const u16 word=w[p]^ctx.flip;
        int sym=((word&32767)>>4)-ctx.offset;
        if(sym<0||sym>=stride){
            sym=escape;
            stream.push_back(u8(word>>4));
            stream.push_back(u8(word>>12));
        }else if(word&32768)sym+=stride;
        const auto* c=ctx.model->cdf;
        const u32 f=c[sym+1]-c[sym];
        auto& x=state[p%4];
        while(x>=((low>>precision)<<8)*f){stream.push_back(u8(x));x>>=8;}
        x=((x/f)<<precision)+(x%f)+c[sym];
    }
    Bytes out;
    out.reserve(n/2+stream.size()+8192);
    append(out,u16(width));
    put_array(out,s.row);put_array(out,s.col);put_array(out,s.mu);
    const size_t pos=out.size();
    out.resize(pos+n/2);
    for(size_t i=0;i<n;i+=2)out[pos+i/2]=u8((w[i]&15)|((w[i+1]&15)<<4));
    for(auto x:state)append(out,x);
    out.insert(out.end(),stream.rbegin(),stream.rend());
    return out;
}
inline Bytes pack(const u16* w,size_t n,int width){
    if(n<65536||(width!=576&&width!=1536)||n%width)return {};
    Stats s(n,width);
    if(!s.fit(w))return {};
    return serialize(w,n,s);
}
inline void unpack(Reader& in,u16* w,size_t n){
    int width=in.read<u16>();
    require((width==576||width==1536)&&n>=65536&&n%width==0);
    Stats s(n,width);
    read_array(in,s.row);read_array(in,s.col);read_array(in,s.mu);
    for(auto v:s.mu)require(v>=112&&v<=144);
    auto* lowbits=in.take(n/2);
    u32 state[4];
    for(auto& x:state){x=in.read<u32>();require(x>=low&&x<(low<<8));}
    for(int i=0;i<s.rows;i++)for(int j=0;j<s.cols;j++){
        int p=i*s.cols+j;
        const auto ctx=s.get(i,j);
        auto& x=state[p%4];
        const auto code=x&(norm-1);
        const auto sym=ctx.model->symbol(code);
        const auto* c=ctx.model->cdf;
        x=(c[sym+1]-c[sym])*(x>>precision)+(code-c[sym]);
        while(x<low)x=(x<<8)|in.read<u8>();
        int top;
        if(sym==escape){
            top=int(in.read<u8>())<<8;
            top|=in.read<u8>();require(top<4096);
        }else{
            top=int(sym%stride)+ctx.offset;
            require(top>=0&&top<2048);
            if(sym>=stride)top+=2048;
        }
        w[p]=u16((((lowbits[p/2]>>(4*(p%2)))&15)|(top<<4))^ctx.flip);
    }
    for(auto a:state)require(a==low);
}
}
