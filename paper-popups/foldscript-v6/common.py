"""Shared numerical contract. Only data files come from the caller."""
from pathlib import Path
import hashlib, os, sys, json, math
os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['OMP_NUM_THREADS']='1'
HERE=Path(__file__).resolve().parent
VAULT=HERE.parent/'foldscript-vault'
sys.path.insert(0,str(VAULT))
import run as vault
import studies as st
from studies import require, number, exact, sha
def canonical(a):
    return (json.dumps(a,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()
def read(p,limit=32_000_000):
    return st.read(Path(p),limit)[0]
def save(p,a):
    Path(p).write_bytes(canonical(a))
def fingerprint(a):
    return sha(canonical(a))
def digest(f):
    return sha(Path(f).read_bytes())
def versions():
    return {str(p.relative_to(HERE.parent)):digest(p) for base in (HERE,VAULT)
            for p in sorted(base.iterdir()) if p.suffix in {'.cpp','.py','.hpp','.json'} and p.is_file()
            and (base==VAULT or p.name in ('common.py','experiment.py','follow.cpp','graph.py',
            'loads6.py','shoe.json','shoe.py','study.py','sweep.py'))}
def scope():
    return dict(status='experimental',certified=False,physicalBuilds=0,verifiedInventions=0,
                measuredMaterial=False,continuousCardClearance=False,release=False)
