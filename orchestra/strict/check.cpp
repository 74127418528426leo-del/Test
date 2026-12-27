#include "stream.hpp"
#include "reuse.hpp"
#include "unpanel.hpp"
#include "wide.hpp"
#include "../fusion/fused.hpp"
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
                std::vector<float> dense(n*m);
                for(int g=0;g<m/B;g++)unpanel(p,g,dense.data());
                for(int j=0;j<n*m;j++){
                    auto z=expand(w[j]);
                    if(std::memcmp(&z,&dense[j],4))return 11;
                }
                for(int g=0;g<m/B;g++)p.group(g,x.data(),y.data());
                if(std::memcmp(y.data(),ref.data(),m*4))return 1;
                checked+=m;
                std::vector<float> other(m),back(x.rbegin(),x.rend());
                for(int g=0;g<m/B;g++)pair_group(p,g,x.data(),back.data(),y.data(),other.data());
                if(std::memcmp(y.data(),ref.data(),m*4))return 9;
                for(int r=0;r<m;r++){
                    float z=reference_row(w.data()+r*n,back.data(),n);
                    if(std::memcmp(&z,&other[r],4))return 10;
                }
                checked+=m*2;
                for(int r=0;r<m;r+=5){
                    p.embedding(r,emb.data());
                    for(int c=0;c<n;c++)if(emb[c]!=expand(w[r*n+c]))return 2;
                }
            }
            for(auto &v:w)v=u16(((53+gen()%8)<<8)|(gen()&0x80ff));
            for(size_t i=0;i<w.size();i+=2231)w[i]=0x3541;
            const size_t limit=size_t(192)*n;
            auto lanes=encode(w.data(),limit,2);
            if(lanes.back()!=2)return 6;
            fusion::Pieces src(lanes.data(),lanes.size(),limit);
            for(bool wide:{false,true}){
                for(int ix=0;ix<5;ix++)fusion::process(src,24*ix/5,24*(ix+1)/5,n,x.data(),y.data(),wide);
                for(int i=0;i<192;i++){
                    float z=(wide?reference_wide:reference_row)(w.data()+i*n,x.data(),n);
                    if(std::memcmp(&z,y.data()+i,4))return 7;
                }
                checked+=192;
            }
#if defined(__AVX512BW__) && defined(__AVX512DQ__)
            fusion::Aligned aligned;
            aligned.build(w.data(),m,n);
            std::vector<float> plain(n*m+1,7.f);
            for(int ix=0;ix<m/8;ix++)unrotate(aligned,ix,plain.data());
            if(plain.back()!=7.f)return 12;
            for(int j=0;j<n*m;j++){
                auto z=expand(w[j]);
                if(std::memcmp(&z,&plain[j],4))return 13;
            }
            for(int ix=0;ix<m/8;ix++)aligned.group(ix,x.data(),y.data());
            for(int i=0;i<m;i++){
                float z=reference_wide(w.data()+i*n,x.data(),n);
                if(std::memcmp(&z,y.data()+i,4))return 8;
            }
            checked+=m;
#endif
        }
    }
    std::cout<<checked<<" exact projections; "<<U*32<<"-bit SIMD.\n";
}
