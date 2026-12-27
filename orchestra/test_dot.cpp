// Independent equivalence test for the direct 12-bit matrix-vector path.
#include "native/direct.hpp"
#include <iostream>
#include <random>

int main() {
    using namespace direct;
    std::mt19937 gen(391);
    constexpr int rows=61;
    for (int cols : {192,576,1536}) {
        std::vector<u16> w(cols*rows);
        std::vector<float> expanded(cols*rows), x(cols), result(rows);
        for(int round=0; round<32; ++round) {
            for (auto& a:x) a=(int(gen()%10000)-5000)/5000.f;
            for(size_t j=0;j<w.size();++j) {
                auto& a=w[j];
                unsigned h=53+gen()%8;
                if(round && (j%cols==0 || j%cols==size_t(cols-1) || gen()%43==0))
                    h=round%2?40:65;
                a=u16((h<<8)|(gen()&0x80ff));
                expanded[j]=expand(a);
            }
            auto block=encode(w.data(),w.size(),2);
            if(block.back()!=2) return 1;
            packed_dot(block.data(),block.size(),rows,cols,x.data(),result.data());
            for(int i=0;i<rows;++i) {
                auto f=dot(expanded.data()+i*cols,x.data(),cols);
                auto b=dot(w.data()+i*cols,x.data(),cols);
                if(!std::isfinite(f) || std::memcmp(&result[i],&f,4) || std::memcmp(&b,&f,4))
                    return 2;
            }
        }
    }
    std::cout<<"All 5856 packed dot products matched dense FP32 byte for byte.\n";
    return 0;
}
