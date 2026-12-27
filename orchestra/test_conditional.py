"""Check lossless probability coding, including cold starts and malformed packets."""
import ctypes
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import numpy as np
from storage.conditional import build
import weights


@unittest.skipUnless((Path(__file__).parent/'native/codec.so').exists(), 'compile native/codec.so')
class ConditionalTest(unittest.TestCase):
    def test_matrix_and_corruption(self):
        with TemporaryDirectory() as td:
            improve = build(Path(td))
            codec = weights.codec()
            rng = np.random.default_rng(44)
            for rows, cols in [(192,576),(576,576),(1024,576),(576,1536)]:
                # Correlated, but distinct rows with signed zeros and exceptions.
                x = rng.normal(size=(rows,6)) @ rng.normal(size=(6,cols))
                x += .25*rng.normal(size=x.shape)
                data = ((x*.009).astype('<f4').view('<u4') >> 16).astype('<u2').ravel()
                data[:8] = [0,32768,1,32769,2,32770,0x4000,0xc000]
                old = ctypes.create_string_buffer(data.nbytes+1)
                n = codec.compress_tile(data.tobytes(), data.size, old, 4 if cols==1536 else 3)
                self.assertGreater(n,0)
                dst = ctypes.create_string_buffer(n)
                size = improve(old,n,data.size,32,dst)
                self.assertTrue(0 < size < n)
                packet = dst.raw[:size]
                self.assertEqual(packet[-1],4)
                restored = ctypes.create_string_buffer(data.nbytes)
                def decode(p):
                    return codec.expand_tile(p,len(p),restored,data.size)
                self.assertEqual(decode(packet),0)
                self.assertEqual(restored.raw,data.tobytes())
                for broken in [b'\x04', packet[:2]+b'\0\0'+packet[4:],
                               packet[:12]+b'\x04',packet[:-2]+b'\x04',packet[:-1]+b'\0\x04']:
                    self.assertEqual(decode(broken),-1)
