import ctypes
import hashlib
import numpy as np
from strict.probe import examples
import contextlib
import io
from pathlib import Path
import platform
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import run


class StrictReader(unittest.TestCase):
    def test_reference_is_authoritative(self):
        for draft in ([4,5,0,1],[4,9,0,1],[4,5,6,7],RuntimeError("unsupported CPU")):
            with patch.object(run,"aligned_tokens") as fast, patch.object(
                    run,"reference_tokens",return_value=[4,5,0]) as original:
                if isinstance(draft,Exception):
                    fast.side_effect=draft
                else:
                    fast.return_value=draft
                with contextlib.redirect_stderr(io.StringIO()):
                    self.assertEqual(run.checked_tokens("file",[2],4),[4,5])
                original.assert_called_once()

    def test_no_output_if_reference_fails(self):
        with patch.object(run,"aligned_tokens",return_value=[1,2]), patch.object(
                run,"reference_tokens",side_effect=ValueError("bad source")):
            with self.assertRaises(ValueError):
                run.checked_tokens("file",[1],2)

    @unittest.skipUnless(shutil.which("g++") and platform.machine()=="x86_64" and
                         Path("/proc/cpuinfo").is_file(),"Linux x86-64 compiler")
    def test_panel(self):
        flags=Path("/proc/cpuinfo").read_text().split("flags",1)[-1].splitlines()[0].split()
        if not {"avx2","fma"}<=set(flags):
            self.skipTest("requires AVX2 and FMA")
        with tempfile.TemporaryDirectory() as td:
            src=Path(__file__).resolve().parent/"strict"/"check.cpp"
            app=Path(td)/"check"
            subprocess.run(["g++","-std=c++17","-O3","-ffp-contract=off","-mavx2","-mfma",
                            str(src),"-o",app],check=True)
            subprocess.run([app],check=True)
            # The archived fingerprints come from unmodified PyTorch FP32
            # projections on independent synthetic BF16 weights. See EXACT.md.
            lib=Path(td)/"projection.so"
            subprocess.run(["g++","-std=c++17","-O3","-ffp-contract=off","-mavx2","-mfma",
                            "-fPIC","-shared",str(src.parents[1]/"test_projection.cpp"),"-o",lib],check=True)
            fn=ctypes.CDLL(str(lib)).sample
            fn.argtypes=[ctypes.c_void_p]*3+[ctypes.c_int]*2
            fn.restype=ctypes.c_int
            expected={
                (576,0):"4fcd872aea9c60fa6413f058ccf6823aabb5ee8334c7610d3f7ce82f6b7f6e51",
                (1536,0):"3c68f793b737176599231a4beecdd83508064a2dc7781d478606681abfb002c4",
                (576,1):"6c9d66373bf218fa9ea4f52bb319b53171ab1d87c62c7cfad2d389b240522c49",
                (1536,1):"fde24b2d561f151094a417e6a9d982e751ea0d2b6016b7215a466490a2a52e5f",
            }
            for (cols,fused),sha in expected.items():
                x,w=examples(cols)
                packed=(w.view('<u4')>>16).astype('<u2')
                out=np.empty(192,'<f4')
                self.assertEqual(fn(packed.ctypes.data,x.ctypes.data,out.ctypes.data,cols,fused),0)
                self.assertEqual(hashlib.sha256(out.tobytes()).hexdigest(),sha)
