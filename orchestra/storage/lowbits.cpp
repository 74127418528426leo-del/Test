// Optimistic codelength test. Hand the decoder the upper twelve bits,
// an independent predictor and a fitted residual histogram per 16 words.
// Each table uses an ideal, independent symbol model. This test cannot
// bound arbitrary lossless codes. Arithmetic is integer throughout.
#include <algorithm>
#include <array>
#include <cstdint>
#include <limits>

namespace {
constexpr int cost[17]={0,4096,6144,7418,8192,8591,8693,8548,8192,7649,6943,6088,5099,3987,2761,1430,0};
struct Group {
    uint8_t word[16],left[16],above[16],higher[16];
    int fit(int a,int b,const uint8_t* second)const{
        unsigned freq[16]{};
        for(int i=0;i<16;i++){
            unsigned k=unsigned(word[i]-a*left[i]-b*second[i])&15;
            freq[k]++;
        }
        int total=0;
        for(auto f:freq)total+=cost[f];
        return total;
    }
    void run(uint64_t* totals)const{
        int raw=fit(0,0,above),spatial=raw,combined=raw;
        for(int a=0;a<16;a++)for(int b=0;b<16;b++){
            spatial=std::min(spatial,fit(a,b,above));
            combined=std::min(combined,fit(a,b,higher));
        }
        totals[0]+=raw;
        totals[1]+=spatial;
        totals[2]+=std::min(spatial,combined);
    }
};
}

extern "C" int evaluate_lowbits(const uint16_t* weights,int h,int w,uint64_t* out){
    if(!weights||!out||h<1||h>49152||w<16||w>1536||w%16||(h!=1&&h%4))return -1;
    const int gh=h==1?1:4,gw=16/gh;
    uint64_t first=0,second=0,third=0;
    #pragma omp parallel for schedule(static) reduction(+:first,second,third)
    for(int g=0;g<h*w/16;g++){
        int r=(g/(w/gw))*gh,c=(g%(w/gw))*gw;
        Group group{};
        for(int i=0;i<16;i++){
            int y=r+i/gw,x=c+i%gw,index=y*w+x;
            group.word[i]=weights[index]&15;
            group.left[i]=x?weights[index-1]&15:0;
            group.above[i]=y?weights[index-w]&15:0;
            group.higher[i]=(weights[index]>>4)&15;
        }
        uint64_t totals[3]{};
        group.run(totals);
        first+=totals[0];second+=totals[1];third+=totals[2];
    }
    out[0]=first;out[1]=second;out[2]=third;
    return 0;
}
