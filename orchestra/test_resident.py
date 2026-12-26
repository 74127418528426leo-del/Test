from pathlib import Path
import unittest
import numpy as np
import resident


@unittest.skipUnless(Path(__file__).with_name("unpack.so").exists(),"compile unpack.cpp first")
class Unpack(unittest.TestCase):
    def test_every_word(self):
        fn=resident.kernel()
        rng=np.random.default_rng(65)
        for raw in [rng.permutation(np.arange(65536,dtype=np.uint16)), np.zeros(128,np.uint16),
                    rng.integers(0x3c00,0x4270,64*100,dtype=np.uint16)]:
            w=raw.reshape(-1,64)
            c=resident.Matrix(w,fn)
            np.testing.assert_array_equal(c.float32().view(np.uint32),w.astype(np.uint32)<<16)
