#pragma once
#include "panel.hpp"
#include "../fusion/fused.hpp"

namespace strict {
// Transpose the four sets of eight adjacent rows at the 16-bit stage.
// Integer unpack/shift instructions preserve sign, exponent and fraction.
inline void write_rows(const __m128i* a,float* out,int stride){
    __m128i b[8],c[8];
    for(int i=0;i<8;i+=2){
        b[i]=_mm_unpacklo_epi16(a[i],a[i+1]);
        b[i+1]=_mm_unpackhi_epi16(a[i],a[i+1]);
    }
    for(int i=0;i<8;i+=4){
        c[i]=_mm_unpacklo_epi32(b[i],b[i+2]);
        c[i+1]=_mm_unpackhi_epi32(b[i],b[i+2]);
        c[i+2]=_mm_unpacklo_epi32(b[i+1],b[i+3]);
        c[i+3]=_mm_unpackhi_epi32(b[i+1],b[i+3]);
    }
    for(int i=0;i<4;i++){
        auto x=_mm_unpacklo_epi64(c[i],c[i+4]);
        auto y=_mm_unpackhi_epi64(c[i],c[i+4]);
        _mm256_storeu_ps(out+stride*(2*i),Sum::convert(x));
        _mm256_storeu_ps(out+stride*(2*i+1),Sum::convert(y));
    }
}

template<bool packed> inline void transpose_block(const u8* p,__m256i lut,float* dst,int cols){
    constexpr int stride=packed?48:64;
    for(int chunk=0;chunk<S;chunk+=8){
        __m128i col[4][8];
        for(int c=0;c<8;c++,p+=stride){
            auto low=_mm256_loadu_si256(reinterpret_cast<const __m256i*>(p));
            __m256i l,h;
            if constexpr(packed){
                auto pair=_mm_loadu_si128(reinterpret_cast<const __m128i*>(p+32));
                auto ids=_mm256_set_m128i(_mm_srli_epi16(pair,4),pair);
                auto high=_mm256_shuffle_epi8(lut,_mm256_and_si256(ids,_mm256_set1_epi8(15)));
                l=_mm256_unpacklo_epi8(low,high);
                h=_mm256_unpackhi_epi8(low,high);
            }else{
                l=low;
                h=_mm256_loadu_si256(reinterpret_cast<const __m256i*>(p+32));
            }
            col[0][c]=_mm256_castsi256_si128(l);
            col[1][c]=_mm256_extracti128_si256(l,1);
            col[2][c]=_mm256_castsi256_si128(h);
            col[3][c]=_mm256_extracti128_si256(h,1);
        }
        for(int i=0;i<4;i++)write_rows(col[i],dst+chunk+8*i*cols,cols);
    }
}

inline void unpanel(const Panel& a,int ix,float* dst){
    auto src=a.data.data()+a.offsets[ix];
    auto tags=a.tags.data()+ix*(a.cols/S);
    dst+=ix*B*a.cols;
    for(int j=0;j<a.cols;j+=S){
        auto tag=*tags++;
        if(tag==255){
            transpose_block<false>(src,_mm256_setzero_si256(),dst+j,a.cols);
            src+=S*64;
        }else{
            auto table=_mm256_add_epi8(make_lut(0),_mm256_set1_epi8(static_cast<char>(tag)));
            transpose_block<true>(src,table,dst+j,a.cols);
            src+=S*48;
        }
    }
}

#if defined(__AVX512BW__) && defined(__AVX512DQ__)
inline void unrotate(const fusion::Aligned& a,int ix,float* dst){
    dst+=ix*fusion::R*a.cols;
    auto src=a.bytes.data()+a.offset[ix];
    auto tags=a.base.data()+ix*(a.cols/64);
    for(int r=0;r<fusion::R;r++)dst[r*a.cols]=expand(a.first[ix*fusion::R+r]);
    for(int j=0;j<a.cols;j+=64){
        auto tag=*tags++;
        auto table=_mm256_add_epi8(make_lut(0),_mm256_set1_epi8(static_cast<char>(tag)));
        for(int r=0;r<fusion::R;r++)for(int f=0;f<64;f+=32){
            __m512 left,right;
            if(tag==255){
                fusion::Aligned::pair<false>(src,table,left,right);
                src+=64;
            }else{
                fusion::Aligned::pair<true>(src,table,left,right);
                src+=48;
            }
            auto out=dst+r*a.cols+j+1+f;
            _mm512_storeu_ps(out,left);
            // The last word in each rotated row duplicates word zero.
            _mm512_mask_storeu_ps(out+16,j+f+32==a.cols?0x7fff:0xffff,right);
        }
    }
}
#endif
}
