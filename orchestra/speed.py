"""Compare the same archive in packed and expanded modes, in fresh processes."""
from pathlib import Path
from time import perf_counter
import argparse
import json
import os
import platform
import resource
import subprocess
import sys
import tempfile

import numpy as np
from reference import digest

PROMPT = ("The mountain path turns north at the foot of the old bridge. "
          "A surveyor records the distance between the two landmarks. "
          "To draw a map, first choose a scale and then mark the starting point. "
          "The map shows a small river flowing under the bridge and into a lake. ")
N, REPS = 64, 3


def worker(method, path, folder):
    start = perf_counter()
    if method == "hf":
        import torch
        import bundle
        model, tok = bundle.load(path)
        ids = tok.encode(PROMPT*2, add_special_tokens=False).ids[:N]
        with torch.no_grad():
            z = model(torch.tensor([ids]), use_cache=False).logits[0].numpy()
        np.save(folder/"hf.npy", z)
        print(json.dumps({"method": method, "tokens": len(ids)}))
        return
    from runtime import Decoder
    net = Decoder(path, packed=(method == "packed"), limit=N)
    load_seconds = perf_counter()-start
    ids = net.tok.encode(PROMPT*2, add_special_tokens=False).ids[:N]
    if len(ids) != N:
        raise ValueError("too few tokens")
    net.step(ids[0])
    durations = []
    for repeat in range(REPS):
        net.pos = 0
        start = perf_counter()
        for token in ids:
            net.step(token)
        durations.append(perf_counter()-start)
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    net.pos = 0
    np.save(folder/(method+".npy"), np.stack([net.step(token) for token in ids]))
    print(json.dumps({"method": method, "load_seconds": load_seconds,
                      "weight_bytes": net.weight_bytes, "kv_bytes": net.cache.nbytes,
                      "median_tokens_s": float(N/np.median(durations)), "seconds": durations,
                      "peak_rss_kib_linux": peak}))


def check(a, b):
    if a.shape != b.shape or not np.isfinite(a).all() or not np.isfinite(b).all():
        raise ValueError("invalid logits")
    def logp(x):
        z = x.astype(np.float64)
        z -= z.max(-1, keepdims=True)
        return z-np.log(np.exp(z).sum(-1, keepdims=True))
    p, q = logp(a), logp(b)
    stats = {"max_logit_diff": float(np.abs(a-b).max()),
             "kl_nats": float((np.exp(p)*(p-q)).sum(-1).mean()),
             "matching_top1": int((a.argmax(-1) == b.argmax(-1)).sum())}
    print("agreement", stats)
    if stats["kl_nats"] > 1e-6 or stats["matching_top1"] < N-1:
        raise ValueError("decoder disagreement")
    return stats


def measure(root):
    source = json.loads((root/"report.json").read_text())
    chosen = source["selected"]
    records = []
    for variant in dict.fromkeys((chosen, "uniform8")):
        path = root / (variant+".oq")
        if digest(path) != source["artifacts_sha256"][variant]:
            raise ValueError("unexpected package")
        result = {"variant": variant, "archive_bytes": path.stat().st_size,
                  "sha256": digest(path), "matches_original": digest(path) == source.get("original_sha256", source["artifacts_sha256"])[variant]}
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            for mode in ("packed", "dense", "hf"):
                env = dict(os.environ, OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1")
                out = subprocess.check_output([sys.executable, __file__, str(path), "--worker", mode,
                                               "--temp", d], env=env, text=True)
                result[mode] = json.loads(out.strip().splitlines()[-1])
                print(variant, mode, result[mode])
            ref = np.load(tmp/"hf.npy")
            result["packed_check"] = check(ref, np.load(tmp/"packed.npy"))
            result["dense_check"] = check(ref, np.load(tmp/"dense.npy"))
        records.append(result)
    with open("/proc/cpuinfo") as f:
        cpu = next((line.split(":", 1)[1].strip() for line in f if line.startswith("model name")), "unknown")
    doc = {"records": records, "cpu": cpu, "numpy": np.__version__, "python": platform.python_version(),
           "tokens": N, "repeats": REPS, "source_run": source["run"], "run": os.getenv("GITHUB_RUN_ID"),
           "commit": os.getenv("GITHUB_SHA"), "limit": "Single CPU thread, fixed short stream, Linux"}
    Path("runtime.json").write_text(json.dumps(doc, indent=2)+"\n")
    print("RUNTIME_RESULT", json.dumps(doc))
    lines = ["## CPU decoder comparison", "", "Same weights in each pair. Single stream, one CPU thread.",
             "", "| Package | Reader | Weight MB | Peak RSS MiB | Tokens/s | Top-1 vs PyTorch |",
             "|---|---|---:|---:|---:|---:|"]
    for record in records:
        for mode in ["packed", "dense"]:
            v = record[mode]
            lines.append(f"| {record['variant']} | {mode} | {v['weight_bytes']/1e6:.2f} | "
                         f"{v['peak_rss_kib_linux']/1024:.2f} | {v['median_tokens_s']:.2f} | "
                         f"{record[mode+'_check']['matching_top1']}/{N} |")
    Path("runtime.md").write_text("\n".join(lines)+"\n")


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("path", type=Path)
    cli.add_argument("--worker", choices=["dense", "packed", "hf"])
    cli.add_argument("--temp", type=Path)
    args = cli.parse_args()
    if args.worker:
        worker(args.worker, args.path, args.temp)
    else:
        measure(args.path)
