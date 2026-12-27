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
