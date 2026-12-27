// Test both reduction trees against the independent single-row functions.
#include "fusion/stripe.hpp"
#include <iostream>
#include <random>
using namespace strict;
int main(int argc,char** argv){
#if defined(__AVX512BW__) && defined(__AVX512DQ__)
    std::mt19937 rng(9233);
    uint64_t words=0,dots=0;
    auto test=[&](const u16* w,int rows,int cols){
        std::vector<float> x(cols),y(rows);
        for(auto& v:x)v=(int(rng()%200000)-100000)*.000014631f;
        for(bool wide:{true,false}){
            fusion::Stripe s;
            s.build(w,rows,cols,wide);
            for(int i=0;i<rows/s.height();i++)s.group(i,x.data(),y.data());
            for(int j=0;j<rows;j++){
                auto want=(wide?reference_wide:reference_row)(w+j*cols,x.data(),cols);
                if(std::memcmp(&want,&y[j],4))throw std::runtime_error("dot j="+std::to_string(j)+" fused="+std::to_string(wide)+" want="+std::to_string(want)+" observed="+std::to_string(y[j]));
            }
            dots+=rows;
            words+=size_t(rows)*cols;
        }
    };
    if(argc==2){
        Store src(Mode::stream,argv[1]);
        for(int k=0;k<int(N);k++){
            auto& b=src.blocks[k];
            if(b.info.n==D)continue;
            int cols=k>=49&&(k-49)%9==8?M:D;
            decode(src.get(b),b.info.size,src.temp.data(),b.info.n);
            test(src.temp.data(),b.info.n/cols,cols);
        }
        require(words==2*134479872ull);
    }else{
        for(int cols:{576,1536})for(int rows:{192,576,1024,1536}){
            std::vector<u16> data(rows*cols);
            for(auto& v:data)v=u16(((53+rng()%8)<<8)|(rng()&0x80ff));
            test(data.data(),rows,cols);
            for(size_t j=0;j<data.size();j+=3023)data[j]=0x8000;
            test(data.data(),rows,cols);
        }
    }
    std::cout<<"{\"words_tested\":"<<words<<",\"dots_tested\":"<<dots<<"}\n";
#else
    std::cout<<"AVX-512 unavailable\n";
#endif
}
