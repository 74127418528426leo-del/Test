"""Benchmark exact incremental decoding. Run this file with the pinned CPU environment."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import os
import resource
import statistics
import subprocess
import sys
import time
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT))
import direct_bench as earlier
import reference
import weights
from run import verify_file

OUT=ROOT/'strict-out'
LENGTH=64
GEN=16
REPS=3
SAMPLES=earlier.SAMPLES+[
    'La mamá de Ana le pidió que organizara las notas por fecha y lugar. She found a note that said: ',
    'Imagine a book with 1,189 chapters. Explain the difference between the number of chapters and the number of pages. ',
    'The following table shows four nearly identical measurements. Which value is largest? 2.004, 2.040, 2.400, 2.044. ',
    'function merge(left, right) {\n  let result = [];\n  while (left.length && right.length) {\n    if (left[0] <= right[0]) '
]
def save(path,x):
    path.write_text(json.dumps(x,indent=2,allow_nan=False)+'\n')

def original(src,work,threads):
    import torch
    import transformers
    torch.set_num_threads(threads)
    torch.set_num_interop_threads(1)
    start=time.perf_counter()
    net,tok=reference.load(src)
    result=dict(mode='torch',threads=threads,load_s=time.perf_counter()-start,
                torch=torch.__version__,transformers=transformers.__version__,
                samples=[],greedy=[],inputs=[])
    with torch.inference_mode(), (work/'reference.raw').open('wb') as out, (work/'generation.raw').open('wb') as cont:
        for i,prompt in enumerate(SAMPLES):
            ids=tok.encode(prompt*4,add_special_tokens=False).ids[:LENGTH]
            assert len(ids)==LENGTH
            result['inputs'].append(ids)
            x=torch.tensor([ids])
            def forward(capture):
                cache=None
                rows=[]
                for j in range(LENGTH):
                    pred=net(x[:,j:j+1],past_key_values=cache,use_cache=True)
                    cache=pred.past_key_values
                    if capture:rows.append(pred.logits[0,-1])
                if capture:return torch.stack(rows).numpy()
            gold=forward(True)
            assert np.isfinite(gold).all()
            gold.tofile(out)
            times=[]
            for r in range(REPS):
                start=time.perf_counter()
                forward(False)
                times.append(time.perf_counter()-start)
            result['samples'].append(dict(ids=gold.argmax(1).tolist(),seconds=times))
            # New continuation from a short prompt. Every input, including
            # prefill, follows the same one-token numerical path in both engines.
            cache=None
            more=[]
            y=x[:,:1]
            for j in range(8+GEN-1):
                if j<8:y=x[:,j:j+1]
                pred=net(y,past_key_values=cache,use_cache=True)
                cache=pred.past_key_values
                if j>=7:
                    pred.logits[0,-1].numpy().tofile(cont)
                    y=pred.logits[:,-1,:].argmax(-1,keepdim=True)
                    more.append(int(y.item()))
            result['greedy'].extend(more)
    result['peak_kib']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    save(work/'original.json',result)

def timing(entry):
    return LENGTH/statistics.median(t for s in entry['samples'] for t in s['seconds'])

def compare(base,trial):
    a=np.memmap(base,mode='r',dtype='<u4').reshape(-1,49152)
    b=np.memmap(trial,mode='r',dtype='<u4').reshape(-1,49152)
    if a.shape!=b.shape or not np.isfinite(b.view('<f4')).all():
        raise ValueError('invalid candidate scores')
    inds=np.flatnonzero((a!=b).any(axis=1))
    return dict(scores=a.size,identical=int(np.count_nonzero(a==b)),
                different_positions=int(inds.size),first=int(inds[0]) if len(inds) else None,
                max_delta=float(np.max(np.abs(a.view('<f4')-b.view('<f4')))),
                sha256=reference.digest(trial))

def execute(mode,archive,work,threads,gen):
    dest=work/'native.raw'
    args=[HERE/'engine',mode,archive,work/('short.ids' if gen else 'full.ids'),
          str(gen),'0' if gen else str(REPS),dest,str(threads)]
    return json.loads(subprocess.check_output(args,text=True))

def bench(src,work):
    doc=dict(run=os.getenv('GITHUB_RUN_ID'),commit=os.getenv('GITHUB_SHA'),length=LENGTH,
             repeats=REPS,generated=GEN,samples=len(SAMPLES),
             cpu=json.loads((OUT/'probe.json').read_text())['cpu'],
             original_bytes=sum((src/f).stat().st_size for f in weights.EXPECTED),
             archives={},runs=[])
    archive={}
    for mode in ['compact','fast']:
        path=work/(mode+'.orc')
        weights.pack(src,path,mode)
        verify_file(path)
        weights.restore(path,work/mode)
        doc['archives'][mode]=dict(size=path.stat().st_size,sha256=reference.digest(path),
                  restored={key:reference.digest(work/mode/key) for key in weights.EXPECTED})
        archive[mode]=path
    for threads in [1,min(4,len(os.sched_getaffinity(0)))]:
        if any(r['reference']['threads']==threads for r in doc['runs']):continue
        env=dict(os.environ,OMP_NUM_THREADS=str(threads),MKL_NUM_THREADS=str(threads))
        subprocess.run([sys.executable,__file__,src,work,str(threads)],env=env,check=True)
        ref=json.loads((work/'original.json').read_text())
        ref.update(tokens_s=timing(ref),sha256=reference.digest(work/'reference.raw'),
                   greedy_sha256=reference.digest(work/'generation.raw'))
        print('SOURCE',threads,ref['tokens_s'],ref['peak_kib'],ref['sha256'])
        for name,n in [('short',8),('full',LENGTH)]:
            (work/f'{name}.ids').write_text(''.join(' '.join(map(str,ids[:n]))+'\n' for ids in ref['inputs']))
        entries={}
        doc['runs'].append(dict(reference=ref,results=entries))
        for mode in ['control','packed','bf16']+(['stream'] if threads==1 else []):
            package='fast' if mode=='stream' else 'compact'
            path=archive[package]
            item=execute(mode,path,work,threads,0)
            item['archive']=package
            item['scores']=compare(work/'reference.raw',work/'native.raw')
            generated=execute(mode,path,work,threads,GEN)
            item['continuation']=compare(work/'generation.raw',work/'native.raw')
            item['greedy']=[v for s in generated['samples'] for v in s['ids']]
            item['peak_kib']=max(item['peak_kib'],generated['peak_kib'])
            item['cache_bytes']=earlier.page_bytes(path)
            item['tokens_s']=timing(item)
            item['speedup']=item['tokens_s']/ref['tokens_s']
            item['peak_ratio']=ref['peak_kib']/item['peak_kib']
            item['top_matches']=sum(a==b for x,y in zip(ref['samples'],item['samples'],strict=True)
                          for a,b in zip(x['ids'],y['ids'],strict=True))
            item['greedy_matches']=sum(a==b for a,b in zip(ref['greedy'],item['greedy'],strict=True))
            item['exact_test']=item['scores']['sha256']==ref['sha256'] and item['continuation']['sha256']==ref['greedy_sha256']
            entries[mode]=item
            print('MEASURE',threads,mode,round(item['tokens_s'],3),item['peak_kib'],
                  item['top_matches'],item['greedy_matches'],item['scores'],item['continuation']['identical'])
            save(OUT/'strict.json',doc)
    if not all(v['exact_test'] for r in doc['runs'] for v in r['results'].values()):
        raise RuntimeError('At least one numerical path differed. Inspect results before use.')

if __name__=='__main__':
    if len(sys.argv)>1:original(Path(sys.argv[1]),Path(sys.argv[2]),int(sys.argv[3]))
    else:
        OUT.mkdir(exist_ok=True)
        with TemporaryDirectory() as tmp:
            bench(reference.download(ROOT/'.cache/smol'),Path(tmp))
