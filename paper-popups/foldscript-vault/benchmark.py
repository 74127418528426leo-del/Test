"""Repeated complete processes, checked against submitted reference evidence."""
import argparse
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile
import time

import run
from studies import require, sha


def bench(source, threads, rounds):
    src=run.Inputs(source)
    design=src.load('design.json')
    ref=src.load('evidence/tolerance.json')
    require(len(ref['rows'])==2460, 'Need the full reference study')
    receipts=[]
    with tempfile.TemporaryDirectory() as temp:
        env={**os.environ,'HOME':temp,'OPENBLAS_NUM_THREADS':'1'}
        def one(workers):
            command=[sys.executable,str(run.ROOT/'run.py'),str(source),
                     '--suite','replay','--out',temp,'--threads',str(workers),'--brief']
            begin=time.perf_counter()
            data=subprocess.check_output(command,env=env)
            elapsed=time.perf_counter()-begin
            summary=json.loads(data)
            base=Path(summary['directory'])
            with (base/'replay.json').open() as f:
                rows=json.load(f)
            manifest=json.loads((base/'manifest.json').read_bytes())
            require(manifest['inputs']['design.json']==src.hashes['design.json'],'Input changed')
            check=run.match_reference(rows,ref)
            receipts.append(dict(workers=workers,seconds=elapsed,compiled=manifest['compiled'],
                                 output=manifest['outputs']['replay.json'],**check))
            return elapsed
        cold=one(1)
        single,multi=[],[]
        for i in range(rounds):
            for workers in ([threads,1] if i%2 else [1,threads]):
                (single if workers==1 else multi).append(one(workers))
    require(len({r['output'] for r in receipts})==1,'Unstable worker result')
    return dict(**run.STATUS,inputs=src.hashes,design=design['id'],workers=threads,
                coldSecondsIncludingBuild=cold,singleMedianSeconds=statistics.median(single),
                parallelMedianSeconds=statistics.median(multi),runs=receipts,
                scopeDetail='Same 2460 trials. Includes process start, input, fresh solves and JSON output. '
                            'Reference comparisons run outside the timer. No output reuse. '
                            'Single and parallel medians reuse only the compiled executable.')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source')
    p.add_argument('--threads',type=int,choices=range(2,33),default=8)
    p.add_argument('--rounds',type=int,choices=range(1,21),default=3)
    a=p.parse_args()
    print(json.dumps(bench(a.source,a.threads,a.rounds),indent=2))
