"""A follow-up with precision reserved for sensitive matrices and new test examples."""
from collections import Counter
import json
import os
from pathlib import Path

import numpy as np
import torch

import benchmark
import bundle
import codec
import corpus
import questions
import reference
import stats

DEST = Path("guard-out")
ARCHIVE = Path(__file__).with_name("evidence")


def precision_plan(profile, counts, budget):
    # The 8-bit loss is a ranking estimate. Every candidate is subsequently
    # evaluated as a whole, after disk serialization. Do not assume monotonicity.
    estimate = {k: {4: d["4"], 5: d["5"], 6: d["6"], 8: d["6"]/16}
                for k, d in profile.items()}
    return codec.allocate(estimate, counts, budget)


def save(name, obj):
    (DEST/name).write_text(json.dumps(obj, sort_keys=True, allow_nan=False, indent=2)+"\n")


@torch.no_grad()
def main():
    DEST.mkdir(exist_ok=True)
    net, tok = reference.load(benchmark.SOURCE)
    original = json.loads((ARCHIVE/"report.json").read_text())
    if original["weights_sha256"] != reference.SHA256:
        raise ValueError("wrong source")
    x = corpus.windows(tok, "train", 34)
    if benchmark.stamp(x) != original["train_sha"]:
        raise ValueError("calibration drift")
    dev = corpus.windows(tok, "validation", 24)[12:]
    dev_x = torch.from_numpy(dev)
    dev_p = benchmark.teacher(net, dev_x)
    counts = {k: w.numel() for k, w in net.named_parameters() if w.ndim == 2}
    profile = json.loads((ARCHIVE/"sensitivity.json").read_text())
    # Changing the 6-bit search space was motivated by the initial audit.
    # The original test data do not enter this follow-up score.
    variants = {"uniform6": {k: 6 for k in counts}, "uniform8": {k: 8 for k in counts}}
    for cap in (6, 7):
        plan = precision_plan(profile, counts, cap)
        variants[f"mixed{cap}"] = plan
        variants[f"mixed{cap}_repair"] = plan
        print("profile", cap, Counter(plan.values()))
    sizes, paths = {"reference": benchmark.reference_size()}, {}
    grams = benchmark.gram_matrices(net, torch.from_numpy(x[2:, :-1]))
    for name, plan in variants.items():
        path = DEST / (name+".oq")
        bundle.write(path, net, plan, grams if name.endswith("_repair") else {}, benchmark.SOURCE)
        sizes[name] = path.stat().st_size
        paths[name] = path
        print("serialized", name, sizes[name])
    del grams
    validation = {}
    for name, path in paths.items():
        bundle.apply(net, path)
        valrows = benchmark.measure(net, dev_x, dev_p)[0]
        validation[name] = stats.summary(valrows)
    tested = ["uniform6", "uniform8"]
    for cap in (6, 7):
        budget = sizes["uniform6"]+(cap-6)*sum(counts.values())//8
        candidates = [f"mixed{cap}", f"mixed{cap}_repair"]
        if any(sizes[k] != budget for k in candidates):
            raise ValueError("matched byte budget failed")
        tested.append(stats.select(candidates, validation, sizes, budget))
    print("LOCKED", tested, validation)
    save("locked.json", {"tested": tested, "validation": validation})
    save("plans.json", {k: variants[k] for k in tested})
    del dev_p, net
    net, tok = reference.load(benchmark.SOURCE)
    raw = corpus.windows(tok, "test", 128)
    if benchmark.stamp(raw[:64]) != original["test_sha"]:
        raise ValueError("wrong earlier windows")
    corpus.disjoint(x, dev, raw)
    test = torch.from_numpy(raw[64:])
    # Original question sampler sorts by length after sampling. Use row indices
    # to retain only newly drawn questions before re-batching.
    all_q, all_gold, ids = questions.questions(tok, 384)
    prior = json.loads((ARCHIVE/"arc.json").read_text())["ids"]
    if ids[:192] != prior or set(prior).intersection(ids[192:]):
        raise ValueError("question overlap or changed order")
    q = ([(i-192, j, seq, first) for i,j,seq,first in all_q if i >= 192], all_gold[192:], ids[192:])
    gold = q[1]
    ref = questions.score(net, q)
    teacher = benchmark.teacher(net, test)
    baseline = benchmark.measure(net, test, teacher, True)[0]
    results = {"reference": {**stats.summary(baseline), "arc": questions.changes(gold, ref, ref)}}
    answers = {"reference": ref.tolist(), "gold": gold.tolist(), "ids": q[2]}
    windows = {"reference": baseline}
    for name in tested:
        bundle.apply(net, paths[name])
        rows, _ = benchmark.measure(net, test, teacher)
        guesses = questions.score(net, q)
        report = stats.compare(baseline, rows)
        report["arc"] = questions.changes(gold, ref, guesses)
        report["screen_pass"] = stats.passes(report) and report["arc"]["paired_ci95_pp"][0] >= -3.
        results[name] = report
        windows[name], answers[name] = rows, guesses.tolist()
        print("verified", name, report)
    save("guard-windows.json", windows)
    save("guard-arc.json", answers)
    hashes = {name: reference.digest(paths[name]) for name in tested}
    result = dict(run=os.getenv("GITHUB_RUN_ID"), commit=os.getenv("GITHUB_SHA"),
                  original_run=original["run"], results=results, bytes=sizes, sha256=hashes,
                  test_sha=benchmark.stamp(raw[64:]), validation_sha=benchmark.stamp(dev),
                  exclusions=dict(windows=64, arc=192), tested=tested, validation=validation,
                  same_budget=stats.compare(windows["uniform6"], windows[tested[2]]))
    save("guard.json", result)
    print("GUARD_RESULT", json.dumps(result, allow_nan=False))
    # Keep the two preselected experiments in the archive, even if a check failed.
    for name, path in paths.items():
        if name not in tested[2:]:
            path.unlink()
    lines = ["## Precision protection on a fresh split", "",
             "8,192 new test tokens and 192 new ARC-Easy questions. Lower perplexity is better.", "",
             "| Version | MB | Perplexity | Agreement | ARC | Screen |", "|---|---:|---:|---:|---:|---|"]
    for k,r in results.items():
        status = ("Pass" if r.get("screen_pass") else "Hold") if k != "reference" else "Baseline"
        lines.append(f"|{k}|{sizes[k]/1e6:.2f}|{r['ppl']:.3f}|{r['agreement_pct']:.2f}%|"
                     f"{r['arc']['correct']}/192|{status}|")
    (DEST/"guard.md").write_text("\n".join(lines)+"\n")


if __name__ == "__main__":
    main()
