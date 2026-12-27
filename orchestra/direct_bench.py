"""Compare native readers against original PyTorch and against each other.

Same single-thread budget, input IDs, score positions and system for each run.
Tokenization, compilation, archive construction and checkpoint loading are untimed.
"""
import argparse
import ctypes
import json
import mmap
import os
from pathlib import Path
import platform
import resource
import shutil
import statistics
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter

import numpy as np

import reference
from speed import PROMPT
import weights

ROOT=Path(__file__).resolve().parent
N=64
REPS=3
OUT=Path("direct-out")
LIMITS=dict(storage=.1,ram=.1,speed=10.)
SAMPLES=[
    PROMPT*2,
    "A square has sides of equal length. If each side measures 12 centimeters, the perimeter is "
    "found by adding four lengths. To verify this measurement, suppose that a second square "
    "has sides twice as long. What happens to the area and to the perimeter? Explain why. Trace the four sides in order. Use the same ruler for each side.",
    "Durante el invierno el jardín parecía dormido. Una tarde vi que entre las piedras del camino "
    "había nacido una pequeña flor de color azul. A la mañana siguiente fui a buscarla con mi hermana "
    "y descubrimos que se había abierto otra junto a la ventana.",
    "def count_paths(grid):\n    rows, cols = len(grid), len(grid[0])\n"
    "    ways = [0] * cols\n    ways[0] = 1\n    for row in grid:\n"
    "        for j, cell in enumerate(row):\n            if cell == '#':\n                ways[j] = 0\n"
    "            elif j:\n                ways[j] += ways[j - 1]\n    return ways[-1]\n",
]


def save(p,obj):
    p.write_text(json.dumps(obj,allow_nan=False,indent=2,sort_keys=True)+"\n")


def page_bytes(path):
    """Snapshot Linux file-page residency. It does not measure reads from the drive."""
    with path.open("rb") as f, mmap.mmap(f.fileno(),0,access=mmap.ACCESS_COPY) as m:
        size=mmap.PAGESIZE
        pages=(len(m)+size-1)//size
        flags=(ctypes.c_ubyte*pages)()
        fn=ctypes.CDLL(None,use_errno=True).mincore
        fn.argtypes=(ctypes.c_void_p,ctypes.c_size_t,ctypes.c_void_p)
        if fn(ctypes.addressof(ctypes.c_char.from_buffer(m)),len(m),flags):
            raise OSError(ctypes.get_errno(),"mincore")
        return size*sum(c&1 for c in flags)


def worker(src,work):
    import torch
    import transformers
    begin=perf_counter()
    model,tok=reference.load(src)
    load=perf_counter()-begin
    torch.set_num_threads(1)
    saved=[]
    with torch.inference_mode():
        for i,text in enumerate(SAMPLES):
            ids=tok.encode(text,add_special_tokens=False).ids[:N]
            if len(ids)!=N:
                raise ValueError("short prompt")
            (work/f"{i}.ids").write_text(" ".join(map(str,ids))+"\n")
            x=torch.tensor([ids],dtype=torch.long)
            def evaluate(capture):
                cache=None
                rows=[]
                for j in range(N):
                    pred=model(x[:,j:j+1],past_key_values=cache,use_cache=True)
                    cache=pred.past_key_values
                    if capture:
                        rows.append(pred.logits[0,-1])
                if capture:
                    return torch.stack(rows).numpy()
            scores=evaluate(True)
            if scores.shape!=(N,49152) or not np.isfinite(scores).all():
                raise ValueError("nonfinite original logits")
            scores.tofile(work/f"{i}.torch")
            times=[]
            for _ in range(REPS):
                start=perf_counter()
                evaluate(False)
                times.append(perf_counter()-start)
            cache=None
            y=x
            greedy=[]
            for j in range(16):
                pred=model(y,past_key_values=cache,use_cache=True)
                cache=pred.past_key_values
                y=pred.logits[:,-1,:].argmax(-1,keepdim=True)
                greedy.append(int(y.item()))
            saved.append({"seconds":times,"greedy":greedy,"top":scores.argmax(1).tolist(),
                          "ids":ids,"scores_sha":reference.digest(work/f"{i}.torch")})
    save(work/"torch.json",dict(samples=saved,peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                   load_seconds=load,threads=torch.get_num_threads(),torch=torch.__version__,
                   transformers=transformers.__version__))


def engine(mode,archive,ids,out="-",new=0,repeats=REPS):
    argv=[ROOT/"native/engine",mode,archive,ids,str(new),str(repeats),out]
    return json.loads(subprocess.check_output(argv,text=True))


def gates(doc,results):
    ref=doc["original"]
    for name,entry in results.items():
        tok=entry["tokens_s"]
        profile=entry["archive"]
        count=doc["sizes"][profile]
        exact=doc["verified"][profile]
        top=entry["matches"]==N*len(SAMPLES) and entry["greedy_matches"]==16*len(SAMPLES)
        same=entry["same_scores_native"]
        rss=entry["peak_kib"]/ref["peak_kib"]
        rate=tok/ref["tokens_s"]
        cap=entry["peak_kib"]*1024+entry["pages_after_bytes"]
        checks=dict(restore=exact,size=count*10<=doc["sizes"]["original"],speed=rate>=10.,
                    process_ram=rss<=.1,with_cached_file=cap*10<=ref["peak_kib"]*1024,
                    torch_choices=top,torch_scores=entry["exact_torch_scores"]==N*len(SAMPLES)*49152,
                    native_scores=same)
        entry.update(pass_all=all(checks.values()),checks=checks,vs_torch_speed=rate,
                     vs_torch_rss=rss,vs_original_size=count/doc["sizes"]["original"])


def benchmark(src,work):
    OUT.mkdir(exist_ok=True)
    from run import verify_file
    packs={k:OUT/f"SmolLM2-135M-{k}.orc" for k in ("compact","fast")}
    doc=dict(commit=os.getenv("GITHUB_SHA"),run=os.getenv("GITHUB_RUN_ID"),
             cpu=next((s.split(":",1)[1].strip() for s in Path("/proc/cpuinfo").read_text().splitlines()
                       if s.startswith("model name")),platform.processor()),
             platform=platform.platform(),tokens=N,repeats=REPS,limits=LIMITS,
             sizes={"original":sum((src/key).stat().st_size for key in weights.EXPECTED)},
             hashes={},restored={},verified={})
    for label,path in packs.items():
        if not path.exists():
            weights.pack(src,path,label)
        verify_file(path)
        dest=work/label
        weights.restore(path,dest)
        doc["hashes"][label]=reference.digest(path)
        doc["restored"][label]={k:reference.digest(dest/k) for k in weights.EXPECTED}
        doc["verified"][label]=doc["restored"][label]==weights.EXPECTED
        doc["sizes"][label]=path.stat().st_size
        print("PROOF",label,path.stat().st_size,doc["verified"][label])
    altered=work/"altered.orc"
    shutil.copyfile(packs["fast"],altered)
    with altered.open("r+b") as f:
        f.seek(8000)
        byte=f.read(1)[0]
        f.seek(-1,1)
        f.write(bytes([byte^1]))
    try:
        verify_file(altered)
    except ValueError:
        doc["corruption_rejected"]=True
    else:
        raise ValueError("accepted a corrupted archive")
    subprocess.run([sys.executable,__file__,"--worker",src,work],check=True)
    ref=json.loads((work/"torch.json").read_text())
    ref["tokens_s"]=N/statistics.median(t for s in ref["samples"] for t in s["seconds"])
    doc["original"]=ref
    ref["pages_after_bytes"]=page_bytes(src/weights.WEIGHTS)
    ref["per_file_bytes"]={k:(src/k).stat().st_size for k in weights.EXPECTED}
    print("PYTORCH",ref["tokens_s"],ref["peak_kib"])
    results={}
    base_hash=[]
    # The compact encoder keeps its smaller storage, expanding one time at BF16 load.
    for name,mode,profile in [("dense","dense","fast"),("bf16","bf16","compact"),
                              ("packed","packed","fast"),("converted","packed","compact"),
                              ("stream","stream","fast")]:
        pack=packs[profile]
        measurements=[]
        before=page_bytes(pack)
        for i,s in enumerate(ref["samples"]):
            dump=work/"candidate.raw"
            entry=engine(mode,pack,work/f"{i}.ids",dump)
            full=engine(mode,pack,work/f"{i}.ids",new=16,repeats=0)
            entry["greedy"]=full["ids"]
            entry["scores_sha"]=reference.digest(dump)
            if name=="dense":
                base_hash.append(entry["scores_sha"])
            gold=np.fromfile(work/f"{i}.torch","<f4").reshape(N,-1)
            pred=np.fromfile(dump,"<f4").reshape(N,-1)
            if gold.shape!=pred.shape or not np.isfinite(pred).all():
                raise ValueError("prediction shape or nonfinite logits")
            if pred.argmax(1).tolist()!=entry["ids"]:
                raise ValueError("score and token stream disagree")
            entry["max_delta"]=float(np.abs(gold-pred).max())
            entry["exact_torch_scores"]=int((gold==pred).sum())
            entry["greedy_matches"]=sum(a==b for a,b in zip(s["greedy"],entry["greedy"],strict=True))
            entry["matches"]=sum(a==b for a,b in zip(entry["ids"],s["top"],strict=True))
            measurements.append(entry)
        result=dict(samples=measurements,archive=profile,mode=mode,pages_before_bytes=before,
                    pages_after_bytes=page_bytes(pack),peak_kib=max(s["peak_kib"] for s in measurements),
                    tokens_s=N/statistics.median(t for s in measurements for t in s["seconds"]),
                    max_delta=max(s["max_delta"] for s in measurements),
                    same_scores_native=base_hash==[s["scores_sha"] for s in measurements])
        for k in ("matches","greedy_matches","exact_torch_scores"):
            result[k]=sum(s[k] for s in measurements)
        if not result["same_scores_native"]:
            raise ValueError("compressed arithmetic differs from the dense native calculation")
        results[name]=result
        print("READOUT",name,{k:v for k,v in result.items() if k!="samples"})
    # Exercise the public tokenizer and strict/accelerated front ends on actual text.
    import run
    from tokenizers import Tokenizer
    tokenizer=Tokenizer.from_str(run.verify_file(packs['compact']).decode())
    ids=tokenizer.encode('The mountain path', add_special_tokens=False).ids
    original_ids=run.reference_tokens(packs['compact'],ids,8)
    cli={}
    for key in ('compact','fast'):
        text=subprocess.check_output([sys.executable,ROOT/'run.py',packs[key],'The mountain path',
                                      '--mode','packed','--tokens','8'],text=True).strip()
        if text!=tokenizer.decode(ids+original_ids).strip():
            raise ValueError('prompt continuation mismatch')
        cli[key]=text
    doc['prompt_check']=cli
    gates(doc,results)
    doc["results"]=results
    save(OUT/"direct.json",doc)
    lines=["## Direct lossless CPU inference", "",
      "One thread. Each timing is the median over twelve 64-token passes, three per input.",
      "The peak covers the process. File cache is reported separately. Rates exclude loading and tokenization.",
      "", "| Mode | Package MB | Tokens/s | Peak MiB | Cached file MiB | Next-token matches | Greedy matches |",
      "|---|---:|---:|---:|---:|---:|---:|",
      f'| Original PyTorch | {doc["sizes"]["original"]/1e6:.2f} | {ref["tokens_s"]:.2f} | '
      f'{ref["peak_kib"]/1024:.2f} | {ref["pages_after_bytes"]/2**20:.2f} | reference | reference |']
    for k,r in results.items():
        lines.append(f'|{k}|{doc["sizes"][r["archive"]]/1e6:.2f}|{r["tokens_s"]:.2f}|'
                    f'{r["peak_kib"]/1024:.2f}|{r["pages_after_bytes"]/2**20:.2f}|'
                    f'{r["matches"]}/256|{r["greedy_matches"]}/64|')
    lines.extend(["","All native output score hashes matched the dense native calculation.",
                  "Joint target passed by "+str([k for k,r in results.items() if r["pass_all"]])+"."])
    (OUT/"direct.md").write_text("\n".join(lines)+"\n")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--worker",nargs=2,type=Path)
    args=p.parse_args()
    if args.worker:
        worker(*args.worker)
    else:
        with TemporaryDirectory() as tmp:
            benchmark(reference.download(Path(".cache/smol")).resolve(),Path(tmp))
