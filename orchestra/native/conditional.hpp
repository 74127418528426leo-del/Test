#pragma once
// Included inside namespace tiles. A sequential probability model for matrices.
// Only previously decoded words, transmitted scale tables and the prior enter
// the prediction. All probability decisions and state updates use integers.
namespace conditional {
using shape::Stats;
using shape::stride;
using shape::escape;
using shape::alphabet_size;
constexpr int precision=20, total_mass=1<<precision, nmeans=33;
struct Density {
    u32 cdf[alphabet_size+1];
    u16 start[1024];
    void init(int scale,int shift){
        uint64_t running=0,mass[alphabet_size];
        for(int j=0;j<escape;j++){
            int k=j%stride,e=k/8+shape::first;
            int mid=int((uint64_t(17+2*(k%8))*shape::inv_scale[scale])>>(8-e));
            int x=(j>=stride?-mid:mid)-shift*16384;
            mass[j]=(48*shape::bell(x)+shape::bell(x/2))<<unsigned(e-shape::first);
            running+=mass[j];
        }
        mass[escape]=running/8192+1;
        running+=mass[escape];
        uint64_t seen=0;
        cdf[0]=0;
        for(int j=0;j<alphabet_size;j++){
            seen+=mass[j];
            cdf[j+1]=u32((__uint128_t(seen)*(total_mass-alphabet_size)+running/2)/running)+j+1;
        }
        for(int j=0,k=0;j<1024;j++){
            while(cdf[k+1]<=u32(j*1024))++k;
            start[j]=u16(k);
        }
    }
    int find(u32 code)const{
        int i=start[code>>10];
        while(cdf[i+1]<=code)++i;
        return i;
    }
};
struct Tables {
    Density data[nmeans][8];
    Tables(){for(int m=0;m<nmeans;m++)for(int s=0;s<8;s++)data[m][s].init(s,m);}
};
inline const Density& density(int shift,int frac){
    static const Tables tables;
    return tables.data[std::abs(shift)][frac];
}

// Numbers use 11 fraction bits unless noted. Round shifts toward +infinity
// on half ties using the arithmetic right shift on the supported x86 target.
static_assert((-3>>1)==-2);
inline int normalized(u16 w,int scale){
    const int exponent=(w>>7)&255;
    const int delta=exponent-scale/8;
    if(!exponent||delta < -15)return 0;
    int x=16383;
    if(delta<=2){
        const int shift=16-delta;
        const int mantissa=128+(w&127);
        x=int((uint64_t(mantissa)*shape::inv_scale[scale%8]+(1ULL<<(shift-1)))>>shift);
    }
    return (w&32768)?-x:x;
}
inline int log_scale(uint64_t variance){
    // Q20 variance. Round 4*log2(variance) to the nearest scale code.
    variance=std::clamp<uint64_t>(variance,1u<<12,1u<<28);
    int k=63-__builtin_clzll(variance);
    auto t=(variance<<20)>>k;
    return 4*(k-20)+(t>=1143480)+(t>=1359835)+(t>=1617125)+(t>=1923097);
}
struct Context{
    int scale,shift;
    int symbol(u16 word)const{
        int top=((word&32767)>>4)-((scale/8+shape::first)*8);
        if(top<0||top>=stride)return escape;
        return top+((((word>>15)!=0)!=(shift<0))?stride:0);
    }
    const Density& model()const{return density(shift,scale%8);}
    int recover(int sym) const{
        int top=sym%stride+(scale/8+shape::first)*8;
        require(top>=0&&top<2048);
        return top+(((sym>=stride)!=(shift<0))?2048:0);
    }
};

// LDL^T rank-one updates on the shorter dimension. At coordinate i the
// conditional mean only sees earlier coordinates. After the vector has been
// decoded, replay its residuals to update the triangular regression matrix.
// Sixteen padding elements per row let an unaligned tail run through
// without a scalar epilogue. These extra lanes are never used as predictors.
inline void advance(int32_t* dst,const int32_t* l,int ri,int i,int d){
#if defined(__AVX512F__) && !defined(ORCHESTRA_SCALAR_LDL)
    auto r=_mm512_set1_epi32(ri);
    for(int j=i+1;j<d;j+=16){
        auto t=_mm512_mullo_epi32(_mm512_loadu_si512(l+j),r);
        t=_mm512_srai_epi32(_mm512_add_epi32(t,_mm512_set1_epi32(32768)),16);
        _mm512_storeu_si512(dst+j,_mm512_add_epi32(_mm512_loadu_si512(dst+j),t));
    }
#else
    for(int j=i+1;j<d;j++)dst[j]+=(l[j]*ri+32768)>>16;
#endif
}

inline void update(int32_t* x,int32_t* l,int ri,int g,int i,int d){
#if defined(__AVX512F__) && !defined(ORCHESTRA_SCALAR_LDL)
    auto r=_mm512_set1_epi32(ri),gain=_mm512_set1_epi32(g);
    auto clip=[](__m512i v,int limit){
        return _mm512_max_epi32(_mm512_set1_epi32(-limit),_mm512_min_epi32(v,_mm512_set1_epi32(limit)));
    };
    for(int j=i+1;j<d;j+=16){
        auto prev=_mm512_loadu_si512(l+j);
        auto u=_mm512_mullo_epi32(prev,r);
        u=_mm512_srai_epi32(_mm512_add_epi32(u,_mm512_set1_epi32(32768)),16);
        auto tail=_mm512_sub_epi32(_mm512_loadu_si512(x+j),u);
        _mm512_storeu_si512(x+j,tail);
        auto change=_mm512_mullo_epi32(clip(tail,32767),gain);
        change=_mm512_srai_epi32(_mm512_add_epi32(change,_mm512_set1_epi32(4096)),13);
        _mm512_storeu_si512(l+j,clip(_mm512_add_epi32(prev,change),131071));
    }
#else
    for(int j=i+1;j<d;j++){
        x[j]-=(l[j]*ri+32768)>>16;
        int tail=std::clamp(x[j],-32767,32767);
        int change=(tail*g+4096)>>13;
        l[j]=std::clamp(l[j]+change,-131071,131071);
    }
#endif
}
struct Online {
    int d,prior;
    std::vector<int32_t> coeff,diag,x,est,res,gain;
    Online(int width,int lambda):d(width),prior(lambda),coeff(d*(d+16)),diag(d,lambda<<14),
        x(d+16),est(d+16),res(d),gain(d){}
    template<class Visit> void walk(const Stats& s,Visit&& visit){
        bool tr=s.rows<s.cols;
        for(int t=0;t<std::max(s.rows,s.cols);++t){
            std::fill(est.begin(),est.end(),0);
            int64_t a=1<<20;
            for(int i=0;i<d;i++){
                int r=tr?i:t,c=tr?t:i,p=r*s.cols+c;
                int scale=127*8+int(s.row[r])+int(s.col[c])-256;
                int intercept=(int(s.mu[c])-128)*512;
                int adjust=log_scale(((a*diag[i])>>14)/(prior+t+i));
                int shift=29+adjust/8-(adjust<0&&adjust%8!=0);
                auto m=std::clamp(est[i]+intercept,-65535,65535);
                auto num=int64_t(m)*shape::inv_scale[(adjust+32)%8];
                int mean=std::clamp(int((num+(1LL<<(shift-1)))>>shift),-32,32);
                Context ctx{scale+adjust,mean};
                u16 word=visit(p,ctx);
                x[i]=normalized(word,scale)-intercept;
                int ri=res[i]=std::clamp(x[i]-est[i],-16383,16383);
                int64_t square=int64_t(ri)*ri*4096;
                int64_t next=a+square/diag[i];
                diag[i]=int(std::min<int64_t>(1LL<<30,diag[i]+square/a));
                gain[i]=int(std::clamp<int64_t>((int64_t(ri)*(1LL<<41))/(a*diag[i]),-32767,32767));
                a=std::min<int64_t>(next,1LL<<30);
                advance(est.data(),coeff.data()+i*(d+16),ri,i,d);
            }
            for(int i=0;i<d;i++){
                update(x.data(),coeff.data()+i*(d+16),res[i],gain[i],i,d);
            }
        }
    }
};
inline int validate(size_t n,int width,int prior){
    require((width==576||width==1536)&&n%width==0&&n>=65536&&n<=1048576);
    require(prior>=8&&prior<=32768);
    return std::min(int(n/width),width);
}
inline Bytes pack(const u16* w,size_t n,const Stats& s,int prior){
    Online fit(validate(n,s.cols,prior),prior);
    struct Code{u32 start,freq;int literal;};
    std::vector<Code> sequence(n);
    int pos=0;
    fit.walk(s,[&](int p,Context ctx){
        const u16 v=w[p];
        int sym=ctx.symbol(v);
        auto c=ctx.model().cdf;
        sequence[pos++]={c[sym],c[sym+1]-c[sym],sym==escape?int(v>>4):-1};
        return v;
    });
    Bytes stream;
    u32 state[4]={low,low,low,low};
    for(size_t j=n;j-->0;){
        auto [start,f,literal]=sequence[j];
        if(literal>=0){stream.push_back(u8(literal));stream.push_back(u8(literal>>8));}
        u32& v=state[j%4];
        while(v>=((low>>precision)<<8)*f){stream.push_back(u8(v));v>>=8;}
        v=((v/f)<<precision)+v%f+start;
    }
    Bytes out;
    append(out,u16(s.cols));append(out,u16(prior));
    shape::put_array(out,s.row);shape::put_array(out,s.col);shape::put_array(out,s.mu);
    for(size_t i=0;i<n;i+=2)out.push_back(u8((w[i]&15)|((w[i+1]&15)<<4)));
    for(auto x:state)append(out,x);
    out.insert(out.end(),stream.rbegin(),stream.rend());
    out.push_back(4);
    return out;
}
inline void unpack(Reader& in,u16* w,size_t n){
    int width=in.read<u16>(),prior=in.read<u16>();
    Online fit(validate(n,width,prior),prior);
    Stats s(n,width);
    shape::read_array(in,s.row);shape::read_array(in,s.col);shape::read_array(in,s.mu);
    for(auto v:s.mu)require(v>=112&&v<=144);
    auto lowbits=in.take(n/2);
    u32 state[4];
    for(auto& x:state){x=in.read<u32>();require(x>=low&&x<(low<<8));}
    unsigned pos=0;
    fit.walk(s,[&](int p,Context ctx){
        auto& x=state[pos++%4];
        const auto code=x&(total_mass-1);
        const auto& m=ctx.model();
        const int sym=m.find(code);
        auto c=m.cdf;
        x=(c[sym+1]-c[sym])*(x>>precision)+(code-c[sym]);
        while(x<low)x=(x<<8)|in.read<u8>();
        int top;
        if(sym==escape){
            top=int(in.read<u8>())<<8;
            top|=in.read<u8>();require(top<4096);
        }else top=ctx.recover(sym);
        return w[p]=u16((top<<4)|((lowbits[p/2]>>(4*(p%2)))&15));
    });
    for(auto x:state)require(x==low);
}
}
