#pragma once
#include "../native/direct.hpp"
#include <openssl/sha.h>
#include <array>
#include <stdexcept>
#include <string>

namespace strict {
// The expected value is SHA256 of the 319 binary tile hashes in directory
// order, derived independently from the original safetensors file in
// strict/boundaries.py. No hash supplied by the input archive is trusted.
struct Integrity {
    using Word=direct::u16;
    using Digest=std::array<unsigned char,SHA256_DIGEST_LENGTH>;
    static constexpr char expected[]="17ea8ec2e9c491a5777d316926648f3982f2394c9d71ea14187d5fb0e50e6c76";
    std::array<Digest,direct::N> parts{};
    std::array<bool,direct::N> present{};
    // A distinct array element belongs to each worker. Never use a bitset
    // here as adjacent bits would share a writable word.
    void record(unsigned i,const Word* w,size_t n){
        if(i>=direct::N||present[i]||!SHA256(reinterpret_cast<const unsigned char*>(w),
                                          2*n,parts[i].data()))
            throw std::runtime_error("invalid block digest");
        present[i]=true;
    }
    void norms(const direct::Store& store){
        Word words[direct::D];
        for(unsigned i=0;i<direct::N;i++){
            const auto& b=store.blocks[i];
            if(b.info.n!=direct::D)continue;
            if(b.fp.size()!=direct::D)throw std::runtime_error("missing normalization vector");
            for(unsigned j=0;j<direct::D;j++){
                uint32_t x;
                std::memcpy(&x,&b.fp[j],sizeof(x));
                if(x&65535)throw std::runtime_error("invalid BF16 expansion");
                words[j]=Word(x>>16);
            }
            record(i,words,direct::D);
        }
    }
    std::string root() const {
        for(auto ok:present)if(!ok)throw std::runtime_error("missing block digest");
        static_assert(sizeof(parts)==direct::N*SHA256_DIGEST_LENGTH);
        Digest value;
        if(!SHA256(reinterpret_cast<const unsigned char*>(&parts),sizeof(parts),value.data()))
            throw std::runtime_error("digest calculation failed");
        std::string hex;
        for(auto b:value){
            hex+="0123456789abcdef"[b>>4];
            hex+="0123456789abcdef"[b&15];
        }
        return hex;
    }
    void verify() const {
        if(root()!=expected)throw std::runtime_error("loaded weights differ from the original");
    }
};
}
