"""Audit lossless experiments and paired training results without fetching models."""
from pathlib import Path
import statistics
import copy

import numpy as np
from audit import check, read, equivalent
from reference import digest
from progressive import EXPECTED
import questions
import stats

HOME=Path(__file__).resolve().parent
E=HOME/"evidence"


def recovery():
    doc=read(E,"exact.json")
    check(doc["source"]==doc["restored"]==EXPECTED,"source identity")
    check(doc["matching_parameters"]==doc["parameters"]==134515008,"all weights")
    check(doc["matching_log_probabilities"]==doc["test_tokens"]*49152,"full vocabulary")
    rows=read(E,"exact-windows.json")
    q=read(E,"exact-arc.json")
    check(len(set(q["ids"]))==192 and len(rows["reference"])==64,"sample sizes")
    for stem in ("","guard-"):
        check(set(q["ids"]).isdisjoint(read(E,stem+"arc.json")["ids"]),"distinct question sample")
    check(q["reference"]==q["exact"] and rows["reference"]==rows["exact"],"identical predictions")
    for k,r in doc["results"].items():
        result=stats.summary(rows[k]) if k=="reference" else stats.compare(rows["reference"],rows[k])
        equivalent(r,result,k)
        marks=questions.changes(*(np.asarray(q[key]) for key in ("gold","reference",k)))
        equivalent(r["arc"],marks,k)
        if k!="reference":
            check(r["screen_pass"]==(stats.passes(result) and marks["paired_ci95_pp"][0]>=-3.),k)
    res=read(E,"resident.json")
    check(res["logits_equal"]==res["logits"]==64*49152 and res["generated_equal"]==16,"CPU reader")
    for key in ("standard","resident"):
        item=res[key]
        equivalent(item["median_tokens_s"],64/statistics.median(item["seconds"]),key)
    print("Recovered source bytes, full-vocabulary equality and all ARC decisions verified.")


def extended():
    for i,seed in enumerate((7,29,61)):
        doc=read(E/"extended",str(seed)+".json")
        old=read(E,"design.json")["trials"][i]
        check(doc["seed"]==seed==old["seed"] and doc["archived"],"control identity")
        check(doc["sha256"]["original"]==old["records"]["dense"]["sha256"],"original bytes")
        check(doc["steps"]==7200 and doc["predictions"]==65536 and doc["skipped_windows"]==1536,"training")
        binary=HOME/"examples"/f"{seed}-extended.obl"
        check(binary.stat().st_size==doc["sizes"]["compact"] and
              digest(binary)==doc["sha256"]["compact"],"saved weights")
        check(binary.stat().st_size*66<=min(doc["sizes"]["original"],doc["sizes"]["long"]),"target")
        with np.load(E/"extended"/f"{seed}.npz",allow_pickle=False) as z:
            rows={k:z[k] for k in ("original","compact","long")}
        idx=np.random.default_rng(291).integers(1024,size=(4000,1024))
        for key,row in rows.items():
            check(row.shape==(1024,2),"windows")
            equivalent(doc["results"][key]["accuracy"],100*float(row[:,1].mean()),key)
            equivalent(doc["results"][key]["bpb"],float(row[:,0].mean()),key)
            if key=="compact":
                continue
            delta=rows["compact"]-row
            a=np.percentile(delta[idx,0].mean(1),[2.5,97.5]).tolist()
            b=np.percentile(100*delta[idx,1].mean(1),[2.5,97.5]).tolist()
            equivalent(doc["comparisons"][key],dict(bpb_delta_ci=a,accuracy_delta_pp_ci=b,
                                                    passed=a[1]<=.03 and b[0]>=-1.),key)
    print("Three 16,697-byte checkpoints and their comparisons to both controls verified.")


def direct(folder=E,name="direct.json"):
    from direct_bench import gates, SAMPLES, N, REPS
    doc=read(folder,name)
    ref=doc["original"]
    check(doc["tokens"]==N and doc["repeats"]==REPS and ref["threads"]==1,"runtime settings")
    check(len(ref["samples"])==len(SAMPLES),"prompt count")
    check(doc["sizes"]["original"]==271165812,"reference size")
    for fmt in ("compact","fast"):
        check(doc["restored"][fmt]==EXPECTED and doc["verified"][fmt],"restored source")
        check(len(doc["hashes"][fmt])==64,"archive hash")
    if "converted" in doc["results"]:
        check(doc["corruption_rejected"] and len(set(doc["prompt_check"].values()))==1,"public reader")
    def rate(r):
        times=[t for s in r["samples"] for t in s["seconds"]]
        check(len(times)==REPS*len(SAMPLES) and min(times)>0,"timings")
        return N/statistics.median(times)
    equivalent(ref["tokens_s"],rate(ref),"PyTorch rates")
    native=[s["scores_sha"] for s in doc["results"]["dense"]["samples"]]
    for k,r in doc["results"].items():
        equivalent(r["tokens_s"],rate(r),k)
        check(r["peak_kib"]==max(s["peak_kib"] for s in r["samples"]),k)
        check(r["same_scores_native"] and native==[s["scores_sha"] for s in r["samples"]],k)
        for s,t in zip(r["samples"],ref["samples"],strict=True):
            for a,b,name,count in [("ids","top","matches",N),("greedy","greedy","greedy_matches",16)]:
                check(len(s[a])==len(t[b])==count,k)
                check(s[name]==sum(x==y for x,y in zip(s[a],t[b],strict=True)),k)
        for field in ("matches","greedy_matches","exact_torch_scores"):
            check(r[field]==sum(s[field] for s in r["samples"]),k)
        print(f'{k}: {r["tokens_s"]:.2f} tokens/s, {r["peak_kib"]/1024:.2f} MiB peak, '
              f'{r["matches"]}/256 top choices, {r["greedy_matches"]}/64 generated tokens.')
    recomputed=copy.deepcopy(doc["results"])
    gates(doc,recomputed)
    equivalent(doc["results"],recomputed,"joint target checks")
    return [k for k,r in recomputed.items() if r["pass_all"]]


if __name__=="__main__":
    recovery()
    extended()
    print("Direct comparison on first host")
    direct(name="direct-first.json")
    print("Direct comparison on follow-up host")
    print("Configurations meeting every target:",direct())
