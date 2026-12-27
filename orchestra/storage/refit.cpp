// CPU-only rate optimization for the encoder. All decoder inputs are
// unchanged. The optimizer must beat the actual old packet, including tables.
#include "../native/codec.hpp"

namespace {
using namespace tiles;
using namespace shape;
constexpr int unit=1024;
struct Cost {
    u16 tab[means][8][alphabet_size];
    Cost(){
        for(int m=0;m<means;m++)for(int i=0;i<8;i++){
            auto c=tables().t[m][i].cdf;
            for(int j=0;j<alphabet_size;j++){
                int extra=j==escape?16:0;
                tab[m][i][j]=u16(std::round(unit*(precision+extra-std::log2(c[j+1]-c[j]))));
            }
        }
    }
    unsigned operator()(u16 word,int row,int col,int mean)const{
        int s=127*8+row+col-256;
        int sym=((word&32767)>>4)-((s/8+first)*8);
        if(sym<0||sym>=stride)sym=escape;
        else if(((word&32768)!=0)!=(mean<128))sym+=stride;
        return tab[std::abs(mean-128)][s%8][sym];
    }
};

// Estimate the change in the description length for the side table after
// removing the old symbol. Everything common to all choices cancels out.
struct Penalty {
    int count[256]{};
    std::vector<int> marginal;
    explicit Penalty(const Bytes& table):marginal(table.size()+1){
        for(auto x:table)count[x]++;
        marginal[0]=24*unit;
        for(size_t n=1;n<marginal.size();n++)
            marginal[n]=-int(std::round(unit*((n+1)*std::log2(n+1)-n*std::log2(n))));
    }
    int operator()(int v) const {return marginal[count[v]];}
};

template<int which> void improve(const u16* w,Stats& s,int radius){
    static const Cost cost;
    auto& table=which==0?s.row:which==1?s.col:s.mu;
    Penalty side(table);
    for(int index=0;index<int(table.size());index++){
        int old=table[index],best=old;
        side.count[old]--;
        const int lower=std::max(old-radius,which==2?112:1);
        const int upper=std::min(old+radius,which==2?144:255);
        int64_t low=INT64_MAX;
        for(int v=lower;v<=upper;v++){
            int64_t candidate=side(v);
            if constexpr(which==0){
                for(int j=0;j<s.cols;j++)
                    candidate+=cost(w[index*s.cols+j],v,s.col[j],s.mu[j]);
            }else{
                int col=which==1?v:s.col[index],mean=which==2?v:s.mu[index];
                for(int i=0;i<s.rows;i++)
                    candidate+=cost(w[i*s.cols+index],s.row[i],col,mean);
            }
            if(candidate<low||(candidate==low&&v==old)){low=candidate;best=v;}
        }
        table[index]=u8(best);
        side.count[best]++;
    }
}
}

extern "C" int refit(const uint16_t* src,unsigned n,int width,uint8_t* dst,unsigned limit){
    try{
        if(n<65536||n>1048576||(width!=576&&width!=1536)||n%width)return 0;
        Stats s(n,width);
        if(!s.fit(src))return 0;
        int chosen=0;
        for(int radius:{2,1,1}){
            improve<0>(src,s,radius);
            improve<1>(src,s,radius);
            improve<2>(src,s,1);
            auto packet=serialize(src,n,s);
            packet.push_back(3);
            if(packet.size()>=limit)continue;
            std::vector<u16> verify(n);
            decode(packet.data(),packet.size(),verify.data(),n);
            if(std::memcmp(verify.data(),src,2*n))return -1;
            std::memcpy(dst,packet.data(),packet.size());
            chosen=int(packet.size());
            limit=unsigned(chosen);
        }
        return chosen;
    }catch(...){return -1;}
}
