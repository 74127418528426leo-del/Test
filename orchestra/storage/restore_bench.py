"""Three timed restores per thread count. Use a new directory for every trial."""
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse
import json
import subprocess
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from reference import digest


def benchmark(archive):
    cpu=next(s.split(':',1)[1].strip() for s in Path('/proc/cpuinfo').read_text().splitlines()
             if s.startswith('model name'))
    results=[]
    for jobs in (1,4,8,4,8,1,8,1,4):
        with TemporaryDirectory() as td:
            folder=Path(td)/'new'
            rec=json.loads(subprocess.check_output(
                [sys.executable,HERE/'restore_parallel.py',archive,folder,'--jobs',str(jobs)]))
            results.append(rec)
            print(jobs,rec['seconds'],rec['peak_kib'],file=sys.stderr,flush=True)
    return dict(cpu=cpu,archive=digest(archive),trials=results)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive',type=Path)
    args=parser.parse_args()
    print(json.dumps(benchmark(args.archive),indent=2))
