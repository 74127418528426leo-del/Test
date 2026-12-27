#include "../native/codec.hpp"
// Return zero when the previous packet is smaller. No part of that previous
// packet is needed for decoding a new one.
extern "C" int improve_tile(const uint8_t* src,unsigned len,unsigned n,
                            int prior,uint8_t* dst) {
    using namespace tiles;
    try{
        require(n<=1048576&&len&&len<=2*n+1);
        if(src[len-1]!=3)return 0;
        std::vector<u16> w(n);
        decode(src,len,w.data(),n);
        Reader in{src,src+len-1};
        const int width=in.read<u16>();
        conditional::validate(n,width,prior);
        shape::Stats s(n,width);
        shape::read_array(in,s.row);shape::read_array(in,s.col);shape::read_array(in,s.mu);
        auto packet=conditional::pack(w.data(),n,s,prior);
        if(packet.size()>=len)return 0;
        std::memcpy(dst,packet.data(),packet.size());
        return int(packet.size());
    }catch(...){return -1;}
}
