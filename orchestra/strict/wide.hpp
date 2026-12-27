#pragma once
#include "panel.hpp"
namespace strict {
// Some CPU libraries fold a scalar initialization into sixteen fused lanes,
// reduce, then absorb the last 15 entries into a second, padded reduction.
// Select by observed math on this process, never by a CPU brand string.
inline float reference_wide(const u16* w,const float* x,int n){
    auto fold=[](float* a){
        for(int span:{8,4,2,1})for(int i=0;i<span;i++)a[i]+=a[i+span];
        return a[0];
    };
    float a[16]{};
    a[0]=expand(w[0])*x[0];
    for(int j=1;j<n-15;++j)a[(j-1)%16]=std::fma(expand(w[j]),x[j],a[(j-1)%16]);
    float b[16]{};
    b[0]=fold(a);
    for(int i=0;i<15;i++)b[i]=std::fma(expand(w[n-15+i]),x[n-15+i],b[i]);
    return fold(b);
}
inline void wide_rows(const u16* w,const float* x,int n,float* out) {
    constexpr int rows=8;
    auto seed=[](float z){return _mm256_setr_ps(z,0,0,0,0,0,0,0);};
    auto words=[](const u16* p){return Sum::convert(_mm_loadu_si128(reinterpret_cast<const __m128i*>(p)));};
    __m256 a[rows],b[rows];
    for(int i=0;i<rows;++i){
        a[i]=seed(expand(w[i*n])*x[0]);
        b[i]=_mm256_setzero_ps();
    }
    for(int j=1;j<n-15;j+=16) {
        __m256 low=_mm256_loadu_ps(x+j),high=_mm256_loadu_ps(x+j+8);
        for(int r=0;r<rows;r++){
            const auto* p=w+r*n+j;
            a[r]=_mm256_fmadd_ps(words(p),low,a[r]);
            b[r]=_mm256_fmadd_ps(words(p+8),high,b[r]);
        }
    }
    auto tail=_mm256_maskload_ps(x+n-7,_mm256_setr_epi32(-1,-1,-1,-1,-1,-1,-1,0));
    for(int r=0;r<rows;r++){
        const auto* p=w+(r+1)*n;
        auto sum=seed(reduce(_mm256_add_ps(a[r],b[r])));
        auto t=_mm256_fmadd_ps(words(p-15),_mm256_loadu_ps(x+n-15),sum);
        auto e=Sum::convert(_mm_srli_si128(_mm_loadu_si128(reinterpret_cast<const __m128i*>(p-8)),2));
        out[r]=reduce(_mm256_add_ps(t,_mm256_mul_ps(e,tail)));
    }
}
}
