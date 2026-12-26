"""Repeat the held-out follow-up checks directly from its per-question and window receipts."""
from pathlib import Path
import math

import numpy as np

from audit import read, check, equivalent
import codec
import questions
from runtime import inventory
import stats


def verify(folder, source):
    original = read(source, "report.json")
    r = read(folder, "guard.json")
    previous = read(source, "arc.json")
    q = read(folder, "guard-arc.json")
    rows = read(folder, "guard-windows.json")
    plans = read(folder, "plans.json")
    columns = {k: math.prod(shape) for k,shape in inventory().items() if len(shape) == 2}
    profile = read(source, "sensitivity.json")
    predicted = {k: {4: d["4"], 5: d["5"], 6: d["6"], 8: d["6"]/16}
                 for k,d in profile.items()}
    check(set(previous["ids"]).isdisjoint(q["ids"]) and len(set(q["ids"])) == 192, "new ARC set")
    check(len(rows["reference"]) == 64 and r["test_sha"] != original["test_sha"], "test windows")
    check(r["validation_sha"] != original["validation_sha"], "validation windows")
    check(r["bytes"]["reference"] == original["sizes"]["reference"], "same source file size")
    check(r["original_run"] == original["run"], "sensitivity source")
    for name in ("uniform6", "uniform8"):
        check(r["sha256"][name] == original["artifacts_sha256"][name], "baseline hash")
    for budget in (6, 7):
        candidates = [f"mixed{budget}", f"mixed{budget}_repair"]
        actual = r["tested"][budget-4]
        limit = r["bytes"]["uniform6"]+(budget-6)*sum(columns.values())//8
        check(all(r["bytes"][k] == limit for k in candidates), "fixed budget")
        check(actual == stats.select(candidates, r["validation"], r["bytes"], limit), "locked plan")
        check(plans[actual] == codec.allocate(predicted, columns, budget), "reproduced plan")
    check(set(r["results"]) == set(r["tested"]) | {"reference"}, "all controls")
    for k, entry in r["results"].items():
        metrics = stats.summary(rows[k]) if k == "reference" else stats.compare(rows["reference"], rows[k])
        equivalent(entry, metrics, k)
        scores = questions.changes(*(np.asarray(q[key]) for key in ("gold","reference",k)))
        equivalent(entry["arc"], scores, k)
        if k != "reference":
            check(entry["screen_pass"] == (stats.passes(metrics) and scores["paired_ci95_pp"][0] >= -3.),
                  "screen")
    equivalent(r["same_budget"], stats.compare(rows["uniform6"], rows[r["tested"][2]]))
    passed = sorted([k for k in r["tested"] if r["results"][k]["screen_pass"]], key=r["bytes"].get)
    print("Fresh audit verified. Candidates passing this screening sample:", passed)
    return passed


if __name__ == "__main__":
    import argparse
    cli = argparse.ArgumentParser()
    cli.add_argument("--fresh", action="store_true")
    opt = cli.parse_args()
    root = Path(__file__).with_name("evidence")
    verify(Path("guard-out") if opt.fresh else root, root)
