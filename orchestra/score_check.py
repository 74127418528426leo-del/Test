"""Run a user's prompt and compare every raw next-token score before reporting.

This check pays for both executions. A missing reference is a fatal error.
It emits only the original answer. No prompt, scores or answer are uploaded.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import numpy as np
import reference
from storage.restore_parallel import restore

ROOT=Path(__file__).resolve().parent


def compare(logits,expected,scores,observed):
    original=np.asarray(logits,dtype='<f4')
    draft=np.asarray(scores,dtype='<f4')
    if original.shape!=(len(expected),49152) or draft.shape!=original.shape or not expected:
        raise ValueError('wrong score dimensions')
    if not np.isfinite(original).all() or not np.isfinite(draft).all():
        raise ValueError('nonfinite scores')
    if original.argmax(1).tolist()!=expected or draft.argmax(1).tolist()!=observed:
        raise ValueError('score and token mismatch')
    matches=original.view('<u4')==draft.view('<u4')
    return dict(equal=bool(matches.all()) and observed==expected,positions=len(expected),
                identical_scores=int(matches.sum()),scores=int(matches.size),
                identical_ids=sum(x==y for x,y in zip(observed,expected,strict=True)),
                reference_sha256=hashlib.sha256(original.tobytes()).hexdigest(),
                candidate_sha256=hashlib.sha256(draft.tobytes()).hexdigest())


def check_prompt(path,prompt,mode,count,threads):
    import torch
    if mode not in ('whole','paged','stripe','parallel') or not 1<=count<=512 or not 1<=threads<=16:
        raise ValueError('invalid reader, count or threads')
    torch.set_num_threads(threads)
    torch.set_num_interop_threads(1)
    with TemporaryDirectory() as td,torch.inference_mode():
        root=Path(td)
        restore(path,root/'model',threads)
        model,tok=reference.load(root/'model')
        ids=tok.encode(prompt,add_special_tokens=False).ids
        if not 1<=len(ids)<=512:
            raise ValueError('choose 1 to 512 input tokens')
        x=torch.tensor([ids])
        source=model.generate(x,attention_mask=torch.ones_like(x),do_sample=False,max_new_tokens=count,
                pad_token_id=model.config.eos_token_id,return_dict_in_generate=True,output_logits=True)
        wanted=source.sequences[0,len(ids):].tolist()
        logits=torch.cat(source.logits).cpu().numpy()
        record=dict(reader=mode,output_ids=wanted,original=tok.decode(wanted),weights_verified=True)
        if not np.isfinite(logits).all() or logits.argmax(1).tolist()!=wanted:
            raise ValueError('invalid original generation')
        inputs=root/'ids'
        inputs.write_text(' '.join(map(str,ids))+'\n')
        out=root/'raw'
        try:
            measured=json.loads(subprocess.check_output(
                [ROOT/'strict/engine',mode,path,inputs,str(len(wanted)),'0',out,str(threads)],
                text=True,env=dict(os.environ,OMP_NUM_THREADS=str(threads),MKL_NUM_THREADS=str(threads))))
            if measured['threads']!=threads or measured['mode']!=mode:
                raise ValueError('reader mismatch')
            candidate=np.fromfile(out,dtype='<f4').reshape(len(wanted),49152)
            record.update(compare(logits,wanted,candidate,measured['samples'][0]['ids']))
        except (OSError,subprocess.CalledProcessError,ValueError,KeyError,IndexError) as error:
            record.update(equal=False,reader_error=str(error))
        return record


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('archive',type=Path)
    p.add_argument('prompt')
    p.add_argument('--mode',choices=['whole','stripe','parallel','paged'],default='whole')
    p.add_argument('--tokens',type=int,default=24)
    p.add_argument('--threads',type=int,default=4)
    args=p.parse_args()
    result=check_prompt(args.archive,args.prompt,args.mode,args.tokens,args.threads)
    print(json.dumps(result,ensure_ascii=False,indent=2))
    if not result['equal']:
        raise SystemExit(1)
