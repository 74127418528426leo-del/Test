import platform
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


class DirectArithmetic(unittest.TestCase):
    @unittest.skipUnless(platform.machine()=="x86_64" and shutil.which("g++") and
                         Path("/proc/cpuinfo").is_file(),"Linux x86-64 C++ compiler")
    def test_exceptions_and_signs(self):
        flags=Path("/proc/cpuinfo").read_text().split("flags",1)[-1].splitlines()[0].split()
        if not {"avx2","fma"}<=set(flags):
            self.skipTest("requires AVX2 and FMA")
        with tempfile.TemporaryDirectory() as tmp:
            app=Path(tmp)/"check"
            subprocess.run(["g++","-O3","-std=c++17","-mavx2","-mfma","-ffp-contract=off",
                            str(Path(__file__).with_name("test_dot.cpp")),"-o",app],check=True)
            subprocess.run([app],check=True)
