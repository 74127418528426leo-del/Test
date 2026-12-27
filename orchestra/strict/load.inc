// Load independent packets with bounded per-thread scratch. Every slot has
// one writer. The offsets, byte counts and norms are fixed by the directory.
// No file mapping, pre-expanded checkpoint or persistent cache required.
#if defined(__AVX512BW__) && defined(__AVX512DQ__)
void parallel_stripes(){
    const int jobs=std::min(threads,4);
    struct Buffers {
        std::vector<u16> temp;
        Bytes compressed;
        Buffers():temp(max_words),compressed(2*max_words+1){}
    };
    std::vector<Buffers> buffers(jobs);
    std::array<std::exception_ptr,N> failures{};
    #pragma omp parallel for num_threads(jobs) schedule(dynamic,1)
    for(int k=0;k<int(N);k++){
        auto info=store.blocks[k].info;
        if(info.n==D)continue;
        try{
            auto& buf=buffers[omp_get_thread_num()];
            size_t done=0;
            while(done<info.size){
                auto got=pread(store.fd,buf.compressed.data()+done,info.size-done,info.offset+done);
                if(got<0&&errno==EINTR)continue;
                if(got<=0)throw std::runtime_error("incomplete packet");
                done+=size_t(got);
            }
            decode(buf.compressed.data(),info.size,buf.temp.data(),info.n);
            if(proof)proof->record(k,buf.temp.data(),info.n);
            const int cols=k>=49&&(k-49)%9==8?M:D;
            stripe[k].build(buf.temp.data(),info.n/cols,cols,wide);
        }catch(...){failures[k]=std::current_exception();}
    }
    for(unsigned k=0;k<N;k++){
        if(failures[k])std::rethrow_exception(failures[k]);
        auto& b=store.blocks[k];
        if(b.info.n==D){
            norm[k]=at::from_blob(b.fp.data(),{D},at::kFloat);
            bytes+=D*4;
        }else{
            store.io+=b.info.size;
            bytes+=stripe[k].size();
        }
    }
}
#endif
