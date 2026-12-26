// Expand one projection just before the reference FP32 operation. In the hot
// loop a pair of 32-lane strips shares one byte of exponent data per pair.
#include <cstdint>
#include <cstring>

extern "C" void expand_bf16(const std::uint8_t* __restrict__ sm,
                            const std::uint8_t* __restrict__ ex,
                            float* __restrict__ out,
                            int groups, int first) {
    for (int g=0; g<groups; ++g, sm+=64, ex+=32, out+=64) {
        for (int j=0; j<32; ++j) {
            const auto convert = [first](unsigned code, unsigned e) {
                std::uint32_t u = ((code & 128u)<<24) | ((first+e)<<23) | ((code&127u)<<16);
                float x;
                std::memcpy(&x, &u, sizeof(x));
                return x;
            };
            out[j] = convert(sm[j], ex[j]&15u);
            out[j+32] = convert(sm[j+32], ex[j]>>4);
        }
    }
}
