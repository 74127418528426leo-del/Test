"""Choose by validation, then report paired window uncertainty on the untouched split."""
import numpy as np

PPL_LIMIT = 3.0
ACCURACY_LIMIT = 1.0
AGREEMENT_FLOOR = 90.0


def summary(arr):
    # Columns are mean negative log likelihood, top-1 accuracy, KL and top-1 agreement.
    a = np.asarray(arr, dtype=np.float64)
    if a.ndim != 2 or a.shape[1] != 4 or not len(a) or not np.isfinite(a).all():
        raise ValueError("invalid metric table")
    nll, acc, kl, match = a.mean(axis=0)
    return dict(ppl=float(np.exp(nll)), accuracy_pct=float(100*acc),
                kl_nats=float(kl), agreement_pct=float(100*match))


def compare(base, candidate, draws=4000, seed=903):
    a, b = np.asarray(base, dtype=np.float64), np.asarray(candidate, dtype=np.float64)
    if a.shape != b.shape or len(a) < 2:
        raise ValueError("paired rows required")
    result = summary(b)
    summary(a)
    delta = b-a
    idx = np.random.default_rng(seed).integers(len(a), size=(draws, len(a)))
    means = delta[idx].mean(axis=1)
    metrics = {"ppl_change_pct": 100*np.expm1(means[:, 0]), "accuracy_change_pp": 100*means[:, 1],
               "kl_change_nats": means[:, 2], "agreement_change_pp": 100*means[:, 3]}
    result["paired_ci95"] = {name: [float(x) for x in np.percentile(values, [2.5, 97.5])]
                             for name, values in metrics.items()}
    result["ppl_change_pct"] = float(100*np.expm1(delta[:, 0].mean()))
    result["accuracy_change_pp"] = float(100*delta[:, 1].mean())
    return result


def passes(report):
    ci = report["paired_ci95"]
    return bool(ci["ppl_change_pct"][1] <= PPL_LIMIT and
                ci["accuracy_change_pp"][0] >= -ACCURACY_LIMIT and
                report["agreement_pct"] >= AGREEMENT_FLOOR)


def select(names, validation, sizes, budget):
    options = [k for k in names if sizes[k] <= budget]
    if not options:
        raise ValueError("no candidate fits")
    return min(options, key=lambda n: (validation[n]["kl_nats"], validation[n]["ppl"], sizes[n], n))
