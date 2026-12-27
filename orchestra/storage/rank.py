"""Measure exact matrix ranks without a floating-point singular-value tolerance."""
import argparse
import ctypes
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import math
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
import weights
from reference import digest

P=65521

def build(directory):
    assert all(P%k for k in range(2,math.isqrt(P)+1))
    lib=directory/'minor.so'
    subprocess.run(['g++','-O3','-march=native','-std=c++17','-fPIC','-shared',
                    HERE/'minor.cpp','-o',lib],check=True)
    f=ctypes.CDLL(str(lib)).minor_det
    f.argtypes=[np.ctypeslib.ndpointer(dtype='<u2',flags='C_CONTIGUOUS'),ctypes.c_int]
    f.restype=ctypes.c_int
    return f


def measure(folder):
    model=folder/weights.WEIGHTS
    if digest(model)!=weights.EXPECTED[weights.WEIGHTS]:
        raise ValueError('wrong checkpoint')
    with model.open('rb') as f:
        head=f.read(8)
        head+=f.read(int.from_bytes(head,'little'))
    fields=weights.load_header(head)
    results={}
    with TemporaryDirectory() as td:
        det=build(Path(td))
        for k,v in fields.items():
            if len(v['shape'])!=2:continue
            h,w=v['shape']
            mat=np.memmap(model,'<u2','r',offset=len(head)+v['data_offsets'][0],shape=(h,w))
            n=min(h,w)
            # First square, then last square for rectangular matrices if needed.
            for r,c in [(0,0),(h-n,w-n)]:
                val=det(np.ascontiguousarray(mat[r:r+n,c:c+n]),n)
                if val<0:raise ValueError('non-finite weights')
                if val:break
            results[k]=dict(shape=[h,w],start=[r,c],order=n,determinant_mod=val)
    cert=[x for x in results.values() if x['determinant_mod']]
    return dict(source=weights.EXPECTED[weights.WEIGHTS],modulus=P,scale_power=133,
        total=len(results),certified=len(cert),parameters=sum(math.prod(x['shape']) for x in cert),
        dense_factor_entries=sum(x['order']*sum(x['shape']) for x in cert),minors=results)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('model',type=Path)
    print(json.dumps(measure(p.parse_args().model),indent=2))
