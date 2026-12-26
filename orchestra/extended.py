"""Isolate extra training from storage. Same minibatches and step count on both new arms."""
import argparse
import json
import math
import os
from pathlib import Path
import struct
from time import perf_counter

import numpy as np
import torch
from torch.nn import functional as F

import codec
import compact
from reference import digest
import recurrent
import train

STEPS, WARM, FREEZE = 7200, 3100, 4750
SEEDS = (7, 29, 61)
PLAN = {"tokens.weight":3, "cell.weight_ih_l0":2, "cell.weight_hh_l0":2}
OUT = Path("extended-out")


def grid(model):
    # Keep one scale per row for the entire low-precision stage. Avoid changes
    # to all 64 codes whenever a single extreme weight changes sign.
    return {k: torch.from_numpy(codec.quantize(p.detach().numpy(),PLAN[k])[1].astype("float32"))
            for k,p in model.named_parameters() if k in PLAN}


def projected(model, scale, mix):
    weights, codes = {}, {}
    for k,p in model.named_parameters():
        if k not in PLAN:
            weights[k]=p
            continue
        m = 1 << (PLAN[k]-1)
        q = (p.detach()/scale[k]).round().clamp(-m,m-1)
        codes[k]=(q+m).to(torch.uint8)
        weights[k]=p + mix*(q*scale[k]-p.detach())
    return weights,codes


@torch.no_grad()
def checkpoint(model, scale, path):
    # Standard OBL1 binary using the training grid, including scale bytes.
    view, codes = projected(model,scale,1.)
    with path.open("wb") as f:
        f.write(recurrent.HEADER.pack(b"OBL1",64,1))
        for k,p in model.named_parameters():
            if k=="cell.bias_hh_l0":
                continue
            if k in PLAN:
                values=codes[k].numpy()
                payload=codec.HEADER.pack(PLAN[k], *values.shape)+scale[k].numpy().astype("<f2").tobytes()
                for bit in range(PLAN[k]):
                    payload+=np.packbits((values>>bit)&1, bitorder="little").tobytes()
            else:
                if k=="cell.bias_ih_l0":
                    p=p+model.cell.bias_hh_l0
                payload=p.detach().numpy().astype("<f2").tobytes()
            f.write(struct.pack("<I",len(payload)))
            f.write(payload)
    back = recurrent.load(path)
    x = torch.arange(64).reshape(1,-1)
    match = torch.func.functional_call(model,view,(x,),strict=True)
    torch.testing.assert_close(match, back(x), rtol=.003, atol=.02)


def fit(model, batches, tiny):
    start = perf_counter()
    rate = .005 if tiny else .0015
    optimizer = torch.optim.AdamW(model.parameters(),lr=rate,weight_decay=.02)
    for i, rows in enumerate(batches):
        lr = rate*min(1., (i+1)/100)*(.035+.965*(1+math.cos(math.pi*i/STEPS))/2)
        optimizer.param_groups[0]["lr"]=lr
        x,y = rows[:,:-1],rows[:,1:]
        optimizer.zero_grad(set_to_none=True)
        if tiny and i >= WARM:
            if i==WARM:
                scale=grid(model)
            mix=min(1.,(i+1-WARM)/(FREEZE-WARM))
            params,_=projected(model,scale,mix)
            out=torch.func.functional_call(model,params,(x,),strict=True)
        else:
            out=model(x)
        loss=F.cross_entropy(out.flatten(0,1),y.flatten())
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(),1.,error_if_nonfinite=True)
        optimizer.step()
        if tiny and i>=WARM:
            with torch.no_grad():
                for k,p in model.named_parameters():
                    if k in PLAN:
                        q=p/scale[k]
                        m=1<<(PLAN[k]-1)
                        p.copy_(q.clamp(-m-.45,m-.55)*scale[k])
        if (i+1)%600==0:
            print("compact" if tiny else "dense", i+1, loss.item()/math.log(2), perf_counter()-start)
    model.eval()
    return perf_counter()-start, scale if tiny else None


def stats(data, base):
    rng = np.random.default_rng(291)
    idx = rng.integers(len(data),size=(4000,len(data)))
    diff = data-base
    a=np.percentile(diff[idx,0].mean(1),[2.5,97.5]).tolist()
    b=np.percentile(100*diff[idx,1].mean(1),[2.5,97.5]).tolist()
    return dict(bpb_delta_ci=a, accuracy_delta_pp_ci=b, passed=a[1]<=.03 and b[0]>=-1.)


def original(seed, raw):
    doc=json.loads(Path("evidence/design.json").read_text())
    record=next(t["records"]["dense"] for t in doc["trials"] if t["seed"]==seed)
    path=Path("design-out")/record["file"]
    if path.is_file() and digest(path)==record["sha256"]:
        return path,True
    torch.manual_seed(seed)
    net=compact.ByteLM(False)
    batches=train.train_batches(raw,seed)
    train.fit(net,batches[:-train.FINISH],seed)
    train.fit(net,batches[-train.FINISH:],seed,train.STEPS-train.FINISH)
    path=OUT/record["file"]
    compact.save(net,path)
    return path,digest(path)==record["sha256"]


def main(seed):
    OUT.mkdir(exist_ok=True)
    raw=train.text("train")
    ref, archived = original(seed,raw)
    # Exact same sampling rule and 64-byte context for both 7,200-step models.
    data=torch.from_numpy(np.frombuffer(raw,dtype=np.uint8).copy())
    start=torch.randint(0, len(data)-compact.CONTEXT,(STEPS,train.BATCH,1),
                        generator=torch.Generator().manual_seed(seed))
    batches=data[start+torch.arange(compact.CONTEXT+1)].long()
    paths={"original":ref,"compact":OUT/f"{seed}-extended.obl","long":OUT/f"{seed}-long.ob"}
    elapsed={}
    for k in ("compact","long"):
        torch.manual_seed(seed)
        net=recurrent.ByteLSTM(64) if k=="compact" else compact.ByteLM(False)
        elapsed[k],scale=fit(net,batches,k=="compact")
        if k=="compact":
            checkpoint(net,scale,paths[k])
        else:
            compact.save(net,paths[k])
    sizes={k:v.stat().st_size for k,v in paths.items()}
    if sizes["compact"]*66>min(sizes["original"],sizes["long"]):
        raise ValueError("budget")
    locked={k:digest(v) for k,v in paths.items()}
    print("LOCKED",locked)
    excluded=raw+b"\\x00"+train.text("validation")
    windows=train.evaluation_windows("test",excluded,2560)
    test=windows[1536:]
    results={}
    scores={}
    for k,path in paths.items():
        model=(recurrent.load if k=="compact" else compact.load)(path)
        scores[k]=train.measure(model,test)
        results[k]=dict(bpb=float(scores[k][:,0].mean()),accuracy=float(scores[k][:,1].mean()*100),
                        bytes_s=train.throughput(model,test))
    comparisons={k:stats(scores["compact"],scores[k]) for k in ("original","long")}
    trial=dict(seed=seed, sizes=sizes, elapsed=elapsed, steps=STEPS, archived=archived, sha256=locked,
               results=results, comparisons=comparisons, predictions=65536, skipped_windows=1536,
               run=os.getenv("GITHUB_RUN_ID"),commit=os.getenv("GITHUB_SHA"),torch=torch.__version__)
    np.savez_compressed(OUT/f"{seed}.npz", **scores)
    (OUT/f"{seed}.json").write_text(json.dumps(trial,indent=2,allow_nan=False)+"\n")
    print("EXTENDED_RESULT",json.dumps(trial))
    lines=["## Same storage target with more training", "", "| Model | Steps | Bytes | Accuracy | BPB |",
           "|---|---:|---:|---:|---:|"]
    for k,d in results.items():
        lines.append(f'| {k} | {1200 if k=="original" else STEPS} | {sizes[k]} | {d["accuracy"]:.2f}% | {d["bpb"]:.3f} |')
    (OUT/f"{seed}.md").write_text("\n".join(lines)+"\n")


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("seed",type=int,choices=SEEDS)
    main(cli.parse_args().seed)
