#include "codec.hpp"

extern "C" int compress_tile(const uint16_t* src, unsigned words, uint8_t* dst, int codec) {
    try {
        tiles::require(codec==1 || codec==2);
        auto b=tiles::encode(src,words,codec);
        std::memcpy(dst,b.data(),b.size());
        return int(b.size());
    } catch (...) {return -1;}
}
extern "C" int expand_tile(const uint8_t* src, unsigned bytes, uint16_t* dst, unsigned words) {
    try {
        tiles::decode(src,bytes,dst,words);
        return 0;
    } catch (...) {return -1;}
}
