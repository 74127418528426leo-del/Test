"""Measure very optimistic per-block low-bit coding costs on all original tensors."""
from pathlib import Path
import argparse
import ctypes
import json
from tempfile import TemporaryDirectory
import subprocess
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
import weights
from reference import digest


def build(td):
    binary = td/'lowbits.so'
    subprocess.run(['g++','-std=c++17','-fopenmp','-O3','-march=native','-Wall','-Wextra',
                    '-fPIC','-shared',HERE/'lowbits.cpp','-o',binary],check=True)
    fn = ctypes.CDLL(str(binary)).evaluate_lowbits
    fn.argtypes = [ctypes.c_void_p,ctypes.c_int,ctypes.c_int,ctypes.c_void_p]
    fn.restype = ctypes.c_int
    return fn


def measure(fn, data):
    data = np.ascontiguousarray(data,dtype='<u2')
    if data.ndim==1:
        data = data[None,:]
    out = np.zeros(3,dtype='<u8')
    if fn(data.ctypes.data,*data.shape,out.ctypes.data):
        raise ValueError('unsupported matrix')
    return out


def experiment(src):
    if {name:digest(src/name) for name in weights.EXPECTED}!=weights.EXPECTED:
        raise ValueError('source identity')
    source_bytes = sum((src/name).stat().st_size for name in weights.EXPECTED)
    totals = np.zeros(3,dtype='<u8')
    words = 0
    by_family = {}
    with TemporaryDirectory() as name, (src/weights.WEIGHTS).open('rb') as f:
        fn = build(Path(name))
        head = f.read(8)
        head += f.read(int.from_bytes(head,'little'))
        tensors = weights.load_header(head)
        for key,meta in tensors.items():
            f.seek(len(head)+meta['data_offsets'][0])
            data = np.fromfile(f,'<u2',int(np.prod(meta['shape']))).reshape(meta['shape'])
            result = measure(fn,data)
            rec = by_family.setdefault(key.split('.')[-2],dict(words=0,units=[0,0,0]))
            rec['words'] += data.size
            rec['units'] = [a+b for a,b in zip(rec['units'],result.tolist())]
            totals += result
            words += data.size
    groups = words//16
    return dict(sha256=weights.EXPECTED,words=words,blocks=groups,
                predictor_choices_per_block=496,choices_evaluated=groups*496,
                source_bytes=source_bytes,target_bytes=source_bytes//10,
                units_per_bit=1024,models=['free histograms','left and above','either pair'],
                units=totals.tolist(),floor_bytes=[int(v)//8192 for v in totals],
                by_family=by_family,
                scope='Independent residual tables and additive ideal log loss, no general lower bound.')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path)
    args = parser.parse_args()
    print(json.dumps(experiment(args.source),indent=2))
