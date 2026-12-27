"""Benchmark exact incremental decoding. Run this file with the pinned CPU environment."""
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse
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
GEN=32
REPS=1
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
                samples=[],greedy=[],inputs=[],generation_s=[])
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
            def generate(capture):
                cache=None
                more=[]
                for j in range(8+GEN-1):
                    if j<8:y=x[:,j:j+1]
                    pred=net(y,past_key_values=cache,use_cache=True)
                    cache=pred.past_key_values
                    if j>=7:
                        if capture:pred.logits[0,-1].numpy().tofile(cont)
                        y=pred.logits[:,-1,:].argmax(-1,keepdim=True)
                        more.append(int(y.item()))
                return more
            more=generate(True)
            start=time.perf_counter()
            repeated=generate(False)
            result['generation_s'].append(time.perf_counter()-start)
            if more!=repeated:raise RuntimeError('inconsistent baseline')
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
          str(gen),str(REPS),dest,str(threads)]
    return json.loads(subprocess.check_output(args,text=True))

def bench(src,work,fusion=False,bpe=False,prefix=False):
    doc=dict(run=os.getenv('GITHUB_RUN_ID'),commit=os.getenv('GITHUB_SHA'),length=LENGTH,
             repeats=REPS,generated=GEN,samples=len(SAMPLES),
             cpu=json.loads((OUT/'probe.json').read_text())['cpu'],
             original_bytes=sum((src/f).stat().st_size for f in weights.EXPECTED),
             archives={},runs=[])
    archive={}
    smallest='refit' if prefix else 'bpe' if bpe else 'adaptive'
    for mode in ([smallest] if prefix else [smallest,'fast']):
        path=work/(mode+'.orc')
        if mode=='refit':
            from storage.refit import optimize
            base_file=work/'bpe.orc'
            weights.pack(src,base_file,'bpe')
            doc['refit']=optimize(base_file,path)
            base_file.unlink()
        else:
            weights.pack(src,path,mode)
        verify_file(path)
        weights.restore(path,work/mode)
        doc['archives'][mode]=dict(size=path.stat().st_size,sha256=reference.digest(path),
                  restored={key:reference.digest(work/mode/key) for key in weights.EXPECTED})
        archive[mode]=path
    # Deliberately alter a compressed byte, never the source or the distribution copy.
    damaged=work/'bad.orc'
    import shutil
    shutil.copyfile(archive[smallest],damaged)
    with damaged.open('r+b') as f:
        f.seek(100000)
        v=f.read(1)[0]
        f.seek(-1,1)
        f.write(bytes([v^1]))
    try:
        verify_file(damaged)
        raise RuntimeError('damaged archive was accepted')
    except ValueError:
        doc['corruption_rejected']=True
    # Exercise both the independent strict run and the public, fail-closed option.
    def cli(mode):
        r=subprocess.run([sys.executable,ROOT/'run.py',archive[smallest],'The mountain path',
                      '--mode',mode,'--tokens','12'],capture_output=True,text=True)
        if r.returncode:
            print(r.stderr)
            r.check_returncode()
        return r
    checked=cli('checked')
    strict=cli('strict')
    base=cli('reference')
    if base.stdout!=checked.stdout:raise ValueError('reference fallback failed')
    doc['cli']=dict(checked_agrees=base.stdout==checked.stdout,strict_agrees=base.stdout==strict.stdout,
                    status=checked.stderr.strip().splitlines()[-1],sample=base.stdout.strip())
    print('CLI',doc['cli'])
    save(OUT/'strict.json',doc)
    budget=min(4,len(os.sched_getaffinity(0)))
    for threads in [budget] if fusion else sorted({1,budget}):
        if any(r['reference']['threads']==threads for r in doc['runs']):continue
        env=dict(os.environ,OMP_NUM_THREADS=str(threads),MKL_NUM_THREADS=str(threads))
        subprocess.run([sys.executable,__file__,'--original',src,work,str(threads)],env=env,check=True)
        ref=json.loads((work/'original.json').read_text())
        ref.update(tokens_s=timing(ref),generated_s=GEN/statistics.median(ref['generation_s']),sha256=reference.digest(work/'reference.raw'),
                   greedy_sha256=reference.digest(work/'generation.raw'))
        print('SOURCE',threads,ref['tokens_s'],ref['peak_kib'],ref['sha256'])
        for name,n in [('short',8),('full',LENGTH)]:
            (work/f'{name}.ids').write_text(''.join(' '.join(map(str,ids[:n]))+'\n' for ids in ref['inputs']))
        entries={}
        doc['runs'].append(dict(reference=ref,results=entries))
        modes=['control','packed','bf16']+(['stream'] if threads==1 else [])
        if fusion:modes=['control','packed','fused','tiled','bf16','window']
        if bpe:modes=['control','packed','fused','bf16']
        if prefix:
            modes=['control','fused','prefix']
            # Cover a partial tile and the transition from scoring to generation.
            original_ids=(work/'short.ids').read_bytes()
            try:
                (work/'short.ids').write_text(''.join(' '.join(map(str,ids[:n]))+'\n'
                    for ids,n in zip(ref['inputs'],[1,2,7,9,15,17,23,43],strict=True)))
                tests=[]
                for opt in ['fused','prefix']:
                    v=execute(opt,archive[smallest],work,threads,7)
                    tests.append(([s['ids'] for s in v['samples']],reference.digest(work/'native.raw')))
                if tests[0]!=tests[1]:raise ValueError('prefix boundary error')
                doc['ragged']=dict(lengths=[1,2,7,9,15,17,23,43],tokens=7,matched=True,sha256=tests[0][1])
            finally:
                (work/'short.ids').write_bytes(original_ids)
        for mode in modes:
            package='fast' if mode in ('stream','window') else smallest
            path=archive[package]
            item=execute(mode,path,work,threads,0)
            item['archive']=package
            item['scores']=compare(work/'reference.raw',work/'native.raw')
            generated=execute(mode,path,work,threads,GEN)
            item['continuation']=compare(work/'generation.raw',work/'native.raw')
            item['greedy']=[v for s in generated['samples'] for v in s['ids']]
            item['generation_s']=[s['seconds'][0] for s in generated['samples']]
            item['generated_s']=GEN/statistics.median(item['generation_s'])
            item['generation_speedup']=item['generated_s']/ref['generated_s']
            item['peak_kib']=max(item['peak_kib'],generated['peak_kib'])
            item['cache_bytes']=earlier.page_bytes(path)
            item['tokens_s']=timing(item)
            item['speedup']=item['tokens_s']/ref['tokens_s']
            item['peak_ratio']=ref['peak_kib']/item['peak_kib']
            item['top_matches']=sum(a==b for x,y in zip(ref['samples'],item['samples'],strict=True)
                          for a,b in zip(x['ids'],y['ids'],strict=True))
            item['greedy_matches']=sum(a==b for a,b in zip(ref['greedy'],item['greedy'],strict=True))
            item['exact_test']=item['scores']['sha256']==ref['sha256'] and item['continuation']['sha256']==ref['greedy_sha256']
            limits=dict(exact_weights=doc['archives'][package]['restored']==weights.EXPECTED,
                   size=10*doc['archives'][package]['size']<=doc['original_bytes'],
                   speed=item['speedup']>=10 and item['generation_speedup']>=10,
                   process_memory=item['peak_ratio']>=10,
                   including_cache=10*(item['peak_kib']*1024+item['cache_bytes'])<=ref['peak_kib']*1024,
                   all_scores=item['exact_test'],all_choices=item['top_matches']==LENGTH*len(SAMPLES)
                   and item['greedy_matches']==GEN*len(SAMPLES))
            item['tests']=limits
            item['joint_on_sample']=all(limits.values())
            entries[mode]=item
            print('MEASURE',threads,mode,round(item['tokens_s'],3),item['peak_kib'],
                  item['top_matches'],item['greedy_matches'],item['scores'],item['continuation']['identical'])
            save(OUT/'strict.json',doc)
    if not all(v['exact_test'] for r in doc['runs'] for v in r['results'].values()):
        raise RuntimeError('At least one numerical path differed. Inspect results before use.')

def arguments(args=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--original',nargs=3,metavar=('SOURCE','OUTPUT','THREADS'))
    p.add_argument('--fusion',action='store_true')
    p.add_argument('--bpe',action='store_true')
    p.add_argument('--prefix',action='store_true')
    a=p.parse_args(args)
    if a.original and (a.bpe or a.fusion or a.prefix):p.error('choose a single run type')
    if a.prefix:a.bpe=True
    if a.bpe:a.fusion=True
    return a


if __name__=='__main__':
    a=arguments()
    if a.original:
        source,dest,workers=a.original
        original(Path(source),Path(dest),int(workers))
    else:
        OUT.mkdir(exist_ok=True)
        with TemporaryDirectory() as tmp:
            bench(reference.download(ROOT/'.cache/smol'),Path(tmp),
                  fusion=a.fusion,bpe=a.bpe,prefix=a.prefix)
