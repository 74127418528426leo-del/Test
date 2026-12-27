"""Use the CPU PyTorch installation's own headers and shared libraries."""
import subprocess
from pathlib import Path
import torch

here=Path(__file__).resolve().parent
if torch.__version__!='2.9.1+cpu':
    raise RuntimeError('Requires pinned torch==2.9.1+cpu')
lib=Path(torch.__file__).resolve().parent
abi=int(torch._C._GLIBCXX_USE_CXX11_ABI)
opts=['g++','-std=c++17','-O3','-fopenmp','-march=native','-ffp-contract=off',
      '-fno-fast-math','-Wall','-Wno-maybe-uninitialized','-Wno-uninitialized']
subprocess.run([*opts,'check.cpp','-o','check'],cwd=here,check=True)
subprocess.run([here/'check'],check=True)
subprocess.run([*opts,f'-D_GLIBCXX_USE_CXX11_ABI={abi}',f'-I{lib}/include',
                'engine.cpp',f'-L{lib}/lib',f'-Wl,-rpath,{lib}/lib','-ltorch_cpu','-lc10','-lcrypto',
                '-o','engine'],cwd=here,check=True)
