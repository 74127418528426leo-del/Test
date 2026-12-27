"""Accelerate archive restoration without changing the model execution path.

Use independent worker buffers. Each decoded packet is written directly to its
final offset in a private temporary checkpoint. Bound outstanding tasks and
never retain an entire copy of the weights on the Python heap.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import ctypes
import json
import os
from pathlib import Path
import resource
import sys
from tempfile import TemporaryDirectory
import time
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
import weights
from reference import digest


def restore(source, destination, jobs):
    if not 1<=jobs<=16:
        raise ValueError('select 1 to 16 worker threads')
    if destination.exists():
        raise FileExistsError(destination)
    destination.parent.mkdir(exist_ok=True,parents=True)
    lib=weights.codec()
    start=time.perf_counter()
    with source.open('rb') as src,TemporaryDirectory(dir=destination.parent) as td:
        entries,meta=weights.directory(src)
        head=meta.pop('header')
        tensors=weights.load_header(head)
        root=Path(td)/'restored'
        root.mkdir()
        for key,data in meta.items():
            (root/key).write_bytes(data)
        with (root/weights.WEIGHTS).open('xb',buffering=0) as target:
            if target.write(head)!=len(head):
                raise OSError('incomplete header')
            def unpack(entry):
                key,j,n,size,pos=entry
                data=os.pread(src.fileno(),size,pos)
                out=ctypes.create_string_buffer(n*2)
                if len(data)!=size or lib.expand_tile(data,size,out,n)!=0:
                    raise ValueError('packet verification failed')
                offset=len(head)+tensors[key]['data_offsets'][0]+2*j
                if os.pwrite(target.fileno(),out,offset)!=2*n:
                    raise OSError('incomplete checkpoint write')
                return n
            with ThreadPoolExecutor(jobs) as pool:
                count=sum(pool.map(unpack,entries))
        original={name:digest(root/name) for name in weights.EXPECTED}
        if original!=weights.EXPECTED:
            raise ValueError('restored source digest mismatch')
        if destination.exists():
            raise FileExistsError(destination)
        root.rename(destination)
    return dict(jobs=jobs,parameters=count,seconds=time.perf_counter()-start,restored=original,
                peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path)
    p.add_argument('destination',type=Path)
    p.add_argument('--jobs',type=int,default=4)
    args=p.parse_args()
    print(json.dumps(restore(args.source,args.destination,args.jobs)))
