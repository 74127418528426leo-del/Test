"""Fresh-process exact reader tests. Separate after-load memory from peak memory."""
import gc
import json
import os
from pathlib import Path
import platform
import resource
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter

import numpy as np
from reference import download
from speed import PROMPT

N=64
REPEATS=3


def rss():
    return int(next(v.split()[1] for v in Path("/proc/self/status").read_text().splitlines()
                    if v.startswith("VmRSS:")))


def run(mode,path,work):
    import torch
    import transformers
    from tokenizers import Tokenizer
    from transformers import LlamaForCausalLM
    import resident
    start=perf_counter()
    if mode=="standard":
        net=LlamaForCausalLM.from_pretrained(str(path),local_files_only=True,use_safetensors=True,
                   dtype=torch.float32,attn_implementation="eager").eval().requires_grad_(False)
        info={"resident_weight_bytes":sum(q.numel()*q.element_size() for q in net.parameters())}
    else:
        net,info=resident.open_model(path)
    seconds=perf_counter()-start
    tok=Tokenizer.from_file(str(path/"tokenizer.json"))
    gc.collect()
    after_load=rss()
    x=torch.tensor([tok.encode(PROMPT*2,add_special_tokens=False).ids[:N]])
    with torch.inference_mode():
        logits=net(x,use_cache=False).logits
        if not torch.isfinite(logits).all() or logits.shape!=(1,N,49152):
            raise ValueError("bad scores")
        np.save(work/(mode+".npy"),logits[0].numpy())
        del logits
        generated=net.generate(x,do_sample=False,attention_mask=torch.ones_like(x),
                               max_new_tokens=16,min_new_tokens=16,pad_token_id=net.config.eos_token_id)
        np.save(work/(mode+"-ids.npy"),generated[0,N:].numpy())
        times=[]
        for i in range(REPEATS):
            cache=None
            t=perf_counter()
            for j in range(N):
                z=net(x[:,j:j+1],past_key_values=cache,use_cache=True)
                cache=z.past_key_values
            times.append(perf_counter()-t)
        del cache,z
    print(json.dumps(dict(mode=mode,threads=torch.get_num_threads(),torch=torch.__version__,
                       transformers=transformers.__version__,after_load_kib=after_load,
                       steady_kib=rss(),peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                       seconds=times,load_s=seconds,median_tokens_s=float(N/np.median(times)),**info)))


def compare():
    path=download(".cache/smol").resolve()
    doc=dict(run=os.getenv("GITHUB_RUN_ID"),commit=os.getenv("GITHUB_SHA"),tokens=N,
             cpu=next((s.split(":",1)[1].strip() for s in Path("/proc/cpuinfo").read_text().splitlines()
                       if s.startswith("model name")),platform.processor()))
    with TemporaryDirectory() as folder:
        tmp=Path(folder)
        for key in ("standard","resident"):
            out=subprocess.check_output([sys.executable,__file__,key,str(path),folder],text=True)
            doc[key]=json.loads(out.strip().splitlines()[-1])
            print(key,doc[key])
        ls=[np.load(tmp/(key+".npy")) for key in ("standard","resident")]
        ys=[np.load(tmp/(key+"-ids.npy")) for key in ("standard","resident")]
        doc["logits"]=ls[0].size
        doc["logits_equal"]=int((ls[0]==ls[1]).sum())
        doc["max_absolute_delta"]=float(np.max(np.abs(ls[0]-ls[1])))
        doc["generated_equal"]=int((ys[0]==ys[1]).sum())
        print("RESIDENT_RESULT",json.dumps(doc))
        if doc["logits_equal"]!=doc["logits"] or doc["generated_equal"]!=16:
            raise ValueError("different predictions")
    Path("resident.json").write_text(json.dumps(doc,indent=2)+"\n")
    lines=["## Same FP32 computation with lossless projection storage","",
           "| Mode | Weight bytes | RSS after load, MiB | Peak MiB | Tokens/s |","|---|---:|---:|---:|---:|"]
    for k in ("standard","resident"):
        r=doc[k]
        lines.append(f'|{k}|{r["resident_weight_bytes"]}|{r["after_load_kib"]/1024:.1f}|'
                     f'{r["peak_kib"]/1024:.1f}|{r["median_tokens_s"]:.2f}|')
    lines+=["",f'All {doc["logits"]:,} logits equal. All 16 greedy tokens equal.']
    Path("resident.md").write_text("\n".join(lines)+"\n")


if __name__=="__main__":
    if len(sys.argv)==1:
        compare()
    else:
        run(sys.argv[1],Path(sys.argv[2]),Path(sys.argv[3]))
