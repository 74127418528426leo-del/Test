"""Check the full search on tiny blocks with independent integer arithmetic."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import numpy as np

from storage.lowbits import build, measure


def python_bound(x):
    # Floor 1024 * f * log2(16/f) exactly, without floating point.
    price=[0]+[4096*f - (pow(f,1024*f)-1).bit_length() for f in range(1,17)]
    h,w=x.shape
    bh=1 if h==1 else 4
    bw=16//bh
    total=np.zeros(3,'<u8')
    for y in range(0,h,bh):
        for z in range(0,w,bw):
            cells=[(r,c) for r in range(y,y+bh) for c in range(z,z+bw)]
            best=[]
            for mode in (0,1):
                costs=[]
                for a in range(16):
                    for b in range(16):
                        counts=[0]*16
                        for i,j in cells:
                            p=int(x[i,j-1]) if j else 0
                            q=(int(x[i-1,j]) if i else 0) if mode==0 else int(x[i,j])//16
                            counts[(int(x[i,j])-a*p-b*q)%16]+=1
                        costs.append(sum(price[n] for n in counts))
                best.append(min(costs))
            total+=np.array([costs[0],best[0],min(best)],dtype='<u8')
    return total


class LowBitTest(unittest.TestCase):
    def test_exhaustive_reference(self):
        rng=np.random.default_rng(3227)
        with TemporaryDirectory() as td:
            fn=build(Path(td))
            for h in [1,4,8]:
                x=rng.integers(0,65536,size=(h,32),dtype=np.uint16)
                np.testing.assert_array_equal(measure(fn,x),python_bound(x))
                np.testing.assert_array_equal(measure(fn,x&0xfff0),np.zeros(3))
                with self.assertRaises(ValueError):
                    measure(fn,x[:,:9])
