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

    def test_context_scales_and_exceptions(self):
        import weights
        dll=weights.codec()
        rng=np.random.default_rng(1551)
        for width,codec in ((576,3),(1536,4)):
            # A matrix with varying row magnitudes and column offsets. Keep
            # subnormal values and both signs of zero exactly as stored.
            x=rng.normal(size=(576,width))*np.geomspace(.005,.1,576)[:,None]
            x+=np.linspace(-.012,.012,width)
            w=(x.astype('<f4').view('<u4')>>16).astype('<u2').ravel()
            w[:10]=[0,0x8000,1,0x8001,8,0x8008,0x200,0x8201,0x4040,0xc040]
            data=ctypes.create_string_buffer(w.nbytes+1)
            dest=ctypes.create_string_buffer(w.nbytes)
            n=dll.compress_tile(w.tobytes(),w.size,data,codec)
            self.assertTrue(0<n<=len(data))
            self.assertEqual(data[n-1],b'\x03')
            self.assertEqual(dll.expand_tile(data,n,dest,w.size),0)
            self.assertEqual(dest.raw,w.tobytes())
            for prefix in (0,1,2,12,42,n//2,n-2):
                broken=data.raw[:prefix]+b'\x03'
                self.assertEqual(dll.expand_tile(broken,len(broken),dest,w.size),-1)
            broken=b'\x00\x00'+data.raw[2:n]
            self.assertEqual(dll.expand_tile(broken,n,dest,w.size),-1)

    def test_unusual_words_fall_back(self):
        import weights
        dll=weights.codec()
        w=np.resize(np.arange(65536,dtype='<u2'),576*192)
        data=ctypes.create_string_buffer(w.nbytes+1)
        restored=ctypes.create_string_buffer(w.nbytes)
        n=dll.compress_tile(w.tobytes(),w.size,data,3)
        self.assertTrue(0<n<=len(data))
        self.assertNotEqual(data[n-1],b'\x03')
        self.assertEqual(dll.expand_tile(data,n,restored,w.size),0)
        self.assertEqual(restored.raw,w.tobytes())
