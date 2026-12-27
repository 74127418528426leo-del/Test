"""Exercise the user command and the whole-prompt length boundaries.

This test never feeds an expected output to the native reader. Every prompt
is a distinct slice of new text, even at neighboring token lengths. The
throughput experiment in compare.py is separate from this correctness test.
"""
from pathlib import Path
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT))
import reference
import run
import weights

LENGTHS=(1,2,3,4,7,8,9,15,16,17,31,32,33,47,48,49,63,64,65,95,96,97,
         127,128,129,191,192,193,255,256,257,383,384,385,510,511,512)
STEPS=4
PROMPT="Si un libro está en la tercera repisa de la biblioteca, ¿dónde está el libro?"


def source_hashes(src):
    if {k:reference.digest(src/k) for k in weights.EXPECTED}!=weights.EXPECTED:
        raise ValueError('unexpected original checkpoint')
    root=hashlib.sha256()
    with (src/weights.WEIGHTS).open('rb') as f:
        header=f.read(8)
        header+=f.read(int.from_bytes(header,'little'))
        layout=weights.load_header(header)
        for key,j,n in weights.tiles():
            x=os.pread(f.fileno(),n*2,len(header)+layout[key]['data_offsets'][0]+j*2)
            if len(x)!=n*2:raise ValueError('short tile')
            root.update(hashlib.sha256(x).digest())
    results=(hashlib.sha256(header).hexdigest(),root.hexdigest())
    if results!=(run.HEADER_SHA256,run.TILE_ROOT):
        raise ValueError('incorrect verification constants')
    return results


def samples(tokenizer):
    for length in LENGTHS:
        lines=[f'Field notebook {length}. On a windy afternoon, a sailor near the coast writes,\n']
        for j in range(36):
            lines.append(f'Entry {j}. At dock {3+(j*13+length)%71} the compass reads {(17*j+length)%360} degrees. ')
            lines.append(f'Quedan {j+length} hojas. 🌊  風と水  λ({j}) = {j*j}.\n')
        tokens=tokenizer.encode(''.join(lines),add_special_tokens=False).ids
        if len(tokens)<length:raise ValueError('short example')
        yield tokens[-length:]


def time_command(args):
    start=time.perf_counter()
    out=subprocess.check_output(args,text=True,cwd=ROOT)
    return out,time.perf_counter()-start


def original(src):
    import torch
    with torch.inference_mode():
        model,tokenizer=reference.load(src)
        ids=tokenizer.encode(PROMPT,add_special_tokens=False).ids
        x=torch.tensor([ids])
        y=model.generate(x,attention_mask=torch.ones_like(x),do_sample=False,max_new_tokens=24,
                         pad_token_id=model.config.eos_token_id)
        print(tokenizer.decode(ids+run.visible(y[0,len(ids):].tolist())))


def launch(src,arc,refit,mode,n):
    expected,t=time_command([sys.executable,__file__,'original',src])
    results={'source':t}
    for name,reader,file in [('refit',mode,refit),('conditional',mode,arc),
                             ('restored','reference',arc)]:
        got,t=time_command([sys.executable,ROOT/'run.py',file,PROMPT,'--mode',reader,
                            '--threads',str(n),'--tokens','24'])
        if got!=expected:raise ValueError('CLI answer differs from original: '+name)
        results[name]=t
    return dict(prompt=PROMPT,answer=expected,seconds=results,requested_tokens=24)


def damaged(arc,work,mode,n):
    from storage.bitcheck import last_location
    copy=work/'changed.orc'
    shutil.copyfile(arc,copy)
    try:
        with copy.open('r+b') as f:
            index,_=weights.directory(f)
            key,j,count,size,offset=index[-1]
            f.seek(offset)
            packet=f.read(size)
            last=last_location(work,packet,count)
            if not 0<last<size-1:raise ValueError('no low bit')
            f.seek(offset+last)
            if f.write(bytes([packet[last]^16]))!=1:raise ValueError('short write')
        result=subprocess.run([sys.executable,ROOT/'run.py',copy,PROMPT,'--mode',mode,
                               '--threads',str(n),'--tokens','1'],capture_output=True,text=True)
        if (result.returncode==0 or result.stdout or
            'loaded weights differ from the original' not in result.stderr):
            raise ValueError('damaged input was not rejected before generation: '+result.stderr[-400:])
        return dict(bit_changes=1,offset=offset+last,xor=16,emitted_bytes=0,refused=True)
    finally:
        copy.unlink()


def compare(src,archive,work,mode,n):
    import numpy as np
    import torch
    from score_check import compare as compare_bits
    torch.set_num_threads(n)
    torch.set_num_interop_threads(1)
    with torch.inference_mode():
        model,tok=reference.load(src)
        prompts=list(samples(tok))
        inputs=work/'boundary-input'
        dump=work/'boundary-logits'
        inputs.write_text(''.join(' '.join(map(str,x))+'\n' for x in prompts))
        cmd=[HERE/'engine',mode,archive,inputs,str(STEPS),'0',dump,str(n),'--verify-resident']
        record=json.loads(subprocess.check_output(cmd,text=True))
        if record['verified_root']!=run.TILE_ROOT:raise ValueError('unverified')
        values=np.memmap(dump,mode='r',dtype='<f4',shape=(len(prompts),STEPS,49152))
        if dump.stat().st_size!=values.nbytes:raise ValueError('unexpected score length')
        original=hashlib.sha256()
        actual=hashlib.sha256()
        rows=[]
        for ids,row,logits in zip(prompts,record['samples'],values,strict=True):
            x=torch.tensor([ids])
            ref=model.generate(x,attention_mask=torch.ones_like(x),do_sample=False,
                               max_new_tokens=STEPS,pad_token_id=model.config.eos_token_id,
                               return_dict_in_generate=True,output_logits=True)
            expected=ref.sequences[0,len(ids):].tolist()
            wanted=torch.cat(ref.logits).cpu().numpy()
            k=len(expected)
            matched=compare_bits(wanted,expected,logits[:k],row['ids'][:k])
            original.update(wanted.tobytes())
            actual.update(logits[:k].tobytes())
            rows.append(dict(length=len(ids),original=expected,candidate=row['ids'][:k],
                             identical_ids=matched['identical_ids'],scores=matched['scores'],
                             identical_scores=matched['identical_scores'],equal=matched['equal']))
    return dict(rows=rows,reference_sha256=original.hexdigest(),candidate_sha256=actual.hexdigest(),
                same_ids=sum(r['identical_ids'] for r in rows),tokens=sum(len(r['original']) for r in rows),
                same_scores=sum(r['identical_scores'] for r in rows),scores=sum(r['scores'] for r in rows),
                exact_lengths=sum(r['equal'] for r in rows))


def main(src,arc,refit,work,mode,n):
    h,root=source_hashes(src)
    reader='strict-'+mode
    doc=dict(cpu=next(l.split(':',1)[1].strip() for l in Path('/proc/cpuinfo').read_text().splitlines()
                      if l.startswith('model name')),run=os.getenv('GITHUB_RUN_ID'),
             commit=os.getenv('GITHUB_SHA'),mode=reader,threads=n,header=h,verified_root=root,
             archive=reference.digest(arc),refit=reference.digest(refit))
    doc['launch']=launch(src,arc,refit,reader,n)
    print('Process wall times including verification',doc['launch']['seconds'],flush=True)
    doc['negative']=damaged(arc,work,reader,n)
    print('One altered weight bit refused without output',flush=True)
    doc['boundaries']=compare(src,arc,work,mode,n)
    payload=json.dumps(doc,allow_nan=False,separators=(',',':'))
    (ROOT/'strict-out'/'boundaries.json').write_text(payload+'\n')
    for i in range(0,len(payload),2250):print('ORCHESTRA_LIMITS',i,payload[i:i+2250])
    if doc['boundaries']['exact_lengths']!=len(LENGTHS):
        raise ValueError('some whole-prompt lengths differ from original generation')


if __name__=='__main__':
    if sys.argv[1]=='original':
        original(Path(sys.argv[2]))
    else:
        main(*(Path(a).resolve() for a in sys.argv[1:5]),sys.argv[5],int(sys.argv[6]))
