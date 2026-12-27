#pragma once
#include "../strict/unpanel.hpp"
#if defined(__AVX512BW__) && defined(__AVX512DQ__)
namespace fusion {
// Each 96-byte stripe yields four ordered FP32 vectors. The two levels of
// unpack below are the inverse of the byte permutation in put(). No float
// arithmetic is used during decoding. Literal blocks retain every bit.
struct Stripe {
    int cols=0;
    bool wide=false;
    Bytes tags,bytes;
    std::vector<u32> offset;
    std::vector<u16> first;

    static inline __m512i lut(int tag){
        return _mm512_add_epi8(_mm512_broadcast_i32x4(
               _mm_setr_epi8(0,1,2,3,4,5,6,7,-128,-127,-126,-125,-124,-123,-122,-121)),
               _mm512_set1_epi8(char(tag)));
    }
    static inline void put(u8* p,int tag,int k,u16 w){
        int ix=(k&3)|((k&12)<<2)|((k&48)>>2);
        p[ix]=u8(w);
        if(tag==255)p[64+ix]=u8(w>>8);
        else{
            int h=(((w>>8)&127)-tag)|((w>>12)&8);
            p[64+ix%32]|=u8(h<<(4*(ix/32)));
        }
    }
    template<bool packed> static inline void read(const u8* p,__m512i table,
                                          __m512& a,__m512& b,__m512& c,__m512& d){
        auto lo=_mm512_loadu_si512(p);
        __m512i hi;
        if constexpr(packed){
            auto code=_mm256_loadu_si256(reinterpret_cast<const __m256i*>(p+64));
            auto index=_mm512_inserti64x4(_mm512_castsi256_si512(code),_mm256_srli_epi16(code,4),1);
            hi=_mm512_shuffle_epi8(table,_mm512_and_si512(index,_mm512_set1_epi8(15)));
        }else hi=_mm512_loadu_si512(p+64);
        auto l=_mm512_unpacklo_epi8(lo,hi),u=_mm512_unpackhi_epi8(lo,hi);
        auto z=_mm512_setzero_si512();
        a=_mm512_castsi512_ps(_mm512_unpacklo_epi16(z,l));
        b=_mm512_castsi512_ps(_mm512_unpackhi_epi16(z,l));
        c=_mm512_castsi512_ps(_mm512_unpacklo_epi16(z,u));
        d=_mm512_castsi512_ps(_mm512_unpackhi_epi16(z,u));
    }
    int height()const{return wide?R:B;}
    size_t size()const{return tags.size()+bytes.size()+offset.size()*4+first.size()*2;}
    void build(const u16* w,int rows,int n,bool fused){
        wide=fused;cols=n;
        const int nr=height(),nc=wide?64:S;
        require(rows>0&&rows<=int(M)&&rows%nr==0&&n>0&&n<=int(M)&&n%nc==0);
        offset.clear();tags.clear();bytes.clear();first.clear();
        if(wide)for(int r=0;r<rows;r++)first.push_back(w[r*n]);
        size_t size=0;
        for(int r=0;r<rows;r+=nr){
            offset.push_back(u32(size));
            for(int j=0;j<n;j+=nc){
                int lo=127,hi=0;
                for(int i=0;i<nr;i++)for(int k=0;k<nc;k++){
                    int col=j+k+int(wide);
                    int e=(w[(r+i)*n+(col==n?0:col)]>>8)&127;
                    lo=std::min(lo,e);hi=std::max(hi,e);
                }
                int tag=hi-lo<=7?std::min(lo,120):255;
                tags.push_back(u8(tag));
                size+=nr*nc/64*(tag==255?128:96);
            }
        }
        bytes.assign(size,0);
        u8* p=bytes.data();
        int t=0;
        for(int r=0;r<rows;r+=nr)for(int j=0;j<n;j+=nc){
            int tag=tags[t++],step=tag==255?128:96;
            if(wide){
                for(int i=0;i<R;i++,p+=step)for(int k=0;k<64;k++){
                    int a=j+k+1;
                    put(p,tag,k,w[(r+i)*n+(a==n?0:a)]);
                }
            }else{
                for(int k=0;k<nc;k+=2,p+=step)for(int i=0;i<2*B;i++)
                    put(p,tag,i,w[(r+i%B)*n+j+k+i/B]);
            }
        }
        require(p==bytes.data()+size);
        // Verify even literal paths, every outlier and the wraparound word.
        alignas(64) float tmp[B*M];
        for(int g=0;g<rows/nr;g++){
            unpack(g,tmp);
            for(int i=0;i<nr*n;i++){
                const float v=expand(w[g*nr*n+i]);
                require(!std::memcmp(&v,&tmp[i],4));
            }
        }
    }
    static inline void four(const u8* p,int tag,__m512& a,__m512& b,__m512& c,__m512& d){
        if(tag==255)read<false>(p,_mm512_setzero_si512(),a,b,c,d);
        else read<true>(p,lut(tag),a,b,c,d);
    }
    void unpack(int g,float* out)const{
        auto p=bytes.data()+offset[g];
        int nc=wide?64:S;
        auto tag=tags.data()+g*(cols/nc);
        if(wide){
            for(int j=0;j<cols;j+=64,tag++){
                for(int r=0;r<R;r++,p+=*tag==255?128:96){
                    __m512 a,b,c,d;
                    four(p,*tag,a,b,c,d);
                    float* dst=out+r*cols+j+1;
                    save(dst,a);save(dst+16,b);save(dst+32,c);
                    if(j+64==cols){
                        _mm512_mask_storeu_ps(dst+48,0x7fff,d);
                        out[r*cols]=expand(first[g*R+r]);
                    }else save(dst+48,d);
                }
            }
        }else{
            alignas(64) float tile[8][B];
            for(int j=0;j<cols;j+=S,tag++){
                for(int h=0;h<S;h+=8){
                    for(int k=0;k<8;k+=2,p+=*tag==255?128:96){
                        __m512 a,b,c,d;
                        four(p,*tag,a,b,c,d);
                        save(tile[k],a);save(tile[k]+16,b);
                        save(tile[k+1],c);save(tile[k+1]+16,d);
                    }
                    for(int i=0;i<B;i++)for(int k=0;k<8;k++)
                        out[i*cols+j+h+k]=tile[k][i];
                }
            }
        }
    }
    void embedding(int row,float* dst)const{
        const int nr=height();
        alignas(64) float tmp[B*D];
        require(cols==int(D)&&row>=0&&size_t(row/nr)<offset.size());
        unpack(row/nr,tmp);
        std::copy_n(tmp+(row%nr)*cols,cols,dst);
    }
    template<bool packed> static inline void narrow_block(const u8* p,int tag,
                                                const float* x,__m512 (*acc)[2],bool first){
        auto table=lut(tag);
        for(int k=0;k<S;k+=2,p+=packed?96:128){
            __m512 a,b,c,d;
            read<packed>(p,table,a,b,c,d);
            int l=first&&k<4?0:k%4,r=first&&k<4?0:k%4+1;
            const auto x0=broadcast(x[k]),x1=broadcast(x[k+1]);
            acc[l][0]+=a*x0;acc[l][1]+=b*x0;
            acc[r][0]+=c*x1;acc[r][1]+=d*x1;
        }
    }
    void narrow(int g,const float* x,float* dst)const{
        __m512 acc[4][2]{};
        auto p=bytes.data()+offset[g];
        auto tag=tags.data()+g*(cols/S);
        for(int j=0;j<cols;j+=S,tag++){
            if(*tag==255){narrow_block<false>(p,0,x+j,acc,j==0);p+=128*S/2;}
            else {narrow_block<true>(p,*tag,x+j,acc,j==0);p+=96*S/2;}
        }
        for(int k=0;k<2;k++)
            save(dst+g*B+k*16,(acc[0][k]+acc[2][k])+(acc[1][k]+acc[3][k]));
    }
    template<bool packed,bool last> static inline void wide_block(const u8* p,int tag,
                                            const float* x,__m512* sums,float* y){
        auto table=lut(tag);
        auto x0=_mm512_loadu_ps(x),x1=_mm512_loadu_ps(x+16),x2=_mm512_loadu_ps(x+32);
        auto x3=last?_mm512_maskz_loadu_ps(0x7fff,x+48):_mm512_loadu_ps(x+48);
        for(int r=0;r<R;r++,p+=packed?96:128){
            __m512 a,b,c,d;
            read<packed>(p,table,a,b,c,d);
            auto sum=_mm512_fmadd_ps(a,x0,sums[r]);
            sum=_mm512_fmadd_ps(b,x1,sum);
            sum=_mm512_fmadd_ps(c,x2,sum);
            if constexpr(last)y[r]=Aligned::fold(_mm512_mask3_fmadd_ps(d,x3,Aligned::seed(Aligned::fold(sum)),0x7fff));
            else sums[r]=_mm512_fmadd_ps(d,x3,sum);
        }
    }
    void group(int g,const float* x,float* y)const{
        if(!wide){narrow(g,x,y);return;}
        __m512 sums[R];
        y+=g*R;
        for(int r=0;r<R;r++)sums[r]=Aligned::seed(expand(first[g*R+r])*x[0]);
        auto p=bytes.data()+offset[g];
        auto tags0=tags.data()+g*(cols/64);
        for(int j=0;j<cols;j+=64){
            int tag=*tags0++;
            if(tag==255){
                if(j+64==cols)wide_block<false,true>(p,0,x+j+1,sums,y);
                else wide_block<false,false>(p,0,x+j+1,sums,y);
                p+=128*R;
            }else{
                if(j+64==cols)wide_block<true,true>(p,tag,x+j+1,sums,y);
                else wide_block<true,false>(p,tag,x+j+1,sums,y);
                p+=96*R;
            }
        }
    }
};
}
#endif
