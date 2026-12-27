#pragma once
#include "../strict/wide.hpp"
#include "../strict/stream.hpp"

namespace fusion {
using namespace strict;
constexpr int R=8;

// Select rows first. All writes stay local to the thread which consumes them.
// Sparse corrections are sorted by row, so no shared decode buffer is needed.
struct Pieces {
    const u8* low;
    const u8* high;
    const u8* fix;
    const u8* end;
    __m256i lut;
    Pieces(const u8* data,size_t bytes,size_t n) {
        require(bytes>=2+3*n/2 && (bytes-2-3*n/2)%5==0 && data[0]<=120 &&
                data[bytes-1]==2 && n%64==0);
        low=data+1;high=low+n;fix=high+n/2;end=data+bytes-1;
        lut=make_lut(data[0]);
        u32 last=0;
        for(auto p=fix;p!=end;p+=5){
            u32 k;std::memcpy(&k,p,4);
            require(k<n && (p==fix || k>last));last=k;
        }
    }
    inline const u8* start(u32 first) const {
        auto p=fix;
        size_t count=(end-fix)/5;
        while(count){
            size_t m=count/2;
            u32 k;std::memcpy(&k,p+m*5,4);
            if(k<first){p+=(m+1)*5;count-=m+1;}
            else count=m;
        }
        return p;
    }
    inline void rows(u16* tile,int first,int n,const u8*& patch) const {
        const auto mask=_mm256_set1_epi8(15);
        for(int j=0;j<n;j+=64){
            const auto idx=_mm256_loadu_si256(reinterpret_cast<const __m256i*>(high+(first+j)/2));
            for(int i=0;i<2;i++){
                auto a=_mm256_loadu_si256(reinterpret_cast<const __m256i*>(low+first+j+i*32));
                auto b=_mm256_shuffle_epi8(lut,_mm256_and_si256(i?_mm256_srli_epi16(idx,4):idx,mask));
                auto v=_mm256_unpacklo_epi8(a,b),w=_mm256_unpackhi_epi8(a,b);
                auto dst=reinterpret_cast<__m256i*>(tile+j+i*32);
                _mm256_storeu_si256(dst,_mm256_permute2x128_si256(v,w,0x20));
                _mm256_storeu_si256(dst+1,_mm256_permute2x128_si256(v,w,0x31));
            }
        }
        while(patch!=end){
            u32 k;std::memcpy(&k,patch,4);
            if(k>=u32(first+n))break;
            tile[k-first]=u16(low[k]|(u16(patch[4])<<8));patch+=5;
        }
    }
};

inline void process(const Pieces& data,int lo,int hi,int cols,const float* x,float* result,bool wide){
    alignas(64) u16 temp[R*M];
    auto patch=data.start(lo*R*cols);
    for(int i=lo;i<hi;i++){
        data.rows(temp,i*R*cols,R*cols,patch);
        if(wide)wide_rows(temp,x,cols,result+i*R);
        else stream_rows(temp,x,cols,result+i*R);
    }
}
}
