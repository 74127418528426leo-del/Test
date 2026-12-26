"""Paired architecture trial with a fixed byte stream and a compression recovery arm."""
from copy import deepcopy
import json
import math
import os
from pathlib import Path
import subprocess
from time import perf_counter

import numpy as np
import torch
from torch.nn import functional as F

import codec
from compact import ByteLM, CONTEXT, load, quant_view, save
from corpus import DATA_REV, HASHES
from reference import digest

OUT = Path("compact-out")
SEEDS = (7, 29)
BATCH, STEPS, FINISH = 16, 1200, 180


def text(split):
    import pyarrow.parquet as pq
    dest = Path(".cache") / (split+".parquet")
    dest.parent.mkdir(exist_ok=True)
    if not dest.exists():
        url = (f"https://huggingface.co/datasets/Salesforce/wikitext/resolve/{DATA_REV}/"
               f"wikitext-2-raw-v1/{split}-00000-of-00001.parquet")
        subprocess.run(["curl", "-fsSL", "--proto", "=https", "--retry", "3",
                        "--max-time", "90", "-o", str(dest), url], check=True)
    if digest(dest) != HASHES[split]:
        raise ValueError("unexpected WikiText data")
    paragraphs = pq.read_table(dest)["text"].to_pylist()
    return "\n".join(p for p in paragraphs if p and len(p) >= 80).encode("utf8")


def evaluation_windows(split, excluded, count):
    raw = text(split)
    candidates = list(range(0, len(raw)-CONTEXT, CONTEXT+1))
    np.random.default_rng(592).shuffle(candidates)
    rows = []
    for j in candidates:
        row = raw[j:j+CONTEXT+1]
        if row in excluded or row in rows:
            continue
        rows.append(row)
        if len(rows) == count:
            return torch.tensor([list(row) for row in rows], dtype=torch.long)
    raise ValueError("insufficient independent evaluation windows")


def train_batches(raw, seed):
    data = torch.from_numpy(np.frombuffer(raw, dtype=np.uint8).copy())
    rng = torch.Generator().manual_seed(seed)
    start = torch.randint(0, len(data)-CONTEXT, (STEPS, BATCH, 1), generator=rng)
    return data[start+torch.arange(CONTEXT+1)].long()


def fit(model, batches, seed, offset=0, teacher=None, plan=None):
    optimizer = torch.optim.AdamW(model.parameters(), lr=0.003, weight_decay=0.05)
    started = perf_counter()
    model.train()
    for i, rows in enumerate(batches, start=offset):
        lr = .003*min(1., (i+1)/60)*(.1+.9*(1+math.cos(math.pi*i/STEPS))/2)
        optimizer.param_groups[0]["lr"] = lr
        x, y = rows[:, :-1], rows[:, 1:]
        optimizer.zero_grad(set_to_none=True)
        if plan is None:
            logits = model(x)
        else:
            logits = torch.func.functional_call(model, quant_view(model, plan), (x,), strict=True)
        ce = F.cross_entropy(logits.flatten(0, 1), y.flatten())
        loss = ce
        if teacher is not None:
            with torch.no_grad():
                target = teacher(x).softmax(-1)
            kl = F.kl_div(logits.log_softmax(-1), target, reduction="sum") / y.numel()
            loss = .6*ce+.4*kl
        if not torch.isfinite(loss):
            raise ValueError("nonfinite training loss")
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0, error_if_nonfinite=True)
        optimizer.step()
        if (i+1) % 300 == 0 or i == offset:
            print("seed", seed, "shared", model.shared, "QAT", plan is not None,
                  "step", i+1, "batch bits/byte", round(ce.item()/math.log(2), 4))
    model.eval()
    return perf_counter()-started


@torch.no_grad()
def measure(model, rows):
    per_window = []
    for batch in rows.split(32):
        p = model(batch[:, :-1])
        nll = F.cross_entropy(p.transpose(1, 2), batch[:, 1:], reduction="none")
        acc = (p.argmax(-1) == batch[:, 1:]).float()
        per_window.extend(torch.stack([nll.mean(1)/math.log(2), acc.mean(1)], 1).tolist())
    return np.array(per_window)


@torch.no_grad()
def allocate(model, rows):
    target = model(rows[:, :-1]).log_softmax(-1)
    counts, damage = {}, {}
    for name, p in model.named_parameters():
        if p.ndim != 2:
            continue
        counts[name] = p.numel()
        damage[name] = {}
        original = p.clone()
        try:
            for bits in (2, 3, 4, 5, 6, 8):
                p.copy_(torch.from_numpy(codec.decode(codec.encode(original.numpy(), bits), p.shape)))
                q = model(rows[:, :-1]).log_softmax(-1)
                kl = (target.exp()*(target-q)).sum(-1).mean().item()
                if not np.isfinite(kl):
                    raise ValueError("non-finite probe")
                damage[name][bits] = max(0., kl)
        finally:
            p.copy_(original)
    return codec.allocate(damage, counts, 4)


@torch.no_grad()
def throughput(model, rows):
    # Timed full-context forward passes include no packing or training.
    x = rows[:BATCH, :-1]
    model(x)
    ms = []
    for _ in range(21):
        start = perf_counter()
        model(x)
        ms.append(perf_counter()-start)
    return float(x.numel()/np.median(ms))


def experiment(seed, raw, validation):
    torch.manual_seed(seed)
    batches = train_batches(raw, seed)
    artifacts, times = {}, {}
    initial = ByteLM(False).state_dict()
    for shared, name in [(False, "dense"), (True, "shared")]:
        torch.manual_seed(seed)
        model = ByteLM(shared)
        model.load_state_dict({k: initial[k] for k in model.state_dict()})
        times[name] = fit(model, batches[:-FINISH], seed)
        if shared:
            plan = allocate(model, batches[0])
            teacher = deepcopy(model).requires_grad_(False)
            student = deepcopy(model)
        # Match optimizer reset, order of examples and learning rate in all finish arms.
        times[name] += fit(model, batches[-FINISH:], seed, STEPS-FINISH)
        artifacts[name] = model, None
    times["recovery_only"] = fit(student, batches[-FINISH:], seed, STEPS-FINISH, teacher, plan)
    artifacts["uniform"] = model, {k: 4 for k in plan}
    artifacts["adaptive"] = model, plan
    artifacts["recovered"] = student, plan
    records = {}
    for name, (net, bits) in artifacts.items():
        path = OUT/f"{seed}-{name}.ob"
        save(net, path, bits)
        copy = load(path)
        val = measure(copy, validation)
        if bits:
            with torch.no_grad():
                x = validation[:2, :-1]
                fake = torch.func.functional_call(net, quant_view(net, bits), (x,), strict=True)
                torch.testing.assert_close(fake, copy(x), atol=1e-5, rtol=1e-5)
        records[name] = {"file": path.name, "sha256": digest(path), "bytes": path.stat().st_size,
                         "parameters": sum(p.numel() for p in net.parameters()),
                         "validation_bpb": float(val[:, 0].mean())}
    if any(records[k]["bytes"] > records["uniform"]["bytes"] for k in ("adaptive", "recovered")):
        raise ValueError("compressed model exceeded its byte budget")
    choice = min(["uniform", "adaptive", "recovered"], key=lambda k: records[k]["validation_bpb"])
    print("LOCKED", seed, choice, plan, records[choice])
    return dict(seed=seed, records=records, plan=plan, selected=choice, training_seconds=times)


def audit(trial, test):
    windows = {}
    for name, record in trial["records"].items():
        model = load(OUT/record["file"])
        scores = measure(model, test)
        windows[name] = scores
        record["test_bpb"] = float(scores[:, 0].mean())
        record["byte_accuracy_pct"] = float(100*scores[:, 1].mean())
        record["fp32_teacher_forced_bytes_s"] = throughput(model, test)
    chosen = trial["selected"]
    trial["ratios_vs_dense"] = {
        name: trial["records"]["dense"]["bytes"]/record["bytes"]
        for name, record in trial["records"].items()}
    idx = np.random.default_rng(735).integers(len(test), size=(4000, len(test)))
    comparisons = {}
    for name, base in [("shared", "dense"), (chosen, "dense"), ("recovered", "adaptive"), (chosen, "uniform")]:
        diff = windows[name][:, 0] - windows[base][:, 0]
        comparisons[name+"_minus_"+base] = {
            "delta_bpb": float(diff.mean()),
            "paired_ci95": np.percentile(diff[idx].mean(1), [2.5, 97.5]).tolist()}
    trial["paired_comparisons"] = comparisons
    (OUT/f"{trial['seed']}-windows.json").write_text(json.dumps({k: v.tolist() for k,v in windows.items()}))


def main():
    OUT.mkdir(exist_ok=True)
    raw = text("train")
    val = evaluation_windows("validation", raw, 128)
    trials = [experiment(seed, raw, val) for seed in SEEDS]
    test = evaluation_windows("test", raw+b"\x00"+text("validation"), 512)
    for trial in trials:
        audit(trial, test)
        print("COMPACT_RESULT", json.dumps(trial, allow_nan=False))
    result = dict(trials=trials, unique_test_byte_predictions=len(test)*CONTEXT,
                  training_byte_predictions=BATCH*CONTEXT*STEPS, dataset_revision=DATA_REV,
                  run=os.getenv("GITHUB_RUN_ID"), commit=os.getenv("GITHUB_SHA"),
                  torch=torch.__version__, numpy=np.__version__)
    (OUT/"compact.json").write_text(json.dumps(result, indent=2, allow_nan=False)+"\n")
    print("COMPACT_ENV", json.dumps({k: v for k, v in result.items() if k != "trials"}))
    lines = ["## Byte model experiments", "", "Lower bits per byte (BPB) is better.",
             "", "|Seed|Variant|Parameters|File bytes|Test BPB|Byte accuracy|",
             "|---:|---|---:|---:|---:|---:|"]
    for trial in trials:
        for name, r in trial["records"].items():
            label = name + (" (selected)" if name == trial["selected"] else "")
            lines.append(f"|{trial['seed']}|{label}|{r['parameters']:,}|{r['bytes']:,}|"
                         f"{r['test_bpb']:.4f}|{r['byte_accuracy_pct']:.2f}%|")
    (OUT/"compact.md").write_text("\n".join(lines)+"\n")


if __name__ == "__main__":
    main()
