"""Flip one low bit in a disposable copy of a conditional packet.
Use the very last symbol so no later prediction depends on the change.
Require an otherwise decodable packet and rejection by the source digest.
"""
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse
import ctypes
import json
import shutil
import subprocess
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from run import verify_file
from reference import digest
import weights


def last_location(td,packet,n):
    helper=td/'offset.cpp'
    helper.write_text('''
#include "native/codec.hpp"
extern "C" int find_last(const uint8_t* p,int len,int n){
    using namespace tiles;
    try {
        if(len<8||p[len-1]!=4)return -1;
        Reader in{p,p+len-1};
        int width=in.read<u16>(), prior=in.read<u16>();
        conditional::validate(n,width,prior);
        shape::Stats s(n,width);
        shape::read_array(in,s.row);
        shape::read_array(in,s.col);
        shape::read_array(in,s.mu);
        return int(in.take(n/2)-p)+n/2-1;
    }catch(...){return -1;}
}
''')
    lib=td/'offset.so'
    subprocess.run(['g++','-std=c++17','-I',HERE.parent,'-O2','-shared','-fPIC',helper,'-o',lib],check=True)
    fn=ctypes.CDLL(str(lib)).find_last
    fn.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_int]
    return fn(packet,len(packet),n)


def experiment(archive):
    verify_file(archive,4)
    before=digest(archive)
    with TemporaryDirectory() as folder:
        td=Path(folder)
        tmp=td/'working.orc'
        shutil.copyfile(archive,tmp)
        with tmp.open('r+b') as f:
            index,_=weights.directory(f)
            key,j,n,size,off=index[-1]
            f.seek(off)
            packet=f.read(size)
            last=last_location(td,packet,n)
            if not 0<last<size-1:
                raise ValueError('need a conditional packet')
            f.seek(off+last)
            f.write(bytes([packet[last]^16]))
            f.seek(off)
            other=f.read(size)
        lib=weights.codec()
        def expand(b):
            raw=ctypes.create_string_buffer(2*n)
            if lib.expand_tile(b,size,raw,n):raise ValueError('unexpected parser error')
            return raw.raw
        a,b=map(expand,(packet,other))
        if a[:-2]!=b[:-2] or int.from_bytes(a[-2:],'little')^int.from_bytes(b[-2:],'little')!=1:
            raise ValueError('expected exactly one low bit to differ')
        try:
            verify_file(tmp,4)
        except ValueError as exc:
            if str(exc)!='original weight digest does not match':
                raise
            reason=str(exc)
        else:
            raise AssertionError('accepted modified weights')
        if before!=digest(archive):raise ValueError('source changed')
        return dict(archive=before,tensor=key,weight_index=j+n-1,archive_offset=off+last,
                    xor_byte=16,weight_bits_changed=1,decodable=True,rejected=True,reason=reason)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('archive',type=Path)
    args=cli.parse_args()
    print(json.dumps(experiment(args.archive),indent=2))
