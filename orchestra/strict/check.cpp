#include "stream.hpp"
#include "wide.hpp"
#include <iostream>
#include <random>
using namespace strict;

int main(){
    std::mt19937 gen(7713);
    size_t checked=0;
    for(int n:{576,1536}) for(int m:{192,576,1024,1536}) {
        std::vector<u16> w(n*m);
        std::vector<float> x(n),y(m),ref(m),emb(n);
        for(int variant=0;variant<3;variant++){
            for(auto& v:x)v=(int(gen()%200000)-100000)*.000013621f;
            for(size_t i=0;i<w.size();i++)
                w[i]=u16(((54+gen()%8)<<8)|(gen()&0x80ff));
            if(variant==1) for(size_t i=0;i<w.size();i+=3547)w[i]=0x8000;
            if(variant==2) for(size_t i=0;i<w.size();i+=3)w[i]=u16(0x4100+gen()%256);
            for(int r=0;r<m;r++)ref[r]=reference_row(w.data()+r*n,x.data(),n);
            for(int r=0;r<m;r+=8)wide_rows(w.data()+r*n,x.data(),n,y.data()+r);
            for(int r=0;r<m;r++){
                float target=reference_wide(w.data()+r*n,x.data(),n);
                if(std::memcmp(&target,&y[r],4))return 5;
            }
            checked+=m;
            auto encoded=encode(w.data(),std::min<size_t>(w.size(),size_t(n)*192),2);
            std::vector<u16> unpacked(size_t(n)*192);
            materialize(encoded.data(),encoded.size(),unpacked.data(),unpacked.size());
            if(!std::equal(unpacked.begin(),unpacked.end(),w.begin()))return 3;
            for(int i=0;i<m;i+=8)stream_rows(w.data()+size_t(i)*n,x.data(),n,y.data()+i);
            if(std::memcmp(y.data(),ref.data(),m*4))return 4;
            checked+=m;
            for(bool packed:{true,false}){
                Panel p;
                p.build(w.data(),m,n,packed);
                for(int g=0;g<m/B;g++)p.group(g,x.data(),y.data());
                if(std::memcmp(y.data(),ref.data(),m*4))return 1;
                checked+=m;
                for(int r=0;r<m;r+=5){
                    p.embedding(r,emb.data());
                    for(int c=0;c<n;c++)if(emb[c]!=expand(w[r*n+c]))return 2;
                }
            }
        }
    }
    std::cout<<checked<<" exact projections; "<<U*32<<"-bit SIMD.\n";
}
