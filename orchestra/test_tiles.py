from pathlib import Path
import unittest
import ctypes
import numpy as np


@unittest.skipUnless((Path(__file__).parent/"native/codec.so").exists(),"compile the tile codec")
class LosslessTests(unittest.TestCase):
    def test_patterns_and_truncation(self):
        dll=ctypes.CDLL(str(Path(__file__).resolve().parent/"native/codec.so"))
        rng=np.random.default_rng(86)
        for w in (np.arange(65536,dtype="<u2"),np.ones(256,dtype="<u2"),
                  rng.integers(0x3900,0x3f00,size=1048576,dtype="<u2"), np.zeros(1048576,dtype="<u2")):
            for mode in [1,2]:
                buf=ctypes.create_string_buffer(w.nbytes+1)
                out=ctypes.create_string_buffer(w.nbytes)
                n=dll.compress_tile(w.tobytes(),w.size,buf,mode)
                self.assertGreater(n,0)
                self.assertLessEqual(n,len(buf))
                self.assertEqual(dll.expand_tile(buf,n,out,w.size),0)
                self.assertEqual(out.raw,w.tobytes())
                self.assertEqual(dll.expand_tile(buf,0,out,w.size),-1)
                buf[n-1]=b'\xff'
                self.assertEqual(dll.expand_tile(buf,n,out,w.size),-1)
