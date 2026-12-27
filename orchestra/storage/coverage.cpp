// Enumerate exact length-four matches and derive an integer lower bound
// for the restricted family described in STORAGE.md. Hashes only partition
// work. Every match is established using the full four-word key.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <iomanip>
#include <limits>
#include <stdexcept>
#include <vector>

using u64=uint64_t;
using u32=uint32_t;
using u16=uint16_t;
using u8=uint8_t;
constexpr u64 signs=0x8000800080008000ULL;
void need(bool ok){if(!ok)throw std::runtime_error("invalid input");}

struct Matrix {
    u32 start,h,w,family;
    u32 count()const{return h*w;}
    u32 address(u32 off,bool column)const{
        return start+(column?(off%h)*w+off/h:off);
    }
};
struct Span {
    u64 key;
    u32 off;
    u16 layer;
    u8 column;
};
u64 canonical(u64 v){
    u64 r=((v&65535)<<48)|((v&0xffff0000ULL)<<16)|((v>>16)&0xffff0000ULL)|(v>>48);
    return std::min({v,r,v^signs,r^signs});
}
// Equal keys always land in the same partition, regardless of the bucket count.
u32 bucket(u64 x,u32 parts){
    x^=x>>31;x*=0x9e3779b97f4a7c15ULL;
    return u32(x>>32)%parts;
}
struct Cost{
    u64 words=0,contexts=0,bits=0,huffman=0;
    long double entropy=0;
    void group(const u32* f){
        u32 sum=0,a[16];int m=0;
        for(int i=0;i<16;++i)if(f[i]){a[m++]=f[i];sum+=f[i];}
        if(!m)return;
        words+=sum;contexts++;
        for(int i=0;i<m;++i){
            // floor(log2(sum / count)) is computed with integers.
            const u32 count=a[i];
            bits+=u64(count)*(31-__builtin_clz(sum/count));
            entropy+=count*std::log2(static_cast<long double>(sum)/count);
        }
        std::sort(a,a+m,std::greater<u32>());
        while(m>1){
            u32 z=a[m-2]+a[m-1];huffman+=z;
            int i=m-2;
            while(i>0&&a[i-1]<z){a[i]=a[i-1];i--;}
            a[i]=z;--m;
        }
    }
    void print()const{
        std::cout<<"{\"mandatory_words\":"<<words<<",\"contexts\":"<<contexts
                 <<",\"integer_bits\":"<<bits<<",\"entropy_bits\":"<<std::setprecision(16)
                 <<double(entropy)<<",\"prefix_bits\":"<<huffman<<"}";
    }
};
int main(int argc,char** argv){
    try{
        need(argc==4||argc==5);
        std::ifstream in(argv[1],std::ios::binary),layout(argv[2]);
        u32 parts=std::stoul(argv[3]);
        need(parts>=1&&parts<=32);
        u64 head;layout>>head;
        in.seekg(head);
        Matrix a{};
        std::vector<Matrix> matrices;
        u64 n=0;
        while(layout>>a.start>>a.h>>a.w>>a.family){
            need(a.start==n && a.h && a.w && a.family<8 && n+u64(a.h)*a.w<(1ULL<<30));
            n+=u64(a.h)*a.w;
            matrices.push_back(a);
        }
        need(layout.eof()&&n>0&&matrices.size()<65536);
        std::vector<u16> weights(n);
        need(bool(in.read(reinterpret_cast<char*>(weights.data()),n*2)));
        need(in.peek()==EOF);
        std::vector<u8> free(n,0);
        u64 windows=0,duplicate_keys=0,marked_windows=0;
        for(u32 part=0;part<parts;part++){
            std::vector<Span> spans;
            spans.reserve(size_t(n*2/parts)+n/(8*parts)+4096);
            for(u16 k=0;k<matrices.size();k++){
                auto mat=matrices[k];
                for(u8 col=0;col<2;col++){
                    if(col&&(mat.w==1||mat.h==1))continue;
                    u64 key=0;
                    for(u32 j=0;j<mat.count();j++){
                        key=(key<<16)|weights[mat.address(j,col)];
                        if(j<3)continue;
                        u64 z=canonical(key);
                        if(bucket(z,parts)==part)spans.push_back({z,j-3,k,col});
                    }
                }
            }
            windows+=spans.size();
            std::sort(spans.begin(),spans.end(),[](const Span& a,const Span& b){return a.key<b.key;});
            for(size_t i=0;i<spans.size();){
                size_t end=i+1;
                while(end<spans.size()&&spans[i].key==spans[end].key)end++;
                if(end-i>1){
                    duplicate_keys++;marked_windows+=end-i;
                    for(size_t j=i;j<end;j++){
                        auto s=spans[j];
                        for(u32 d=0;d<4;d++)free[matrices[s.layer].address(s.off+d,s.column)]=1;
                    }
                }
                i=end;
            }
        }
        if(argc==5){
            std::ofstream m(argv[4],std::ios::binary);
            need(bool(m.write(reinterpret_cast<const char*>(free.data()),free.size())));
        }
        Cost cost;
        std::vector<u32> counts(1u<<24);
        std::cout<<"{\"words\":"<<n<<",\"windows\":"<<windows<<",\"duplicate_keys\":"<<duplicate_keys
                 <<",\"free_windows\":"<<marked_windows<<",\"free_words\":"<<std::count(free.begin(),free.end(),1)
                 <<",\"by_family\":[";
        for(int family=0;family<8;family++){
            std::fill(counts.begin(),counts.end(),0);
            Cost sub;
            for(auto m:matrices)if(m.family==u32(family)){
                for(u32 i=0;i<m.count();i++){
                    u32 t=m.start+i;
                    if(free[t])continue;
                    u32 left=i%m.w?weights[t-1]&15:0;
                    u32 above=i>=m.w?weights[t-m.w]&15:0;
                    u32 pos=(above<<20)|(left<<16)|weights[t];
                    counts[pos]++;
                }
            }
            for(size_t i=0;i<counts.size();i+=16)sub.group(counts.data()+i);
            cost.contexts+=sub.contexts;cost.words+=sub.words;
            cost.bits+=sub.bits;cost.entropy+=sub.entropy;cost.huffman+=sub.huffman;
            if(family)std::cout<<",";
            sub.print();
        }
        std::cout<<"],\"total\":";
        cost.print();std::cout<<"}\n";return 0;
    }catch(const std::exception& e){std::cerr<<e.what()<<"\n";return 1;}
}
