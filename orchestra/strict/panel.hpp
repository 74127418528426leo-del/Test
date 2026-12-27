#pragma once
// Exact FP32 projection for the measured single-token CPU reductions.
// Parallelize across output rows, leaving each row's summation order intact.
#include "../native/direct.hpp"
#include <limits>
#include <climits>
#include <stdexcept>

namespace strict {
using namespace direct;
constexpr int B=32;
constexpr int S=32;
constexpr int G=B*S;
static_assert(CHAR_BIT==8 && std::numeric_limits<float>::is_iec559);
#ifdef __FAST_MATH__
#error "Exact kernels require ordinary floating point semantics"
#endif

inline float reference_row(const u16* w, const float* x, int n) {
    float sums[4]{};
    for(int k=0;k<4;k++) sums[0]+=expand(w[k])*x[k];
    for(int k=4;k<n;++k) sums[k%4]+=expand(w[k])*x[k];
    return (sums[0]+sums[2])+(sums[1]+sums[3]);
}

#ifdef __AVX512BW__
using F=__m512;
constexpr int U=16;
inline F as_fp(__m256i w) {
    return _mm512_castsi512_ps(_mm512_slli_epi32(_mm512_cvtepu16_epi32(w),16));
}
inline F broadcast(float x){return _mm512_set1_ps(x);}
inline void save(float* d,F x){_mm512_storeu_ps(d,x);}
#else
using F=__m256;
constexpr int U=8;
inline F as_fp(__m128i w) {return Sum::convert(w);}
inline F broadcast(float x){return _mm256_set1_ps(x);}
inline void save(float* d,F x){_mm256_storeu_ps(d,x);}
#endif

struct Vec {
    F v[B/U]{};
    template<bool packed> inline void accumulate(const u8* p,__m256i table,float a) {
        __m256i u,l;
        if constexpr(packed){
            __m256i lower=_mm256_loadu_si256(reinterpret_cast<const __m256i*>(p));
            auto nib=_mm_loadu_si128(reinterpret_cast<const __m128i*>(p+B));
            auto ix=_mm256_set_m128i(_mm_srli_epi16(nib,4),nib);
            __m256i upper=_mm256_shuffle_epi8(table,_mm256_and_si256(ix,_mm256_set1_epi8(15)));
            l=_mm256_unpacklo_epi8(lower,upper);
            u=_mm256_unpackhi_epi8(lower,upper);
        } else {
            l=_mm256_loadu_si256(reinterpret_cast<const __m256i*>(p));
            u=_mm256_loadu_si256(reinterpret_cast<const __m256i*>(p+32));
        }
        F t=broadcast(a);
#ifdef __AVX512BW__
        v[0]+=as_fp(l)*t;
        v[1]+=as_fp(u)*t;
#else
        v[0]+=as_fp(_mm256_castsi256_si128(l))*t;
        v[1]+=as_fp(_mm256_extracti128_si256(l,1))*t;
        v[2]+=as_fp(_mm256_castsi256_si128(u))*t;
        v[3]+=as_fp(_mm256_extracti128_si256(u,1))*t;
#endif
    }
};

struct Partial {
    Vec acc[4];
    template<bool packed> inline void block(const u8* p,__m256i table,const float* x,bool first) {
        constexpr int bytes=packed?48:64;
        int k=0;
        if(first) {
            for(;k<4;++k)acc[0].accumulate<packed>(p+k*bytes,table,x[k]);
        }
        for(;k<S;k+=4) {
            for(int lane=0;lane<4;++lane)
                acc[lane].accumulate<packed>(p+(k+lane)*bytes,table,x[k+lane]);
        }
    }
    inline void finish(float* dst) const {
        for(int i=0;i<B/U;++i)
            save(dst+i*U,(acc[0].v[i]+acc[2].v[i])+(acc[1].v[i]+acc[3].v[i]));
    }
};

struct Panel {
    int rows=0,cols=0;
    // A group of 32 rows and 32 columns gets 12 bits per weight if its
    // high-byte range fits. Otherwise keep every original BF16 bit.
    Bytes data,tags;
    std::vector<size_t> offsets;
    size_t bytes() const {return data.size()+tags.size()+offsets.size()*sizeof(size_t);}
    void build(const u16* w,int m,int n,bool pack) {
        require(m>0&&n>0&&m%B==0&&n%S==0&&m<=int(M)&&n<=int(M));
        rows=m;cols=n;
        const size_t groups=size_t(m)*n/G;
        tags.clear();tags.reserve(groups);offsets.clear();offsets.reserve(m/B);
        for(int r=0;r<m;r+=B) for(int j=0;j<n;j+=S){
            int lo=127, hi=0;
            if(pack){
                for(int k=0;k<B;++k)for(int c=0;c<S;++c) {
                    int h=(w[(r+k)*n+j+c]>>8)&127;
                    lo=std::min(lo,h);hi=std::max(hi,h);
                }
            }
            tags.push_back(pack&&hi-lo<=7 ? u8(std::min(lo,120)) : 255);
        }
        const auto raw=std::count(tags.begin(),tags.end(),255);
        data.assign(groups*(G*3/2)+raw*(G/2),0);
        size_t pos=0,tagid=0;
        for(int r=0;r<m;r+=B){
            offsets.push_back(pos);
            for(int j=0;j<n;j+=S){
                int tag=tags[tagid++];
                for(int c=0;c<S;++c) {
                    for(int k=0;k<B;++k) {
                        auto word=w[(r+k)*n+j+c];
                        if(tag==255){
                            std::memcpy(data.data()+pos+k*2,&word,2);
                        } else {
                            int idx=(k&7)|((k&8)<<1)|((k&16)>>1);
                            auto nibble=u8((((word>>8)&127)-tag)|((word>>12)&8));
                            data[pos+idx]=u8(word);
                            data[pos+B+(idx%16)]|=u8(nibble<<((idx/16)*4));
                        }
                    }
                    pos+=tag==255?64:48;
                }
            }
        }
        require(pos==data.size());
        // Every word in the new memory layout must round-trip before use.
        for(int i=0;i<m;i++) for(int j=0;j<n;j+=S){
            const int id=(i/B)*(n/S)+j/S;
            if(j==0)pos=offsets[i/B];
            const auto t=tags[id];
            for(int k=0;k<S;k++)require(at(pos,t,i%B,k)==w[i*n+j+k]);
            pos+=(t==255?64:48)*S;
        }
    }
    u16 at(size_t off,u8 tag,int r,int c) const {
        if(tag==255){
            u16 word;std::memcpy(&word,data.data()+off+c*64+r*2,2);return word;
        }
        int ix=(r&7)|((r&8)<<1)|((r&16)>>1);
        const u8* p=data.data()+off+c*48;
        u8 code=(p[B+ix%16]>>((ix/16)*4))&15;
        return u16(p[ix]|((tag+(code&7))<<8)|((code&8)<<12));
    }
    void embedding(int r,float* out) const {
        require(r>=0&&r<rows);
        size_t p=offsets[r/B];
        for(int j=0;j<cols;j+=S){
            auto t=tags[(r/B)*(cols/S)+j/S];
            for(int k=0;k<S;k++)out[j+k]=expand(at(p,t,r%B,k));
            p+=(t==255?64:48)*S;
        }
    }
    inline void group(int group,const float* x,float* y) const {
        Partial a{};
        const u8* p=data.data()+offsets[group];
        const u8* t=tags.data()+group*(cols/S);
        for(int j=0;j<cols;j+=S) {
            auto h=*t++;
            if(h==255){
                a.block<false>(p,_mm256_setzero_si256(),x+j,j==0);
                p+=S*64;
            } else {
                const __m256i base=_mm256_set1_epi8(static_cast<char>(h));
                const auto table=_mm256_add_epi8(base,make_lut(0));
                a.block<true>(p,table,x+j,j==0);
                p+=S*48;
            }
        }
        a.finish(y+B*group);
    }
};
}
