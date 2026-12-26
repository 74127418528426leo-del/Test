"""CPU pipeline. Search only on calibration, choose on validation, audit fixed models once."""
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import platform
import resource
from time import perf_counter

import numpy as np
import torch
import transformers

import bundle
import codec
import corpus
import questions
import reference
import stats

OUT = Path("out")
SOURCE = Path(".cache/smol")
CHOICES = (3, 4, 5, 6)
CANDIDATES = ("uniform4", "mixed4", "uniform4_repair", "mixed4_repair")
# Wider controls show whether retaining more information changes the conclusion.
CONTROLS = ("uniform3", "uniform6", "uniform8")
ARC_TOLERANCE_PP = 3.0


def save(name, data):
    (OUT / name).write_text(json.dumps(data, indent=2, sort_keys=True, allow_nan=False)+"\n")


def distributions(model, x):
    return model(x, use_cache=False).logits.log_softmax(-1)


def gram_matrices(model, x):
    """Observed input covariance proxy for reconstruction. Keep tied embeddings separate."""
    grams, hooks = {}, []

    def record(name):
        def hook(_, inp):
            a = inp[0].reshape(-1, inp[0].shape[-1])
            h = a.T @ a
            if name in grams:
                grams[name].add_(h)
            else:
                grams[name] = h
        return hook

    try:
        for name, layer in model.model.named_modules():
            if isinstance(layer, torch.nn.Linear):
                hooks.append(layer.register_forward_pre_hook(record("model."+name+".weight")))
        for batch in x.split(4):
            model.model(batch, use_cache=False)
    finally:
        for hook in hooks:
            hook.remove()
    if len(grams) != 7*model.config.num_hidden_layers:
        raise ValueError("unexpected projection count")
    return {k: v.numpy() for k, v in grams.items()}


def sensitivity(model, x):
    ref = distributions(model, x)
    prob = ref.exp()
    damage, counts = {}, {}
    start = perf_counter()
    for name, tensor in model.named_parameters():
        if tensor.ndim != 2:
            continue
        counts[name] = tensor.numel()
        damage[name] = {}
        original = tensor.clone()
        try:
            for bits in CHOICES:
                codes, scale = codec.quantize(original.numpy(), bits)
                tensor.copy_(torch.from_numpy(codec.restore(codes, scale, bits)))
                prediction = distributions(model, x)
                kl = (prob*(ref-prediction)).sum(-1).mean().item()
                if not np.isfinite(kl) or kl < -1e-5:
                    raise ValueError("KL computation")
                damage[name][bits] = max(0., kl)
        finally:
            tensor.copy_(original)
        if len(counts) % 20 == 0:
            print("scanned", len(counts), "matrices in", round(perf_counter()-start, 1), "seconds")
    if not torch.equal(ref, distributions(model, x)):
        raise ValueError("reference changed during probes")
    return damage, counts


def teacher(model, data):
    return [distributions(model, batch[:, :-1]).contiguous() for batch in data.split(2)]


def measure(model, data, target, is_original=False):
    rows, times = [], []
    for batch, p in zip(data.split(2), target, strict=True):
        t = perf_counter()
        q = p if is_original else distributions(model, batch[:, :-1])
        times.append(perf_counter()-t)
        y = batch[:, 1:]
        nll = -q.gather(-1, y.unsqueeze(-1)).squeeze(-1)
        guesses = q.argmax(-1)
        kl = (p.exp()*(p-q)).sum(-1)
        match = (guesses == p.argmax(-1))
        rows.extend(torch.stack([nll, guesses == y, kl, match], dim=-1).double().mean(1).tolist())
    return rows, float(np.median(times))


def reference_size():
    return sum((SOURCE / item).stat().st_size
               for item in ("config.json", "model.safetensors", "tokenizer.json"))


def stamp(x):
    return hashlib.sha256(x.tobytes()).hexdigest()


def run():
    start = perf_counter()
    OUT.mkdir(exist_ok=True)
    model, tok = reference.load(SOURCE)
    train = corpus.windows(tok, "train", 34)
    validation = corpus.windows(tok, "validation", 12)
    corpus.disjoint(train, validation)
    print("collecting projection inputs")
    grams = gram_matrices(model, torch.from_numpy(train[2:, :-1]))
    damage, counts = sensitivity(model, torch.from_numpy(train[:2, :64]))
    save("sensitivity.json", damage)
    plan = codec.allocate(damage, counts, 4)
    save("allocation.json", plan)
    print("mixed choices", Counter(plan.values()), "embedding", plan["model.embed_tokens.weight"])
    paths, sizes, timings = {}, {"reference": reference_size()}, {}
    # Every variant starts from the restored reference. No sequential requantization.
    for name in CANDIDATES + CONTROLS:
        bits = plan if name.startswith("mixed") else {k: int(name[7]) for k in counts}
        path = OUT / (name + ".oq")
        t = perf_counter()
        bundle.write(path, model, bits, grams if name.endswith("_repair") else {}, SOURCE)
        timings[name] = round(perf_counter()-t, 3)
        sizes[name], paths[name] = path.stat().st_size, path
        print("packed", name, sizes[name], "bytes in", timings[name], "s")
    if any(sizes[name] > sizes["uniform4"] for name in CANDIDATES):
        raise ValueError("exceeded matched byte budget")
    val_x = torch.from_numpy(validation)
    val_p = teacher(model, val_x)
    val, test_rows = {}, {}
    for name in CANDIDATES:
        bundle.apply(model, paths[name])
        val[name] = stats.summary(measure(model, val_x, val_p)[0])
    winner = stats.select(CANDIDATES, val, sizes, sizes["uniform4"])
    print("LOCKED before test", winner, val)
    save("selection.json", {"selected": winner, "validation": val, "sizes": sizes})
    del val_p, grams, model
    # Evaluation starts only after the artifact and the primary comparison are fixed.
    model, tok = reference.load(SOURCE)
    test = corpus.windows(tok, "test", 64)
    corpus.disjoint(train, validation, test)
    test_x = torch.from_numpy(test)
    arc = questions.questions(tok)
    ref_arc = questions.score(model, arc)
    test_p = teacher(model, test_x)
    test_rows["reference"], _ = measure(model, test_x, test_p, True)
    results = {"reference": stats.summary(test_rows["reference"])}
    results["reference"]["arc"] = questions.changes(arc[1], ref_arc, ref_arc)
    print("REFERENCE", results["reference"])
    answers = {"gold": arc[1].tolist(), "ids": arc[2], "reference": ref_arc.tolist()}
    for name in CANDIDATES + CONTROLS:
        bundle.apply(model, paths[name])
        rows, elapsed = measure(model, test_x, test_p)
        test_rows[name] = rows
        report = stats.compare(test_rows["reference"], rows)
        guesses = questions.score(model, arc)
        answers[name] = guesses.tolist()
        report["arc"] = questions.changes(arc[1], ref_arc, guesses)
        report["text_pass"] = stats.passes(report)
        report["screen_pass"] = (report["text_pass"] and
                                 report["arc"]["paired_ci95_pp"][0] >= -ARC_TOLERANCE_PP)
        report["median_fp32_batch_seconds"] = elapsed
        results[name] = report
        print("AUDIT", name, json.dumps(report))
    # Full reconstruction from package, without fetching the source checkpoint.
    standalone, stand_tok = bundle.load(paths[winner])
    bundle.apply(model, paths[winner])
    sample = test_x[:1, :32]
    if not torch.equal(distributions(standalone, sample), distributions(model, sample)):
        raise ValueError("independent archive reload differs")
    if tok.encode("A quiet morning").ids != stand_tok.encode("A quiet morning").ids:
        raise ValueError("tokenizer round-trip differs")
    hashes = {k: reference.digest(v) for k, v in paths.items()}
    summary = {
        "revision": reference.REV, "model": reference.MODEL, "weights_sha256": reference.SHA256,
        "benchmark_commit": os.getenv("GITHUB_SHA"), "run": os.getenv("GITHUB_RUN_ID"),
        "parameters": sum(p.numel() for p in model.parameters()), "sizes": sizes,
        "matrix_count": len(counts), "matrix_bits": dict(Counter(plan.values())),
        "validation": val, "selected": winner, "results": results, "artifacts_sha256": hashes,
        "selected_vs_uniform4": stats.compare(test_rows["uniform4"], test_rows[winner]),
        "selected_vs_uniform4_repair": stats.compare(test_rows["uniform4_repair"], test_rows[winner]),
        "screen": {"ppl_pct_upper": stats.PPL_LIMIT, "accuracy_pp_lower": -stats.ACCURACY_LIMIT,
                   "agreement_pct_min": stats.AGREEMENT_FLOOR, "arc_pp_lower": -ARC_TOLERANCE_PP},
        "test_tokens": int(test.size-len(test)), "train_sha": stamp(train),
        "validation_sha": stamp(validation), "test_sha": stamp(test),
        "wikitext_revision": corpus.DATA_REV, "arc_revision": questions.REV,
        "elapsed_seconds": round(perf_counter()-start, 2), "pack_seconds": timings,
        "max_pipeline_rss_kib_linux": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        "python": platform.python_version(), "numpy": np.__version__, "torch": torch.__version__,
        "transformers": transformers.__version__, "threads": torch.get_num_threads(),
        "verified_standalone_reload": True}
    save("report.json", summary)
    save("windows.json", test_rows)
    save("arc.json", answers)
    print("ORCHESTRA_RESULT", json.dumps(summary, allow_nan=False))
    print("ORCHESTRA_PLAN", json.dumps(plan))
    keep = {winner, "uniform8"} | {k for k in CONTROLS if results[k]["screen_pass"]}
    for name, path in paths.items():
        if name not in keep:
            path.unlink()
    lines = ["## Orchestra · CPU compression", "",
             f"Validation selected **{winner}**. Measured on {summary['test_tokens']:,} held-out predictions.",
             "", "| Model | Bundle MB | Perplexity ↓ | KL ↓ | Top-1 agreement | ARC correct | Screen |",
             "|---|---:|---:|---:|---:|---:|---|"]
    for name, item in results.items():
        status = ("Pass" if item.get("screen_pass") else "Hold") if name != "reference" else "Reference"
        lines.append(f"| {name} | {sizes[name]/1e6:.3f} | {item['ppl']:.3f} | {item['kl_nats']:.5f} | "
                     f"{item['agreement_pct']:.2f}% | {item['arc']['correct']}/{item['arc']['n']} | {status} |")
    lines += ["", "Storage experiment. Weights expand to FP32 at load. No release or general capability certification."]
    (OUT / "report.md").write_text("\n".join(lines)+"\n")


if __name__ == "__main__":
    with torch.no_grad():
        run()
