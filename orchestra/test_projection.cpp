// Validation shim for the real CPU probe samples. No reference outputs are used at inference.
#include "strict/stream.hpp"
#include "strict/wide.hpp"

extern "C" int sample(const uint16_t* w,const float* x,float* out,int width,int fused){
    if(!w||!x||!out||(width!=576&&width!=1536))return -1;
    for(int i=0;i<192;i+=8)
        (fused?strict::wide_rows:strict::stream_rows)(w+i*width,x,width,out+i);
    return 0;
}
