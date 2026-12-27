// Rank of a specified square minor of a BF16 weight matrix.
// A nonzero determinant modulo 65521 certifies full rank over the reals.
#include <algorithm>
#include <vector>
#include <cstdint>

namespace {
using u32=uint32_t;
constexpr u32 p=65521;
inline u32 power(u32 v,u32 m) {
    u32 a=1;
    while(m){
        if(m&1)a=(a*v)%p;
        v=(v*v)%p;
        m>>=1;
    }
    return a;
}
}

extern "C" int minor_det(const uint16_t* src,int n){
    if(n<=0||n>1536||!src)return -1;
    u32 scale[255];
    scale[0]=scale[1]=1;
    for(int e=2;e<255;e++)scale[e]=(scale[e-1]*2)%p;
    std::vector<u32> matrix(n*n);
    for(int i=0;i<n*n;i++){
        const auto bits=src[i];
        const auto e=(bits>>7)&255u;
        if(e==255)return -1;
        u32 v=(((bits&127)+(e?128:0))*scale[e])%p;
        matrix[i]=((bits&32768)&&v)?p-v:v;
    }
    u32 det=1;
    for(int j=0;j<n;j++){
        auto* pivot=matrix.data()+j*n;
        int other=j;
        while(other<n&&matrix[other*n+j]==0)other++;
        if(other==n)return 0;
        if(other!=j){
            std::swap_ranges(pivot+j,pivot+n,matrix.data()+other*n+j);
            det=p-det;
        }
        det=(det*pivot[j])%p;
        const u32 inv=power(pivot[j],p-2);
        for(int i=j+1;i<n;i++){
            auto* row=matrix.data()+i*n;
            const auto factor=p-((row[j]*inv)%p);
            // Max intermediate is p*(p-1)+(p-1), strictly below 2^32.
            for(int k=j+1;k<n;k++)row[k]=(row[k]+factor*pivot[k])%p;
        }
    }
    return int(det);
}
