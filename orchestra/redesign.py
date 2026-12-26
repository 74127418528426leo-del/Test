"""Paired generation-two trial. Reproduce the dense baseline on a fresh holdout."""
from copy import deepcopy
from pathlib import Path
import itertools
import json
import os

import numpy as np
import torch

import compact
import recurrent
from reference import digest
import train

OUT = Path("design-out")
TRIAL_SEEDS = (7, 29, 61)


def save_candidate(name, model, plan, seed, validation):
    path = OUT / f"{seed}-{name}.obl"
    recurrent.save(model, path, plan)
    restored = recurrent.load(path)
    val = train.measure(restored, validation)
    return {"file": path.name, "sha256": digest(path), "bytes": path.stat().st_size,
            "parameters": sum(p.numel() for p in model.parameters()),
            "plan": plan, "validation_bpb": float(val[:, 0].mean())}


@torch.no_grad()
def allocation(model, x, tight):
    """Test simultaneous bit choices directly on the training probe."""
    keys = [n for n, p in model.named_parameters() if p.ndim == 2]
    counts = [p.numel() for p in model.parameters() if p.ndim == 2]
    ref = model(x).log_softmax(-1)
    choices = []
    for b in itertools.product((2, 3) if tight else (3, 4, 5, 6), repeat=len(keys)):
        if tight and sum(b) != 7:
            continue
        if not tight and sum(n*j for n,j in zip(counts, b)) != sum(counts)*4:
            continue
        plan = dict(zip(keys, b))
        view = compact.quant_view(model, plan)
        p = torch.func.functional_call(model, view, (x,), strict=True).log_softmax(-1)
        loss = (ref.exp()*(ref-p)).sum(-1).mean().item()
        if not np.isfinite(loss):
            raise ValueError("nonfinite probe")
        choices.append((loss, plan))
    return min(choices, key=lambda e: e[0])[1]


def experiment(raw, validation, seed):
    torch.manual_seed(seed)
    batches = train.train_batches(raw, seed)
    first, finish = batches[:-train.FINISH], batches[-train.FINISH:]
    dense = compact.ByteLM(False)
    train.fit(dense, first, seed)
    train.fit(dense, finish, seed, train.STEPS-train.FINISH)
    path = OUT / f"{seed}-dense.ob"
    compact.save(dense, path)
    base = {"file": path.name, "sha256": digest(path), "bytes": path.stat().st_size,
            "parameters": sum(p.numel() for p in dense.parameters()),
            "validation_bpb": float(train.measure(compact.load(path), validation)[:, 0].mean())}
    records = {"dense": base}
    locks = {}
    for width, group in [(64, "tight"), (128, "medium")]:
        torch.manual_seed(seed)
        net = recurrent.ByteLSTM(width)
        # Reuse exactly the same minibatches. AdamW and gradient clipping match the control.
        train.fit(net, first, seed)
        plan = allocation(net, first[0, :, :-1], width == 64)
        teacher = deepcopy(net).requires_grad_(False)
        student = deepcopy(net)
        train.fit(net, finish, seed, train.STEPS-train.FINISH)
        train.fit(student, finish, seed, train.STEPS-train.FINISH, teacher, plan)
        for suffix, model, bits in [("_fp16", net, None), ("_ptq", net, plan), ("_qat", student, plan)]:
            k = group+suffix
            records[k] = save_candidate(k, model, bits, seed, validation)
        cap = base["bytes"] // 66 if width == 64 else 96_442
        candidates = [group+"_ptq", group+"_qat"]
        if max(records[k]["bytes"] for k in candidates) > cap:
            raise ValueError("candidate over ceiling")
        locks[group] = min(candidates, key=lambda n: records[n]["validation_bpb"])
    print("LOCKED", seed, locks, records["tight_qat"]["bytes"])
    return {"seed": seed, "selected": locks, "records": records}


def evaluate(trial, test):
    data = {}
    idx = np.random.default_rng(291).integers(len(test), size=(4000, len(test)))
    for name, r in trial["records"].items():
        loader = compact.load if name == "dense" else recurrent.load
        net = loader(OUT / r["file"])
        rows = train.measure(net, test)
        data[name] = rows
        r.update(test_bpb=float(rows[:, 0].mean()), byte_accuracy_pct=float(100*rows[:, 1].mean()),
                 fp32_teacher_forced_bytes_s=train.throughput(net, test),
                 size_ratio_dense=trial["records"]["dense"]["bytes"]/r["bytes"])
        diff = rows - data["dense"]
        r["delta_bpb_ci95"] = np.percentile(diff[idx, 0].mean(1), [2.5, 97.5]).tolist()
        r["accuracy_delta_pp_ci95"] = np.percentile(100*diff[idx, 1].mean(1), [2.5, 97.5]).tolist()
        r["passes_byte_screen"] = r["delta_bpb_ci95"][1] <= .03 and r["accuracy_delta_pp_ci95"][0] >= -1.
    (OUT/f"{trial['seed']}-windows.json").write_text(json.dumps({k: v.tolist() for k,v in data.items()}))
    print("DESIGN_RESULT", json.dumps(trial, allow_nan=False))


def main():
    OUT.mkdir(exist_ok=True)
    raw = train.text("train")
    val = train.evaluation_windows("validation", raw, 128)
    trials = [experiment(raw, val, seed) for seed in TRIAL_SEEDS]
    excluded = raw + b"\x00" + train.text("validation")
    # Same deterministic permutation as generation one, skip every previously evaluated row.
    all_test = train.evaluation_windows("test", excluded, 1536)
    test = all_test[512:]
    assert not set(map(tuple, test.tolist())) & set(map(tuple, all_test[:512].tolist()))
    for trial in trials:
        evaluate(trial, test)
    meta = dict(test_byte_predictions=int(len(test)*compact.CONTEXT), skipped_old_windows=512,
                train_predictions=train.BATCH*train.STEPS*compact.CONTEXT, dataset=train.DATA_REV,
                commit=os.getenv("GITHUB_SHA"), run=os.getenv("GITHUB_RUN_ID"), torch=torch.__version__)
    (OUT/"design.json").write_text(json.dumps(dict(trials=trials, **meta), indent=2)+"\n")
    print("DESIGN_ENV", json.dumps(meta))
    lines = ["## Compact architecture comparison", "",
             "Each design learned from the same byte stream. Lower bits per byte (BPB) is better.",
             "This is a ratio across designs, not compression of an unchanged neural network.", "",
             "| Seed | Architecture | Bytes | Ratio | Test BPB | Byte accuracy |",
             "|---:|---|---:|---:|---:|---:|"]
    for t in trials:
        for k in ["dense", t["selected"]["medium"], t["selected"]["tight"]]:
            r = t["records"][k]
            lines.append(f"| {t['seed']} | {k} | {r['bytes']:,} | {r['size_ratio_dense']:.2f}× | "
                         f"{r['test_bpb']:.4f} | {r['byte_accuracy_pct']:.2f}% |")
    (OUT/"design.md").write_text("\n".join(lines)+"\n")


if __name__ == "__main__":
    main()
