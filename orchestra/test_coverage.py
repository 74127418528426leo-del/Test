"""Check the optimized scan against literal tuple enumeration."""
from collections import Counter,defaultdict
from pathlib import Path
import heapq
import json
import math
import shutil
import subprocess
from tempfile import TemporaryDirectory
import unittest
import numpy as np
from storage.measure import build


def oracle(blocks):
    windows=defaultdict(list)
    offset=0
    for data in blocks:
        place=np.arange(data.size).reshape(data.shape)+offset
        offset+=data.size
        for order in ['C','F'] if min(data.shape)>1 else ['C']:
            x=data.flatten(order).tolist()
            positions=place.flatten(order).tolist()
            for i in range(0,len(x)-3):
                a=tuple(x[i:i+4])
                b=tuple(v^0x8000 for v in a)
                windows[min(a,a[::-1],b,b[::-1])].append(positions[i:i+4])
    mask=np.zeros(offset,dtype='u1')
    for copies in windows.values():
        if len(copies)>1:
            for window in copies:mask[window]=1
    ctx=defaultdict(Counter)
    pos=0
    for i,arr in enumerate(blocks):
        for r,row in enumerate(arr):
            for c,value in enumerate(row):
                if not mask[pos]:
                    left=int(arr[r,c-1])%16 if c else 0
                    above=int(arr[r-1,c])%16 if r else 0
                    ctx[i%8,int(value)//16,left,above][int(value)%16]+=1
                pos+=1
    b=h=0
    entropy=0.
    for counts in ctx.values():
        n=sum(counts.values())
        heap=list(counts.values())
        b+=sum(v*((n//v).bit_length()-1) for v in heap)
        entropy+=sum(v*math.log2(n/v) for v in heap)
        heapq.heapify(heap)
        while len(heap)>1:
            cost=heapq.heappop(heap)+heapq.heappop(heap)
            h+=cost
            heapq.heappush(heap,cost)
    return mask.tobytes(),b,h,entropy


@unittest.skipUnless(shutil.which("g++"),"requires g++")
class Coverage(unittest.TestCase):
    def test_brute_force_and_bucket_invariance(self):
        rng=np.random.default_rng(7189)
        a=rng.integers(0,65536,(12,13),dtype='<u2')
        b=rng.integers(0,65536,(13,12),dtype='<u2')
        # Distinct regions exercise reversal, sign flipping and transposition.
        b[5:11,6]=a[3,2:8][::-1]^0x8000
        b[1,1:8]=a[0:7,7]
        b[6,0:4]=a[4,5:9]^0x8000
        c=rng.integers(0x3800,0x3810,(71,54),dtype='<u2')
        blocks=[a,b,c,np.ones((1,7),dtype='<u2')]
        expected,integer,prefix,entropy=oracle(blocks)
        with TemporaryDirectory() as td:
            p=Path(td)
            build(p/'scan')
            start=0
            with (p/'layout').open('w') as idx,(p/'w').open('wb') as out:
                print(0,file=idx)
                for i,block in enumerate(blocks):
                    print(start,*block.shape,i,file=idx)
                    block.tofile(out)
                    start+=block.size
            for parts in (1,5):
                v=json.loads(subprocess.check_output([p/'scan',p/'w',p/'layout',str(parts),p/'mask']))
                self.assertEqual((p/'mask').read_bytes(),expected)
                self.assertEqual(v['total']['integer_bits'],integer)
                self.assertEqual(v['total']['prefix_bits'],prefix)
                self.assertAlmostEqual(v['total']['entropy_bits'],entropy)
                self.assertGreater(integer,0)
                self.assertGreater(v['free_words'],20)
