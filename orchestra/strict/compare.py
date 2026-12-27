"""Rebuild from the pinned reference, then time ordinary greedy generation.
Every candidate gets its own file identity, reference checks and memory charge.
"""
from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib
import json
import os
import statistics
import subprocess
import sys
import time
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT))
from generate import reference_run, PROMPTS, NEW, OUT
from direct_bench import page_bytes
from run import verify_file
from storage import conditional, refit
import weights
import reference

EXTRA=[
    'Spring water flows from the mountain into the lake. At night,',
    'En la escuela había 37 sillas. Trajeron otras ocho y se rompieron dos. Quedaron',
    'Complete this shell command to print the current directory.\n$ ',
    'Two runners each cover the same five miles. One takes forty minutes and the other takes fifty minutes. The faster runner is'
]
REPS=2

def files(src,tmp,n):
    bpe=tmp/'bpe.orc'
    parent=tmp/'refit.orc'
    small=tmp/'conditional.orc'
    fast=tmp/'fast.orc'
    weights.pack(src,bpe,'bpe')
    refit.optimize(bpe,parent)
    bpe.unlink()
    print('Rebuilding conditional packets with the selected priors',flush=True)
    conditional.optimize(parent,small,jobs=n,replay=True)
    verify_file(small,n)
    weights.pack(src,fast,'fast')
    verify_file(fast)
    return dict(conditional=small,fast=fast,refit=parent)

def elapsed(rows):
    return sum(statistics.median(r['seconds']) for r in rows)

def run(tmp):
    OUT.mkdir(exist_ok=True)
    threads=min(4,len(os.sched_getaffinity(0)))
    env=dict(os.environ,OMP_NUM_THREADS=str(threads),MKL_NUM_THREADS=str(threads))
    src=reference.download(ROOT/'.cache/smol')
    paths=files(src,tmp,threads)
    plan=json.loads((OUT/'probe.json').read_text())
    doc=dict(cpu=plan['cpu'],run=os.getenv('GITHUB_RUN_ID'),commit=os.getenv('GITHUB_SHA'),
             files={k:dict(sha256=reference.digest(p),bytes=p.stat().st_size)
                    for k,p in paths.items()},source=weights.EXPECTED,
             source_bytes=sum((src/f).stat().st_size for f in weights.EXPECTED),
             maximum=NEW,extra=EXTRA,repeats=REPS,readers={})
    print(doc,flush=True)
    subprocess.run([sys.executable,__file__,'--reference',src,tmp,str(threads)],env=env,check=True)
    ref=doc['reference']=json.loads((tmp/'baseline.json').read_text())
    items=ref['samples']
    truth=np.memmap(tmp/'truth.bin',mode='r',dtype='<u4').reshape(-1,49152)
    assert len(truth)==sum(len(i['ids']) for i in items)
    args=tmp/'input.txt'
    args.write_text(''.join(' '.join(map(str,r['input']))+'\n' for r in items))
    base=elapsed(items)
    print('Original',len(truth),len(truth)/base,ref['peak_kib'],flush=True)
    flags=Path('/proc/cpuinfo').read_text().split('flags',1)[-1].splitlines()[0].split()
    modes=[('whole','conditional')]
    if {'avx512bw','avx512dq'}<=set(flags):
        modes.append(('stripe','conditional'))
    modes.append(('paged','fast'))
    if {'avx512bw','avx512dq'}<=set(flags):
        modes.extend([('parallel','conditional'),('parallel','refit')])
    for mode,name in modes:
        raw=tmp/'scores.bin'
        arc=paths[name]
        row=json.loads(subprocess.check_output([HERE/'engine',mode,arc,args,str(NEW),str(REPS),
                                               raw,str(threads)],text=True,env=env))
        assert row['threads']==threads and len(row['samples'])==len(items)
        row['file']=name
        row['cache_bytes']=page_bytes(arc)
        tested=np.memmap(raw,mode='r',dtype='<u4').reshape(len(items),NEW,49152)
        if not np.isfinite(tested.view('<f4')).all(): raise ValueError('nonfinite candidate')
        start=0
        h=hashlib.sha256()
        for i,(a,r) in enumerate(zip(items,row['samples'],strict=True)):
            length=len(a['ids'])
            v=tested[i,:length]
            original=truth[start:start+length]
            assert v.view('<f4').argmax(1).tolist()==r['ids'][:length]
            h.update(v)
            r['positions']=length
            r['same_ids']=sum(x==y for x,y in zip(a['ids'],r['ids'][:length],strict=True))
            eq=original==v
            r['same_scores']=int(eq.sum())
            r['equal_rows']=int(eq.all(1).sum())
            r['max_delta']=float(abs(original.view('<f4')-v.view('<f4')).max())
            start+=length
        del v,tested
        row['raw_sha256']=h.hexdigest()
        row['effective_speedup']=base/elapsed(row['samples'])
        row['effective_tokens_s']=len(truth)/elapsed(row['samples'])
        doc['readers']['refit' if name=='refit' else mode]=row
        payload=json.dumps(doc,separators=(',',':'),allow_nan=False)
        (OUT/'parallel.json').write_text(payload+'\n')
        print(plan['cpu'],mode,sum(s['same_ids'] for s in row['samples']),len(truth),
              sum(s['same_scores'] for s in row['samples']),truth.size,row['effective_speedup'],
              row['peak_kib'],flush=True)
    # Make the complete measurement reproducible from either the artifact or job log.
    for i in range(0,len(payload),2400):
        print('ORCHESTRA_RECORD',i,payload[i:i+2400])
    for name,row in doc['readers'].items():
        if row['raw_sha256']!=ref['raw_sha256']:
            raise ValueError(f'{name} disagrees with the reference')
    reader='parallel' if 'parallel' in doc['readers'] else 'whole'
    subprocess.run([sys.executable,HERE/'boundaries.py',src,paths['conditional'],
                    paths['refit'],tmp,reader,str(threads)],env=env,check=True)

def main():
    if len(sys.argv)>1 and sys.argv[1]=='--reference':
        PROMPTS.extend(EXTRA)
        reference_run(Path(sys.argv[2]),Path(sys.argv[3]),int(sys.argv[4]),REPS)
    else:
        with TemporaryDirectory() as td:run(Path(td))

if __name__=='__main__':
    main()
