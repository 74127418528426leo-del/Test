// Exhaust the actually stored BF16 matrices, independent of attention and
// generation. Run the archive identity check first. Compile on the target CPU.
#include "strict/unpanel.hpp"
#include <iostream>
using namespace strict;
int main(int argc,char** argv){
    if(argc!=2){std::cerr<<"expected the verified archive path\n";return 1;}
    Store input(Mode::stream,argv[1]);
    std::vector<float> dst(max_words+1);
    size_t n=0,norms=0,panels=0,rotations=0;
    unsigned tiles=0;
    for(unsigned k=0;k<N;k++){
        auto& b=input.blocks[k];
        const int count=b.info.n;
        if(count==int(D)){norms+=count;continue;}
        int cols=k>=49&&((k-49)%9==8)?M:D;
        int rows=count/cols;
        auto src=input.temp.data();
        decode(input.get(b),b.info.size,src,count);
        auto check=[&](){
            require(dst[count]==-1189.0f);
            for(int i=0;i<count;i++){
                auto expected=expand(src[i]);
                if(std::memcmp(&expected,&dst[i],4)){
                    std::cerr<<"mismatch in tile "<<k<<" at "<<i<<"\n";
                    throw std::runtime_error("float32 expansion");
                }
            }
            return count;
        };
        std::fill_n(dst.data(),count+1,-1189.0f);
        Panel panel;
        panel.build(src,rows,cols,true);
        #pragma omp parallel for schedule(static)
        for(int g=0;g<rows/B;g++)unpanel(panel,g,dst.data());
        panels+=check();
#if defined(__AVX512BW__) && defined(__AVX512DQ__)
        std::fill_n(dst.data(),count+1,-1189.0f);
        fusion::Aligned wide;
        wide.build(src,rows,cols);
        #pragma omp parallel for schedule(static)
        for(int g=0;g<rows/fusion::R;g++)unrotate(wide,g,dst.data());
        rotations+=check();
#endif
        ++tiles;
        n+=count;
    }
    require(tiles==258&&n==134479872&&norms==35136&&panels==n);
#if defined(__AVX512BW__) && defined(__AVX512DQ__)
    require(rotations==n);
#endif
    std::cout<<"{\"matrices_and_chunks\":"<<tiles<<",\"matrix_entries\":"<<n
        <<",\"separate_norm_entries\":"<<norms<<",\"unpanel_identical\":"<<panels
        <<",\"unrotate_identical\":"<<rotations<<"}\n";
}
