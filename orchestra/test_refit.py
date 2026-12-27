import ctypes
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest

import numpy as np
from strict.bench import arguments
from storage.refit import build
import weights


class Refit(unittest.TestCase):
    def test_cli(self):
        parsed=arguments(['--fusion','--bpe','--prefix'])
        self.assertTrue(parsed.prefix)
        self.assertIsNone(parsed.original)
        self.assertEqual(arguments(['--original','source','work','4']).original,['source','work','4'])
        self.assertTrue(arguments(['--prefix']).fusion)

    @unittest.skipUnless(shutil.which('g++') and (weights.HOME/'native/codec.so').exists(),'compile CPU codec')
    def test_reuses_old_decoder(self):
        rng=np.random.default_rng(795)
        lib=weights.codec()
        with TemporaryDirectory() as td:
            fn=build(Path(td))
            for cols in [576,1536]:
                x=rng.normal(size=(192,cols))*np.geomspace(.03,.08,192)[:,None]
                x+=np.linspace(-.01,.05,cols)
                words=(x.astype('<f4').view('<u4')>>16).astype('<u2')
                words[0,:5]=[0,1,0x8000,0x8001,0xc000]
                src=words.tobytes()
                cap=2*words.size+1
                packet=ctypes.create_string_buffer(cap)
                out=ctypes.create_string_buffer(cap)
                size=fn(src,words.size,cols,packet,cap)
                self.assertTrue(0<size<cap)
                self.assertEqual(lib.expand_tile(packet,size,out,words.size),0)
                self.assertEqual(out.raw[:-1],src)
                # Equal-size or larger proposals should retain the prior packet.
                self.assertEqual(fn(src,words.size,cols,packet,size),0)
                self.assertEqual(fn(src,words.size,cols,packet,1),0)
                words[0,0]=0x7fc1
                self.assertEqual(fn(words.tobytes(),words.size,cols,packet,cap),0)
