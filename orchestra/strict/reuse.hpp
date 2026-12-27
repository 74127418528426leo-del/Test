#pragma once
#include "panel.hpp"

// Reuse the unpacked row weights for two consecutive prompt positions. Their
// four partial sums remain independent. Never reassociate columns or contract
// a multiply and add. AVX2 has fewer registers, so use the existing kernels.
namespace strict {
#ifdef __AVX512BW__
struct Dual {
    __m512 s[2][4][2]{};

    template<bool packed> inline void one(const u8* p,__m256i table,
                                          int lane,float a,float b){
        __m256i lo=_mm256_loadu_si256(reinterpret_cast<const __m256i*>(p)),hi;
        if constexpr(packed){
            const auto n=_mm_loadu_si128(reinterpret_cast<const __m128i*>(p+32));
            auto ix=_mm256_set_m128i(_mm_srli_epi16(n,4),n);
            auto h=_mm256_shuffle_epi8(table,_mm256_and_si256(ix,_mm256_set1_epi8(15)));
            hi=_mm256_unpackhi_epi8(lo,h);
            lo=_mm256_unpacklo_epi8(lo,h);
        }else hi=_mm256_loadu_si256(reinterpret_cast<const __m256i*>(p+32));
        const auto l=as_fp(lo),h=as_fp(hi);
        auto x=broadcast(a),y=broadcast(b);
        s[0][lane][0]+=l*x;
        s[0][lane][1]+=h*x;
        s[1][lane][0]+=l*y;
        s[1][lane][1]+=h*y;
    }
    template<bool packed> inline void block(const u8* p,__m256i table,
                                            const float* a,const float* b,bool first){
        constexpr int stride=packed?48:64;
        int k=0;
        if(first)for(;k<4;++k)one<packed>(p+k*stride,table,0,a[k],b[k]);
        for(;k<S;k+=4){
            for(int j=0;j<4;j++)one<packed>(p+(k+j)*stride,table,j,a[k+j],b[k+j]);
        }
    }
    void finish(int row,float* out)const{
        for(int i=0;i<2;i++){
            auto z=s[row];
            save(out+i*16,(z[0][i]+z[2][i])+(z[1][i]+z[3][i]));
        }
    }
};
#endif

inline void pair_group(const Panel& panel,int r,const float* a,const float* b,
                        float* left,float* right){
#ifdef __AVX512BW__
    Dual acc;
    auto p=panel.data.data()+panel.offsets[r];
    auto t=panel.tags.data()+r*(panel.cols/S);
    for(int j=0;j<panel.cols;j+=S){
        const auto tag=*t++;
        if(tag==255){
            acc.block<false>(p,_mm256_setzero_si256(),a+j,b+j,j==0);
            p+=S*64;
        }else{
            auto table=_mm256_add_epi8(make_lut(0),_mm256_set1_epi8(static_cast<char>(tag)));
            acc.block<true>(p,table,a+j,b+j,j==0);
            p+=S*48;
        }
    }
    acc.finish(0,left+r*B);
    acc.finish(1,right+r*B);
#else
    panel.group(r,a,left);
    panel.group(r,b,right);
#endif
}
}
