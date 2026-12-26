"""Recreate the selected packages without repeating all 844 single-matrix probes."""
import json
from pathlib import Path
import torch

from benchmark import gram_matrices, SOURCE
import bundle
import corpus
import reference

EVIDENCE = Path(__file__).with_name("evidence")
DEST = Path("replay")


@torch.no_grad()
def main():
    report = json.loads((EVIDENCE/"report.json").read_text())
    if report["revision"] != reference.REV or report["weights_sha256"] != reference.SHA256:
        raise ValueError("different source checkpoint")
    plan = json.loads((EVIDENCE/"allocation.json").read_text())
    model, tok = reference.load(SOURCE)
    selected = report["selected"]
    grams = {}
    if selected.endswith("_repair"):
        train = corpus.windows(tok, "train", 34)
        grams = gram_matrices(model, torch.from_numpy(train[2:, :-1]))
    DEST.mkdir(exist_ok=True)
    checks = {}
    for k in [selected, "uniform8"]:
        bits = plan if k.startswith("mixed") else {key: int(k[7]) for key in plan}
        path = DEST/(k+".oq")
        bundle.write(path, model, bits, grams if k.endswith("_repair") else {}, SOURCE)
        if path.stat().st_size != report["sizes"][k]:
            raise ValueError("unexpected rebuilt size")
        checks[k] = reference.digest(path)
        print("Rebuild", k, checks[k], "identical to recorded artifact", checks[k] == report["artifacts_sha256"][k])
    # A fresh manifest prevents misattributing a numerical recomputation to a prior job.
    manifest = {"run": report["run"], "selected": selected, "artifacts_sha256": checks,
                "original_sha256": {k: report["artifacts_sha256"][k] for k in checks}}
    (DEST/"report.json").write_text(json.dumps(manifest, indent=2)+"\n")


if __name__ == "__main__":
    main()
