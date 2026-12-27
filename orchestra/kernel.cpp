// Per-group exact reconstruction on the fly. No activation quantization.
// A group holds 64 signed codes or 32 bytes with two 4-bit codes per byte.
#include <cstdint>

extern "C" void orchestra_gemv(const std::uint8_t* codes, const float* scales,
                                const float* x, float* y, int rows, int groups, int packed) {
    const int stride = packed ? 32 : 64;
    for (int i = 0; i < rows; ++i) {
        float out = 0.f;
        const auto* block = codes + i * groups * stride;
        for (int g = 0; g < groups; ++g, block += stride) {
            const auto* v = x + 64 * g;
            float sum = 0.f;
            if (packed) {
                for (int k = 0; k < 32; ++k) {
                    int a = (block[k] & 15) - 8;
                    int b = (block[k] >> 4) - 8;
                    sum += a * v[k] + b * v[k+32];
                }
            } else {
                for (int k = 0; k < 64; ++k) {
                    sum += (int(block[k]) - 128) * v[k];
                }
            }
            out += scales[i*groups+g] * sum;
        }
        y[i] = out;
    }
}
