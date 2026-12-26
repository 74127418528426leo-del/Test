"""Lock physical archives first. Then compare predictions on a third, disjoint sample."""
from pathlib import Path
from tempfile import TemporaryDirectory
import filecmp
import hashlib
import json
import os
import subprocess
import sys
import zlib

import numpy as np
import torch

import benchmark
import corpus
import progressive as pg
import questions
import reference
import stats

EVIDENCE = Path(__file__).resolve().parent / "evidence"
OUT = Path("exact-out")


def write(name, obj):
    (OUT/name).write_text(json.dumps(obj, indent=2, sort_keys=True, allow_nan=False)+"\n")


def load(path):
    from tokenizers import Tokenizer
    from transformers import LlamaForCausalLM
    return (LlamaForCausalLM.from_pretrained(str(path),local_files_only=True,use_safetensors=True,
            dtype=torch.float32,attn_implementation="eager").eval().requires_grad_(False),
            Tokenizer.from_file(str(path / "tokenizer.json")))


def new_sample(tok):
    x = corpus.windows(tok, "test", 192)
    corpus.disjoint(x)
    items, gold, ids = questions.questions(tok, 576)
    for i, stem in enumerate(("", "guard-")):
        doc = json.loads((EVIDENCE/(stem+"arc.json")).read_text())
        if doc["ids"] != ids[i*192:(i+1)*192]:
            raise ValueError("question order changed")
        name = "guard.json" if stem else "report.json"
        if benchmark.stamp(x[i*64:(i+1)*64]) != json.loads((EVIDENCE/name).read_text())["test_sha"]:
            raise ValueError("window sequence changed")
    if len(set(ids)) != 576:
        raise ValueError("duplicate question")
    return torch.from_numpy(x[128:]), ([(i-384,j,s,p) for i,j,s,p in items if i>=384],
                                       gold[384:],ids[384:])


def file_bytes(path):
    return sum((path/k).stat().st_size for k in pg.FILES)


def deflated(source):
    enc = zlib.compressobj(level=6)
    size = 0
    for filename in pg.FILES:
        with (source/filename).open("rb") as f:
            for block in iter(lambda: f.read(2**20), b""):
                size += len(enc.compress(block))
    return size+len(enc.flush())


@torch.no_grad()
def main():
    OUT.mkdir(exist_ok=True)
    full = OUT / "SmolLM2-135M-progressive.zip"
    if full.exists():
        raise FileExistsError("move previous exact-out before running again")
    with TemporaryDirectory() as td:
        root = Path(td)
        src = reference.download(root/"source")
        pg.pack(src, full)
        packages = {"exact":full}
        sizes = {"reference":file_bytes(src)}
        for stage in ("base", "fine"):
            packages[stage] = root/(stage+".zip")
            pg.subset(full, packages[stage], stage)
        sizes.update({k:v.stat().st_size for k,v in packages.items()})
        checksums = {k:reference.digest(p) for k,p in packages.items()}
        print("LOCKED",sizes,checksums)
        # Standalone decoder subprocess has an empty working directory and no network needs.
        # It takes only the archive and a fresh destination. Source files leave disk first.
        originals = {k: reference.digest(src/k) for k in pg.FILES}
        control = deflated(src)
        net,tok = load(src)
        for key in pg.FILES:
            (src/key).unlink()
        src.rmdir()
        for stage in pg.STAGES:
            dst = root/stage
            subprocess.run([sys.executable, str(Path(pg.__file__).resolve()), "restore",
                            str(packages[stage].absolute()), str(dst.absolute()), "--level",stage],
                           cwd=root,check=True)
            print("restored",stage,reference.digest(dst/pg.WEIGHTS))
        decoded = {k:reference.digest(root/"exact"/k) for k in pg.FILES}
        if decoded != originals:
            raise ValueError("byte identity")
        xx, arc = new_sample(tok)
        ref = questions.score(net,arc)
        probs = benchmark.teacher(net,xx)
        rows = {"reference": benchmark.measure(net,xx,probs,True)[0]}
        truth = {"gold":arc[1].tolist(),"ids":arc[2],"reference":ref.tolist()}
        results = {"reference":{**stats.summary(rows["reference"]),
                               "arc":questions.changes(arc[1],ref,ref)}}
        identical = 0
        count = sum(p.numel() for p in net.parameters())
        for stage in ("exact","base","fine"):
            candidate, tokenizer = load(root/stage)
            if stage == "exact":
                pairs = zip(net.named_parameters(),candidate.named_parameters(),strict=True)
                for (k,x),(j,y) in pairs:
                    if k != j or not torch.equal(x,y):
                        raise ValueError("decoded weights changed")
                    identical += x.numel()
                if tokenizer.encode("The forest").ids != tok.encode("The forest").ids:
                    raise ValueError("tokenizer changed")
                for batch, baseline in zip(xx.split(2),probs,strict=True):
                    lp = benchmark.distributions(candidate,batch[:,:-1])
                    if not torch.equal(lp,baseline):
                        raise ValueError("next-token log probabilities changed")
            row = benchmark.measure(candidate,xx,probs)[0]
            guess = questions.score(candidate,arc)
            rows[stage], truth[stage] = row, guess.tolist()
            res = stats.compare(rows["reference"], row)
            res["arc"] = questions.changes(arc[1],ref,guess)
            res["screen_pass"] = stats.passes(res) and res["arc"]["paired_ci95_pp"][0]>=-3.
            if stage=="exact" and (res["agreement_pct"]!=100 or res["arc"]["switches"]!=0):
                raise ValueError("prediction mismatch")
            results[stage]=res
            print(stage, res)
            del candidate
        data = dict(run=os.getenv("GITHUB_RUN_ID"), commit=os.getenv("GITHUB_SHA"),
                 bytes=sizes, deflate_bytes=control, archive_sha256=checksums, source=originals,
                 restored=decoded, parameters=count, matching_parameters=identical,
                 matching_log_probabilities=int(sum(t.numel() for t in probs)),
                 test_sha=benchmark.stamp(xx.numpy()), test_tokens=8192, results=results)
        write("exact.json", data)
        write("exact-arc.json", truth)
        write("exact-windows.json", rows)
        print("PROGRESSIVE_RESULT",json.dumps(data))
        lines = ["## Progressive restoration", "",
                 f"{identical:,} of {count:,} parameters match. All three source files match byte for byte.",
                 "", "| Package | MB | Top choice agreement | Perplexity | Correct / 192 | Changed answers |",
                 "|---|---:|---:|---:|---:|---:|"]
        for k in ("reference", *pg.STAGES):
            v=results[k]
            lines.append(f'|{k}|{sizes[k]/1e6:.2f}|{v["agreement_pct"]:.3f}%|{v["ppl"]:.3f}|'
                         f'{v["arc"]["correct"]}|{v["arc"]["switches"]}|')
        (OUT/"exact.md").write_text("\n".join(lines)+"\n")


if __name__=="__main__":
    main()
