"""Try a smaller representation of every matrix in a BPE archive. Keep the existing decoder."""
import argparse
import ctypes
import json
import struct
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
import weights
from run import verify_file
from reference import digest

def build(td):
    path=td/'refit.so'
    subprocess.run(['g++','-std=c++17','-O3','-Wall','-Wextra','-shared','-fPIC',
                    HERE/'refit.cpp','-o',path],check=True)
    f=ctypes.CDLL(str(path)).refit
    f.argtypes=[ctypes.c_void_p,ctypes.c_uint,ctypes.c_int,ctypes.c_void_p,ctypes.c_uint]
    f.restype=ctypes.c_int
    return f

def optimize(source,destination):
    verify_file(source)
    lib=weights.codec()
    sizes=[]
    with TemporaryDirectory() as name,source.open('rb') as f:
        refit=build(Path(name))
        entries,_=weights.directory(f)
        tail=entries[-1][4]+entries[-1][3]
        with destination.open('xb') as out:
            out.write(weights.MAGIC+struct.pack('<I',len(entries)))
            out.write(bytes(len(entries)*weights.ENTRY.size))
            index=[]
            for i,(key,_,count,size,offset) in enumerate(entries):
                f.seek(offset)
                packet=f.read(size)
                width=1536 if key.endswith('down_proj.weight') else 576
                raw=ctypes.create_string_buffer(count*2)
                if lib.expand_tile(packet,size,raw,count):raise ValueError('decode')
                dst=ctypes.create_string_buffer(size)
                new_size=refit(raw,count,width,dst,size)
                if new_size<0 or new_size>=size:raise ValueError('rate optimizer')
                if new_size:packet=dst.raw[:new_size]
                sizes.append([size,len(packet)])
                index.append(weights.ENTRY.pack(count,len(packet),out.tell()))
                out.write(packet)
                if i%50==0:print(i,sum(a-b for a,b in sizes),file=sys.stderr,flush=True)
            f.seek(tail)
            out.write(f.read())
            out.seek(12)
            out.write(b''.join(index))
    verify_file(destination)
    return dict(parent=digest(source),archive=digest(destination),sizes=sizes,
                parent_bytes=source.stat().st_size,archive_bytes=destination.stat().st_size,
                smaller=sum(a>b for a,b in sizes),removed=sum(a-b for a,b in sizes))

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path)
    parser.add_argument('destination',type=Path)
    args=parser.parse_args()
    print(json.dumps(optimize(args.source,args.destination),separators=(',',':')))
