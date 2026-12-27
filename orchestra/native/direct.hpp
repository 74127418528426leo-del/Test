#pragma once
#include "codec.hpp"
#include <immintrin.h>
#include <string>
#include <sys/stat.h>
#include <unistd.h>
#include <fcntl.h>
#include <cassert>
#include <memory>

namespace direct {
using namespace tiles;
constexpr unsigned D=576, M=1536, V=49152, L=30, N=49+9*L;
enum class Mode { dense, bf16, packed, stream };
struct EntryInfo { u32 n,size; uint64_t offset; };
static_assert(sizeof(EntryInfo)==16);
constexpr size_t max_words=M*D;
inline float expand(u16 a) {
    u32 b=u32(a)<<16;
    float v; std::memcpy(&v,&b,4); return v;
}
inline float reduce(__m256 a) {
    __m128 lo=_mm256_castps256_ps128(a), hi=_mm256_extractf128_ps(a,1);
    __m128 s=_mm_add_ps(lo,hi);
    s=_mm_add_ps(s,_mm_movehl_ps(s,s));
    return _mm_cvtss_f32(_mm_add_ss(s,_mm_shuffle_ps(s,s,0x55)));
}
struct Sum {
    __m256 a=_mm256_setzero_ps(),b=a,c=a,d=a;
    void floats(__m256 w0,__m256 w1,__m256 w2,__m256 w3,const float* x) {
        a=_mm256_fmadd_ps(w0,_mm256_loadu_ps(x),a);
        b=_mm256_fmadd_ps(w1,_mm256_loadu_ps(x+8),b);
        c=_mm256_fmadd_ps(w2,_mm256_loadu_ps(x+16),c);
        d=_mm256_fmadd_ps(w3,_mm256_loadu_ps(x+24),d);
    }
    static __m256 convert(__m128i w) {
        return _mm256_castsi256_ps(_mm256_slli_epi32(_mm256_cvtepu16_epi32(w),16));
    }
    void words(const u16* w, const float* x) {
        const auto* p=reinterpret_cast<const __m128i*>(w);
        floats(convert(_mm_loadu_si128(p)),convert(_mm_loadu_si128(p+1)),
               convert(_mm_loadu_si128(p+2)),convert(_mm_loadu_si128(p+3)),x);
    }
    void codes(const u8* lo,__m256i hi,const float* x) {
        __m256i l=_mm256_loadu_si256(reinterpret_cast<const __m256i*>(lo));
        __m256i even=_mm256_unpacklo_epi8(l,hi),odd=_mm256_unpackhi_epi8(l,hi);
        floats(convert(_mm256_castsi256_si128(even)),convert(_mm256_castsi256_si128(odd)),
               convert(_mm256_extracti128_si256(even,1)),convert(_mm256_extracti128_si256(odd,1)),x);
    }
    float value() const {return reduce(_mm256_add_ps(_mm256_add_ps(a,b),_mm256_add_ps(c,d)));}
};
inline float dot(const u16* w,const float* x,int n) {
    Sum s;
    for (int j=0;j<n;j+=32) s.words(w+j,x+j);
    return s.value();
}
inline float dot(const float* w,const float* x,int n) {
    Sum s;
    for (int j=0;j<n;j+=32) s.floats(_mm256_loadu_ps(w+j),_mm256_loadu_ps(w+j+8),
                                    _mm256_loadu_ps(w+j+16),_mm256_loadu_ps(w+j+24),x+j);
    return s.value();
}
inline __m256i make_lut(u8 first) {
    alignas(16) u8 table[16];
    for(int i=0;i<16;++i) table[i]=u8(((i&8)<<4)|(first+(i&7)));
    return _mm256_broadcastsi128_si256(_mm_load_si128(reinterpret_cast<__m128i*>(table)));
}
inline void packed_dot(const u8* data,size_t size,int rows,int cols,const float* x,float* y) {
    // All common values are expanded directly in SIMD registers. Exceptional
    // rows are recomputed in the same order after restoring the sparse bytes.
    const size_t n=size_t(rows)*cols;
    require(data[0]<=120 && size>=2+3*n/2 && (size-2-3*n/2)%5==0);
    const auto table=make_lut(data[0]);
    const auto mask=_mm256_set1_epi8(15);
    auto* lo=data+1;
    auto* hi=lo+n;
    for(int i=0;i<rows;++i) {
        Sum s;
        for(int j=0;j<cols;j+=64,lo+=64,hi+=32) {
            const auto idx=_mm256_loadu_si256(reinterpret_cast<const __m256i*>(hi));
            s.codes(lo,_mm256_shuffle_epi8(table,_mm256_and_si256(mask,idx)),x+j);
            s.codes(lo+32,_mm256_shuffle_epi8(table,_mm256_and_si256(mask,_mm256_srli_epi16(idx,4))),x+j+32);
        }
        y[i]=s.value();
    }
    alignas(64) u16 corrected[M];
    int row=-1;
    for(const u8* p=hi;p!=data+size-1;p+=5) {
        u32 id; std::memcpy(&id,p,4); require(id<n);
        const int current=int(id)/cols;
        if(current!=row) {
            require(current>row);
            if(row>=0) y[row]=dot(corrected,x,cols);
            row=current;
            const u8* lower=data+1+row*cols;
            const u8* upper=data+1+n+row*cols/2;
            for(int j=0;j<cols;j+=64) {
                const auto idx=_mm256_loadu_si256(reinterpret_cast<const __m256i*>(upper+j/2));
                for(int k=0;k<2;++k) {
                    const auto a=_mm256_loadu_si256(reinterpret_cast<const __m256i*>(lower+j+32*k));
                    const auto b=_mm256_shuffle_epi8(table,_mm256_and_si256(mask,k?_mm256_srli_epi16(idx,4):idx));
                    const auto v=_mm256_unpacklo_epi8(a,b), w=_mm256_unpackhi_epi8(a,b);
                    auto dst=reinterpret_cast<__m256i*>(corrected+j+32*k);
                    _mm256_store_si256(dst,_mm256_permute2x128_si256(v,w,0x20));
                    _mm256_store_si256(dst+1,_mm256_permute2x128_si256(v,w,0x31));
                }
            }
        }
        corrected[id%cols]=u16(data[1+id]|(u16(p[4])<<8));
    }
    if(row>=0) y[row]=dot(corrected,x,cols);
}

struct Block {
    EntryInfo info;
    Bytes data;
    std::vector<u16> bf;
    std::vector<float> fp;
};
struct Store {
    Mode mode;
    int fd=-1;
    std::array<Block,N> blocks;
    Bytes compressed;
    std::vector<u16> temp;
    uint64_t io=0;
    unsigned long long active_bytes=0;
    Store(const Store&)=delete;
    Store& operator=(const Store&)=delete;
    void read_bytes(void* dest,size_t len,uint64_t off) {
        while(len) {
            auto r=pread(fd,dest,len,off);
            if(r<0 && errno==EINTR) continue;
            if(r<=0) throw std::runtime_error("short archive read");
            len-=r; off+=r; io+=r; dest=static_cast<u8*>(dest)+r;
        }
    }
    const u8* get(Block& b) {
        if(!b.data.empty()) return b.data.data();
        read_bytes(compressed.data(),b.info.size,b.info.offset);
        return compressed.data();
    }
    Store(Mode how,const char* path):mode(how),compressed(max_words*2+1),temp(max_words) {
        fd=open(path,O_RDONLY|O_CLOEXEC);
        if(fd<0) throw std::runtime_error("cannot open archive");
        char sig[8]; u32 count=0;
        read_bytes(sig,8,0); read_bytes(&count,4,8);
        require(!std::memcmp(sig,"ORCHBW01",8) && count==N);
        uint64_t pos=12+N*16;
        unsigned sizes[]={D,D,D*D,192*D,192*D,D*D,M*D,M*D,M*D};
        for(unsigned i=0;i<N;++i) {
            auto& b=blocks[i];
            read_bytes(&b.info,16,12+i*16);
            const auto [n,len,off]=b.info;
            require(off==pos && n==(i<48?1024*D:i==48?D:sizes[(i-49)%9]) && len>=1 && len<=n*2+1);
            pos+=len;
            if(n==D || how==Mode::dense || how==Mode::bf16) {
                decode(get(b),len,temp.data(),n);
                if(n==D || how==Mode::dense) {
                    b.fp.resize(n);
                    for(unsigned j=0;j<n;j++) b.fp[j]=expand(temp[j]);
                } else b.bf.assign(temp.begin(),temp.begin()+n);
            } else if(how==Mode::packed) {
                read_bytes(compressed.data(),len,off);
                if(compressed[len-1]==1 || compressed[len-1]==3) {
                    // Change only one entropy-coded tile at a time to vector lanes.
                    decode(compressed.data(),len,temp.data(),n);
                    auto lanes=encode(temp.data(),n,2);
                    std::vector<u16> proof(n);
                    decode(lanes.data(),lanes.size(),proof.data(),n);
                    require(std::equal(proof.begin(),proof.end(),temp.begin()));
                    b.data.assign(lanes.begin(),lanes.end());
                    b.info.size=static_cast<u32>(b.data.size());
                } else { b.data.assign(compressed.begin(),compressed.begin()+len); }
            }
            active_bytes+=b.data.size()+b.bf.size()*2+b.fp.size()*4;
        }
    }
    ~Store(){if(fd>=0)close(fd);}
    const float* norm(int k) const {return blocks[k].fp.data();}
    void matrix(int k, int cols,const float* x,float* y) {
        auto& b=blocks[k];
        int rows=int(b.info.n)/cols;
        if(!b.fp.empty()) {
            for(int i=0;i<rows;++i) y[i]=dot(b.fp.data()+i*cols,x,cols);
        } else if(!b.bf.empty()) {
            for(int i=0;i<rows;++i) y[i]=dot(b.bf.data()+i*cols,x,cols);
        } else {
            auto p=get(b);
            if(p[b.info.size-1]==2) packed_dot(p,b.info.size,rows,cols,x,y);
            else {
                decode(p,b.info.size,temp.data(),b.info.n);
                for(int i=0;i<rows;++i) y[i]=dot(temp.data()+i*cols,x,cols);
            }
        }
    }
    void embedding(unsigned id, float* x) {
        require(id<V);
        Block& b=blocks[id/1024];
        const unsigned start=(id%1024)*D;
        if(!b.fp.empty()) {std::copy_n(b.fp.data()+start,D,x); return;}
        const u16* w=b.bf.data();
        if(b.bf.empty()) {
            decode(get(b),b.info.size,temp.data(),b.info.n);
            w=temp.data();
        }
        for(unsigned j=0;j<D;++j) x[j]=expand(w[j+start]);
    }
};
}
