#pragma once
#include "panel.hpp"

namespace strict {
// Decode a lane tile with wide integer instructions. Handle all sparse
// exceptions before the projection so its accumulation order stays fixed.
inline void materialize(const u8* b,size_t size,u16* result,size_t n) {
    require(size>0&&n%64==0);
    if(b[size-1]!=2){decode(b,size,result,n);return;}
    require(size>=2+3*n/2 && b[0]<=120 && (size-2-3*n/2)%5==0);
    const auto lut=make_lut(b[0]);
    const auto mask=_mm256_set1_epi8(15);
    const auto* low=b+1;
    const auto* high=low+n;
    for(size_t i=0;i<n;i+=64){
        auto pair=_mm256_loadu_si256(reinterpret_cast<const __m256i*>(high+i/2));
        for(int j=0;j<2;++j){
            const auto ix=j?_mm256_srli_epi16(pair,4):pair;
            const auto up=_mm256_shuffle_epi8(lut,_mm256_and_si256(ix,mask));
            const auto lo=_mm256_loadu_si256(reinterpret_cast<const __m256i*>(low+i+j*32));
            auto a=_mm256_unpacklo_epi8(lo,up),c=_mm256_unpackhi_epi8(lo,up);
            auto dst=reinterpret_cast<__m256i*>(result+i+j*32);
            _mm256_storeu_si256(dst,_mm256_permute2x128_si256(a,c,0x20));
            _mm256_storeu_si256(dst+1,_mm256_permute2x128_si256(a,c,0x31));
        }
    }
    for(auto p=high+n/2;p!=b+size-1;p+=5){
        u32 idx;std::memcpy(&idx,p,4);require(idx<n);
        result[idx]=u16(low[idx]|(u16(p[4])<<8));
    }
}
// Four independent chains after the first four terms. Work across rows
// to cover the dependency delay without contracting the products into FMAs.
inline void stream_rows(const u16* w,const float* x,int n,float* y) {
    constexpr int rows=8;
    __m256 acc[rows/2];
    alignas(32) float partial[rows*4]{};
    for(int k=0;k<rows;++k)
        for(int j=0;j<4;++j)partial[4*k]+=expand(w[k*n+j])*x[j];
    for(int k=0;k<rows/2;++k)acc[k]=_mm256_load_ps(partial+8*k);
    for(int j=4;j<n;j+=4){
        __m256 v=_mm256_broadcast_ps(reinterpret_cast<const __m128*>(x+j));
        for(int k=0;k<rows/2;++k){
            const auto* p=w+2*k*n+j;
            __m128i a=_mm_loadl_epi64(reinterpret_cast<const __m128i*>(p));
            __m128i b=_mm_loadl_epi64(reinterpret_cast<const __m128i*>(p+n));
            __m256 weights=Sum::convert(_mm_unpacklo_epi64(a,b));
            acc[k]=_mm256_add_ps(acc[k],_mm256_mul_ps(v,weights));
        }
    }
    for(int k=0;k<rows/2;++k)_mm256_store_ps(partial+8*k,acc[k]);
    for(int k=0;k<rows;++k){
        auto p=partial+4*k;
        y[k]=(p[0]+p[2])+(p[1]+p[3]);
    }
}
}
