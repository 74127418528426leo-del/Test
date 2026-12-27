#pragma once
#include "group.hpp"
namespace fusion {
#if defined(__AVX512BW__) && defined(__AVX512DQ__)
// Blocks of 8 rows by 64 columns. Rotate each row left by one column to
// align all complete 16-lane fused operations. Its first word is still stored
// at the end. Each block chooses literal BF16 or a lossless 12-bit layout.
struct Aligned {
    int rows=0,cols=0;
    Bytes bytes,base;
    std::vector<size_t> offset;
    std::vector<u16> first;
    size_t size()const{return bytes.size()+base.size()+offset.size()*sizeof(size_t)+first.size()*2;}
    static int order(int k){return (k&7)|((k&8)<<1)|((k&16)>>1);}
    void build(const u16* w,int m,int n) {
        require(m>0&&m%R==0&&n%64==0&&m<=int(M)&&n>0&&n<=int(M));
        rows=m;cols=n;
        first.resize(rows);
        for(int i=0;i<rows;i++)first[i]=w[i*n];
        base.resize(m/R*(n/64));
        offset.resize(m/R);
        size_t pos=0;
        for(int i=0;i<m;i+=R){
            offset[i/R]=pos;
            for(int j=0;j<n;j+=64){
                int smallest=127,largest=0;
                for(int r=0;r<R;r++)for(int k=0;k<64;k++){
                    int e=(w[(i+r)*n+((j+1+k)%n)]>>8)&127;
                    smallest=std::min(smallest,e);largest=std::max(largest,e);
                }
                const auto tag=largest-smallest<=7?std::min(smallest,120):255;
                base[(i/R)*(n/64)+j/64]=u8(tag);
                pos+=R*(tag==255?128:96);
            }
        }
        bytes.assign(pos,0);
        pos=0;
        for(int i=0;i<m;i+=R)for(int j=0;j<n;j+=64){
            int tag=base[(i/R)*(n/64)+j/64];
            for(int r=0;r<R;r++){
                for(int k=0;k<64;k++){
                    u16 v=w[(i+r)*n+(j+k+1)%n];
                    if(tag==255)std::memcpy(bytes.data()+pos+2*k,&v,2);
                    else{
                        int id=order(k%32);
                        auto p=bytes.data()+pos+48*(k/32);
                        p[id]=u8(v);
                        p[32+id%16]|=u8(((((v>>8)&127)-tag)|((v>>12)&8))<<(4*(id/16)));
                    }
                }
                pos+=(tag==255?128:96);
            }
        }
        require(pos==bytes.size());
        float roundtrip[M];
        for(int i=0;i<m;i++){
            embedding(i,roundtrip);
            for(int j=0;j<n;j++){
                const float expected=expand(w[i*n+j]);
                require(!std::memcmp(&expected,roundtrip+j,4));
            }
        }
    }
    void embedding(int id,float* x)const{
        require(id>=0&&id<rows);
        size_t off=offset[id/R];
        for(int j=0;j<cols;j+=64){
            const auto tag=base[(id/R)*(cols/64)+j/64];
            auto p=bytes.data()+off+(id%R)*(tag==255?128:96);
            for(int k=0;k<64;k++){
                u16 w;
                if(tag==255)std::memcpy(&w,p+k*2,2);
                else{
                    int i=order(k%32);
                    auto a=p+48*(k/32);
                    int nib=(a[32+i%16]>>(4*(i/16)))&15;
                    w=u16(a[i]|((tag+(nib&7))<<8)|((nib&8)<<12));
                }
                x[(j+1+k)%cols]=expand(w);
            }
            off+=R*(tag==255?128:96);
        }
    }
    static inline __m512 word(__m256i v) {
        return _mm512_castsi512_ps(_mm512_slli_epi32(_mm512_cvtepu16_epi32(v),16));
    }
    template<bool packed> static inline void pair(const u8* p,__m256i table,__m512& a,__m512& b){
        auto lo=_mm256_loadu_si256(reinterpret_cast<const __m256i*>(p));
        if constexpr(packed){
            auto code=_mm_loadu_si128(reinterpret_cast<const __m128i*>(p+32));
            auto idx=_mm256_set_m128i(_mm_srli_epi16(code,4),code);
            auto hi=_mm256_shuffle_epi8(table,_mm256_and_si256(idx,_mm256_set1_epi8(15)));
            a=word(_mm256_unpacklo_epi8(lo,hi));
            b=word(_mm256_unpackhi_epi8(lo,hi));
        }else{
            a=word(lo);b=word(_mm256_loadu_si256(reinterpret_cast<const __m256i*>(p+32)));
        }
    }
    static inline __m512 seed(float a){
        return _mm512_maskz_mov_ps(1,_mm512_set1_ps(a));
    }
    static inline float fold(__m512 a) {
        return reduce(_mm256_add_ps(_mm512_castps512_ps256(a),_mm512_extractf32x8_ps(a,1)));
    }
    template<bool packed,bool last> static inline void block(const u8* p,__m256i table,
                                   const float* x,__m512* sums,float* out){
        constexpr int half=packed?48:64;
        auto x0=_mm512_loadu_ps(x),x1=_mm512_loadu_ps(x+16),x2=_mm512_loadu_ps(x+32);
        auto x3=last?_mm512_maskz_loadu_ps(0x7fff,x+48):_mm512_loadu_ps(x+48);
        for(int r=0;r<R;r++,p+=half*2){
            __m512 a,b,c,d;
            pair<packed>(p,table,a,b);
            pair<packed>(p+half,table,c,d);
            auto acc=_mm512_fmadd_ps(a,x0,sums[r]);
            acc=_mm512_fmadd_ps(b,x1,acc);
            acc=_mm512_fmadd_ps(c,x2,acc);
            if constexpr(last)out[r]=fold(_mm512_mask3_fmadd_ps(d,x3,seed(fold(acc)),0x7fff));
            else sums[r]=_mm512_fmadd_ps(d,x3,acc);
        }
    }
    void group(int ix,const float* x,float* y)const{
        __m512 sums[R];
        for(int r=0;r<R;r++)sums[r]=seed(expand(first[ix*R+r])*x[0]);
        auto p=bytes.data()+offset[ix];
        auto t=base.data()+ix*(cols/64);
        for(int j=0;j<cols;j+=64) {
            int tag=*t++;
            const float* h=x+j+1;
            if(tag==255){
                if(j+64==cols)block<false,true>(p,_mm256_setzero_si256(),h,sums,y+ix*R);
                else block<false,false>(p,_mm256_setzero_si256(),h,sums,y+ix*R);
                p+=128*R;
            }else{
                auto table=_mm256_add_epi8(make_lut(0),_mm256_set1_epi8(static_cast<char>(tag)));
                if(j+64==cols)block<true,true>(p,table,h,sums,y+ix*R);
                else block<true,false>(p,table,h,sums,y+ix*R);
                p+=96*R;
            }
        }
    }
};
#endif
}
