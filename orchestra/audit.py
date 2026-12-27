"""Check receipts without downloading the model or running training."""
import argparse
import json
import math
from pathlib import Path

import numpy as np

import codec
import questions
import stats
from runtime import inventory
from reference import digest


def read(folder, name):
    return json.loads((folder/name).read_text())


def check(condition, key):
    if not condition:
        raise ValueError("evidence failed: "+key)


def equivalent(a, b, path=""):
    if isinstance(b, dict):
        for k, v in b.items():
            equivalent(a[k], v, path+"/"+k)
    elif isinstance(b, list):
        check(len(a) == len(b), path)
        for k, pair in enumerate(zip(a, b)):
            equivalent(*pair, path+"/"+str(k))
    elif isinstance(b, float):
        check(math.isfinite(a) and math.isclose(a, b, rel_tol=1e-7, abs_tol=1e-8), path)
    else:
        check(a == b, path)


def check_compression(folder):
    report = read(folder, "report.json")
    plan = read(folder, "allocation.json")
    damage = {k: {int(b): v for b, v in row.items()}
              for k, row in read(folder, "sensitivity.json").items()}
    counts = {k: math.prod(s) for k, s in inventory().items() if len(s) == 2}
    check(len(counts) == 211 and codec.allocate(damage, counts, 4) == plan, "allocation")
    check(len({report[k+"_sha"] for k in ("train", "validation", "test")}) == 3, "split hashes")
    check(report["verified_standalone_reload"] is True, "package round trip")
    sizes = report["sizes"]
    delta = sum((plan[k]-4)*n//8 for k, n in counts.items())
    check(delta <= 0 and sizes["mixed4"]-sizes["uniform4"] == delta, "size delta")
    keys = ("mixed4", "uniform4", "mixed4_repair", "uniform4_repair")
    check(all(sizes[k] <= sizes["uniform4"] for k in keys), "size limit")
    check(stats.select(keys, report["validation"], sizes, sizes["uniform4"]) == report["selected"],
          "selection from validation")
    texts = read(folder, "windows.json")
    answers = read(folder, "arc.json")
    ref = np.asarray(answers["reference"])
    check(len(answers["gold"]) == len(set(answers["ids"])) == 192, "question sample")
    check(len(texts["reference"])*128 == report["test_tokens"], "held-out sample")
    for name, r in report["results"].items():
        expected = stats.compare(texts["reference"], texts[name]) if name != "reference" else stats.summary(texts[name])
        equivalent(r, expected, name)
        equivalent(r["arc"], questions.changes(np.asarray(answers["gold"]), ref, np.asarray(answers[name])), name)
        if name != "reference":
            check(stats.passes(expected) == r["text_pass"], "text screen")
            check((r["text_pass"] and r["arc"]["paired_ci95_pp"][0] >= -3.) == r["screen_pass"], "question screen")
    for n in ("uniform4", "uniform4_repair"):
        equivalent(report["selected_vs_"+n], stats.compare(texts[n], texts[report["selected"]]), n)
    print("Matrix allocation, stored sizes, paired metrics and decision verified.")
    for name, r in report["results"].items():
        state = "Reference" if name == "reference" else ("Pass" if r["screen_pass"] else "Hold")
        print(f"{name:18s} {sizes[name]/1e6:8.3f} MB  ppl {r['ppl']:.3f}  "
              f"KL {r['kl_nats']:.5f}  ARC {r['arc']['correct']}/192  {state}")
    return report


def check_design(folder):
    report = read(folder, "design.json")
    dense, tight, medium = [], [], []
    check(report["test_byte_predictions"] == 65536 and report["skipped_old_windows"] == 512, "new windows")
    check([t["seed"] for t in report["trials"]] == [7, 29, 61], "training seeds")
    scores = folder/"design-windows.npz"
    if scores.exists():
        with np.load(scores, allow_pickle=False) as data:
            values = {k: data[k].astype(float) for k in data.files}
    else:
        values = {f"{trial['seed']}_{k}": np.array(v, dtype=float)
                  for trial in report["trials"] for k,v in read(folder, f"{trial['seed']}-windows.json").items()}
    idx = np.random.default_rng(291).integers(1024, size=(4000, 1024))
    for t in report["trials"]:
        records = t["records"]
        base = values[f"{t['seed']}_dense"]
        for k,r in records.items():
            x = values[f"{t['seed']}_{k}"]
            check(x.shape == (1024, 2), "window shape")
            equivalent(r["test_bpb"], float(x[:, 0].mean()), k+" BPB")
            equivalent(r["byte_accuracy_pct"], float(100*x[:, 1].mean()), k+" accuracy")
            diff = x-base
            for col, key, mul in ((0, "delta_bpb_ci95", 1), (1, "accuracy_delta_pp_ci95", 100)):
                expected = np.percentile(mul*diff[idx, col].mean(1), [2.5, 97.5]).tolist()
                equivalent(r[key], expected, key)
    if scores.exists():
        for group in ("medium", "tight"):
            best = min((t["records"][t["selected"][group]] for t in report["trials"]),
                       key=lambda r: r["validation_bpb"])
            check(digest(folder.parent/"examples"/best["file"]) == best["sha256"], "saved weights")
    for t in report["trials"]:
        records = t["records"]
        dense.append(records["dense"])
        for group, target in [("tight", tight), ("medium", medium)]:
            key = min([group+"_ptq", group+"_qat"], key=lambda k: records[k]["validation_bpb"])
            check(t["selected"][group] == key, "locked validation choice")
            chosen = records[key]
            check(chosen["bytes"] <= (dense[-1]["bytes"]//66 if group == "tight" else 96442), "byte limit")
            equivalent(chosen["size_ratio_dense"], dense[-1]["bytes"]/chosen["bytes"], "actual size ratio")
            check(chosen["passes_byte_screen"] == (chosen["delta_bpb_ci95"][1] <= .03 and
                  chosen["accuracy_delta_pp_ci95"][0] >= -1.), "byte task screen")
            target.append(chosen)
    for name, rows in [("dense", dense), ("medium", medium), ("tight", tight)]:
        print(f"{name:18s} {rows[0]['bytes']:8d} B   "
              f"mean BPB {np.mean([r['test_bpb'] for r in rows]):.4f}   "
              f"mean byte accuracy {np.mean([r['byte_accuracy_pct'] for r in rows]):.2f}%")
    return report


def check_runtime(folder, report):
    result = read(folder, "runtime.json")
    for item in result["records"]:
        k = item["variant"]
        check(item["archive_bytes"] == report["sizes"][k], "runtime archive size")
        check((item["sha256"] == report["artifacts_sha256"][k]) == item["matches_original"], "hash comparison")
        for mode in ("dense", "packed"):
            r = item[mode]
            equivalent(r["median_tokens_s"], float(result["tokens"]/np.median(r["seconds"])), k+" speed")
            comp = item[mode+"_check"]
            check(comp["matching_top1"] >= result["tokens"]-1 and comp["kl_nats"] <= 1e-6, "logits")
        print(f"{k:18s} packed {item['packed']['median_tokens_s']:.2f} tokens/s, "
              f"expanded {item['dense']['median_tokens_s']:.2f} tokens/s")


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--fresh", action="store_true")
    opt = cli.parse_args()
    directory = Path(__file__).with_name("evidence")
    result = check_compression(Path("out") if opt.fresh else directory)
    check_design(Path("design-out") if opt.fresh else directory)
    check_runtime(Path(".") if opt.fresh else directory, result)
