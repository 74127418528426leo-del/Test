"""Compare against the actual full-prompt Transformers greedy generation call."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import os
import resource
import subprocess
import sys
import time

import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT))
import reference
import weights
from direct_bench import page_bytes
from run import verify_file
from storage.refit import optimize

OUT=ROOT/'strict-out'
NEW=24
PROMPTS=[
    'Florida',
    'Two plus three equals',
    'Una biblioteca tiene siete estantes. Si hay doce libros en cada estante, en total hay',
    'Write a Python function that returns a copy of a list in reverse order.\n\ndef reverse_copy(items):\n',
    'A blue box is inside the green box. The green box is inside the red box. Which box holds the blue box directly?',
    'The first five letters of the alphabet in descending order are',
    'Translate to Spanish. The bus arrives at six in the morning.\n',
    'At sunset we placed the paper model flat on the table. As the card opened, the folded paper bridge',
    'The temperature fell from 17 degrees to minus 3 degrees. How many degrees did it fall?',
    'Return the following names in alphabetical order as a JSON list.\nZoe, Ana, Luis, Kate, Noor, Ben.\n',
    'A compass points north. I turn a quarter turn clockwise and then half a turn counterclockwise. Now I face',
    'If the package was 800 bytes before compression and 560 bytes after compression, the percentage saved was',
    'function sumEven(numbers) {\n    let total = 0;\n    for (const value of numbers) {\n',
    'El niño dejó el reloj sobre la mesa. Antes de salir, guardó el reloj en una caja y después cerró la puerta. ¿Dónde está el reloj?',
    'A garden contains six rows of yellow flowers and four rows of white flowers. Every row has nine plants. There are also three small trees. Counting all the flowers without the trees gives',
    'Consider this sequence of events. First, the librarian put the map in the blue folder and placed the folder on a shelf. Then she took the map out, folded it twice, and returned it to the wooden desk. Her assistant carried the empty blue folder to the storage room. Where is the map now?'
]

def reference_run(src,tmp,n,repeats=1):
    import torch
    import transformers
    torch.set_num_threads(n)
    torch.set_num_interop_threads(1)
    torch.set_grad_enabled(False)
    t=time.perf_counter()
    model,tok=reference.load(src)
    rows=[]
    ref={'threads':n,'torch':torch.__version__,'transformers':transformers.__version__,
         'load_s':time.perf_counter()-t,'samples':rows}
    with torch.inference_mode(),(tmp/'truth.bin').open('wb') as f:
        for p in PROMPTS:
            ids=tok.encode(p,add_special_tokens=False).ids
            x=torch.tensor([ids])
            kw=dict(attention_mask=torch.ones_like(x),do_sample=False,max_new_tokens=NEW,
                    pad_token_id=model.config.eos_token_id)
            warm=model.generate(x,return_dict_in_generate=True,output_logits=True,**kw)
            expected=warm.sequences[0,len(ids):].tolist()
            scores=torch.cat(warm.logits).cpu().numpy()
            assert scores.shape==(len(expected),49152) and np.isfinite(scores).all()
            assert scores.argmax(1).tolist()==expected
            scores.tofile(f)
            times=[]
            for _ in range(repeats):
                t=time.perf_counter()
                got=model.generate(x,**kw)
                times.append(time.perf_counter()-t)
                if got[0,len(ids):].tolist()!=expected:raise ValueError('repeat mismatch')
            rows.append(dict(input=ids,ids=expected,seconds=times[0] if repeats==1 else times))
    ref['peak_kib']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    ref['raw_sha256']=reference.digest(tmp/'truth.bin')
    (tmp/'baseline.json').write_text(json.dumps(ref))

def run(tmp):
    OUT.mkdir(exist_ok=True)
    src=reference.download(ROOT/'.cache/smol')
    parent=tmp/'bpe.orc'
    arc=tmp/'refit.orc'
    weights.pack(src,parent,'bpe')
    trace=optimize(parent,arc)
    parent.unlink()
    verify_file(arc)
    cpu=json.loads((OUT/'probe.json').read_text())['cpu']
    threads=min(4,len(os.sched_getaffinity(0)))
    env=dict(os.environ,OMP_NUM_THREADS=str(threads),MKL_NUM_THREADS=str(threads))
    subprocess.run([sys.executable,__file__,'--reference',src,tmp,str(threads)],env=env,check=True)
    ref=json.loads((tmp/'baseline.json').read_text())
    items=ref['samples']
    truth=np.memmap(tmp/'truth.bin',mode='r',dtype='<u4').reshape(-1,49152)
    assert len(truth)==sum(len(i['ids']) for i in items)
    args=tmp/'input.txt'
    args.write_text(''.join(' '.join(map(str,r['input']))+'\n' for r in items))
    base=sum(r['seconds'] for r in items)
    doc=dict(cpu=cpu,run=os.getenv('GITHUB_RUN_ID'),commit=os.getenv('GITHUB_SHA'),
             archive=trace['archive'],archive_bytes=trace['archive_bytes'],
             source=weights.EXPECTED,maximum=NEW,reference=ref,readers={})
    raw=tmp/'candidate.bin'
    for mode in ['prefix','scalar','whole']:
        row=json.loads(subprocess.check_output([HERE/'engine',mode,arc,args,str(NEW),'1',raw,str(threads)],
                                               text=True,env=env))
        assert row['threads']==threads and len(row['samples'])==len(items)
        row['cache_bytes']=page_bytes(arc)
        tested=np.memmap(raw,mode='r',dtype='<u4').reshape(len(items),NEW,49152)
        if not np.isfinite(tested.view('<f4')).all():raise ValueError('nonfinite candidate')
        selected=[]
        start=0
        for i,(a,r) in enumerate(zip(items,row['samples'],strict=True)):
            size=len(a['ids'])
            v=tested[i,:size]
            assert v.view('<f4').argmax(1).tolist()==r['ids'][:size]
            selected.append(v)
            r['positions']=size
            r['same_ids']=sum(x==y for x,y in zip(a['ids'],r['ids'][:size],strict=True))
            r['same_scores']=int((truth[start:start+size]==v).sum())
            start+=size
        x=np.concatenate(selected)
        del selected,v,tested
        diff=x!=truth
        row['identical']=int(truth.size-diff.sum())
        row['equal_rows']=int((~diff.any(1)).sum())
        row['scores']=int(truth.size)
        row['matching_prompts']=sum(s['positions']==s['same_ids'] for s in row['samples'])
        row['choices']=sum(s['same_ids'] for s in row['samples'])
        row['max_delta']=float(abs(x.view('<f4')-truth.view('<f4')).max())
        import hashlib
        row['raw_sha256']=hashlib.sha256(x.tobytes()).hexdigest()
        elapsed=sum(s['seconds'][0] for s in row['samples'])
        row['effective_speedup']=base/elapsed
        row['effective_tokens_s']=len(truth)/elapsed
        doc['readers'][mode]=row
        (OUT/'generate.json').write_text(json.dumps(doc,separators=(',',':'))+'\n')
        print(cpu,mode,row['choices'],len(truth),row['equal_rows'],row['identical'],truth.size,
              row['effective_speedup'],row['peak_kib'])
    if any(doc['readers'][name]['raw_sha256']!=ref['raw_sha256'] for name in ('scalar','whole')):
        raise ValueError('Whole-prompt test found a numerical difference. Keep the reference default.')

if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='--reference':
        reference_run(Path(sys.argv[2]),Path(sys.argv[3]),int(sys.argv[4]))
    else:
        if '--legacy' in sys.argv:
            with TemporaryDirectory() as td:run(Path(td))
        else:
            from compare import main
            main()
