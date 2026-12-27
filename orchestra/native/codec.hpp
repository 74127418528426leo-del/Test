#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <stdexcept>
#include <vector>
#if defined(__AVX512F__)
#include <immintrin.h>
#endif

// Little-endian lossless BF16 tiles. No floating-point conversion in the codec.
namespace tiles {
using u8=uint8_t;
using u16=uint16_t;
using u32=uint32_t;
using Bytes=std::vector<u8>;
constexpr int alphabet=256, contexts=4, bits=12;
constexpr u32 total=1u<<bits, low=1u<<23;
inline void require(bool cond) {
    if (!cond) throw std::runtime_error("invalid weight block");
}
template<class T> inline void append(Bytes& b, T value) {
    auto p=reinterpret_cast<const u8*>(&value);
    b.insert(b.end(),p,p+sizeof(T));
}
struct Reader {
    const u8* p;
    const u8* end;
    const u8* take(size_t n) {
        require(size_t(end-p)>=n);
        auto start=p; p+=n; return start;
    }
    template<class T> T read() {
        T val; std::memcpy(&val,take(sizeof(T)),sizeof(T)); return val;
    }
};
using Table=std::array<u32,alphabet>;
inline Table normalize(const Table& counts) {
    u32 sum=0, assigned=0;
    for (auto c:counts) sum+=c;
    Table f{};
    if (!sum) {f[0]=total; return f;}
    for (int i=0;i<alphabet;i++) {
        if (counts[i]) f[i]=std::max(1u,u32((uint64_t(counts[i])*total+sum/2)/sum));
        assigned+=f[i];
    }
    while (assigned!=total) {
        bool inc=assigned<total;
        int choice=-1;
        double best=inc?-1.:1.e30;
        for (int i=0;i<alphabet;++i) if (f[i]>(inc?0u:1u)) {
            double penalty=counts[i]*std::log1p(1./(inc?f[i]:f[i]-1));
            if (inc?penalty>best:penalty<best) {choice=i; best=penalty;}
        }
        require(choice>=0);
        if (inc) {++f[choice];++assigned;} else {--f[choice];--assigned;}
    }
    return f;
}
inline unsigned context(u8 code) {return (code>>5)&3u;}
inline Bytes entropy(const u16* w, size_t n) {
    std::array<Table,contexts> hist{},freq{},start{};
    Bytes block(n);
    for (size_t i=0;i<n;++i) {
        block[i]=u8(((w[i]>>8)&128)|(w[i]&127));
        hist[context(block[i])][(w[i]>>7)&255]++;
    }
    for (int i=0;i<contexts;++i) {
        freq[i]=normalize(hist[i]);
        u16 active=0;
        for (auto f:freq[i]) active+=f!=0;
        append(block,active);
        u32 cum=0;
        for (int j=0;j<alphabet;++j) if (freq[i][j]) {
            append(block,u8(j)); append(block,u16(freq[i][j]));
            start[i][j]=cum; cum+=freq[i][j];
        }
        require(cum==total);
    }
    std::array<u32,4> state{low,low,low,low};
    Bytes stream;
    stream.reserve(n/2);
    for (size_t i=n;i-->0;) {
        u32& x=state[i&3];
        auto ctx=context(block[i]);
        auto sym=(w[i]>>7)&255;
        u32 f=freq[ctx][sym];
        u32 limit=((low>>bits)<<8)*f;
        while (x>=limit) {stream.push_back(u8(x)); x>>=8;}
        x=(x/f)*total + (x%f) + start[ctx][sym];
    }
    for (auto x:state) append(block,x);
    block.insert(block.end(),stream.rbegin(),stream.rend());
    return block;
}
struct Entry {u16 f,offset,exponent;};
inline void decode_entropy(Reader& in, u16* w,size_t n) {
    const auto* code=in.take(n);
    std::array<std::array<Entry,total>,contexts> lut;
    for (auto& t:lut) {
        unsigned m=in.read<u16>(),cum=0;
        require(m>0 && m<=alphabet);
        for (unsigned k=0;k<m;++k) {
            u16 s=in.read<u8>(), f=in.read<u16>();
            require(f>0 && cum+f<=total);
            for (u16 j=0;j<f;++j) t[cum++]={f,j,u16(s<<7)};
        }
        require(cum==total);
    }
    u32 x[4];
    for(auto& a:x) {a=in.read<u32>(); require(a>=low && a<(low<<8));}
    for(size_t i=0;i<n;i+=4) {
        for(int j=0;j<4;j++) {
            auto c=code[i+j];
            auto e=lut[context(c)][x[j]&(total-1)];
            w[i+j]=u16(e.exponent | (c&127) | ((c&128)<<8));
            x[j]=e.f*(x[j]>>bits)+e.offset;
        }
        for(auto& a:x) while(a<low) a=(a<<8)|in.read<u8>();
    }
    for (auto a:x) require(a==low);
}

// A faster alternative with 4-bit exponents. Keep the low 8 bits of
// every word verbatim. Sign and upper exponent share a nibble.
// A sparse list patches every word outside the principal range.
inline Bytes lanes(const u16* w, size_t n) {
    std::array<size_t,128> hist{};
    for(size_t i=0;i<n;++i) hist[(w[i]>>8)&127]++;
    size_t best=0;
    u8 first=0;
    for (unsigned a=0;a<=120;++a) {
        size_t count=0;
        for (unsigned j=0;j<8;++j) count+=hist[a+j];
        if(count>best) {best=count;first=u8(a);}
    }
    Bytes b(1+n+n/2);
    b[0]=first;
    for (size_t i=0;i<n;i++) {
        b[1+i]=u8(w[i]);
        unsigned e=((w[i]>>8)&127u)-first;
        if(e>=8) {append(b,u32(i));append(b,u8(w[i]>>8)); e=0;}
        u8 z=u8(e|((w[i]>>12)&8));
        b[1+n+(i/64)*32+i%32]|=u8(z<<((i/32%2)*4));
    }
    return b;
}
inline void decode_lanes(Reader& in, u16* w, size_t n) {
    u16 first=in.read<u8>(); require(first<=120);
    const u8* lo=in.take(n);
    const u8* hi=in.take(n/2);
    for(size_t i=0;i<n;i+=64,hi+=32) {
        for(size_t k=0;k<32;++k) {
            u16 a=hi[k]&15, b=hi[k]>>4;
            w[i+k]=lo[i+k]|u16((first+(a&7))<<8)|u16((a&8)<<12);
            w[i+k+32]=lo[i+k+32]|u16((first+(b&7))<<8)|u16((b&8)<<12);
        }
    }
    while(in.p!=in.end) {
        u32 idx=in.read<u32>();require(idx<n);
        w[idx]=lo[idx]|u16(in.read<u8>()<<8);
    }
}
#include "shape.hpp"
#include "conditional.hpp"
inline Bytes encode(const u16* w, size_t n, int codec) {
    require(n && n%64==0 && n<=1048576);
    Bytes b;
    if(codec==3||codec==4){
        auto predicted=shape::pack(w,n,codec==3?576:1536);
        b=entropy(w,n);codec=1;
        if(!predicted.empty()&&predicted.size()<b.size()){
            b.swap(predicted);codec=3;
        }
    }else b=codec==1?entropy(w,n):lanes(w,n);
    if (b.size()>=n*2) {
        b.resize(n*2); std::memcpy(b.data(),w,n*2); codec=0;
    }
    b.push_back(u8(codec));
    return b;
}
inline void decode(const u8* data, size_t len, u16* w, size_t n) {
    require(n && n%64==0 && n<=1048576 && len>=1 && len<=2*n+1);
    Reader in{data,data+len-1};
    switch(data[len-1]) {
        case 0: std::memcpy(w,in.take(2*n),2*n); break;
        case 1: decode_entropy(in,w,n); break;
        case 2: decode_lanes(in,w,n); break;
        case 3: shape::unpack(in,w,n); break;
        case 4: conditional::unpack(in,w,n); break;
        default: require(false);
    }
    require(in.p==in.end);
}
}
