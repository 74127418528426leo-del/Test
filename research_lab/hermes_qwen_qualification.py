"""Measure the pinned small model on one live snapshot and fixed holdout cases."""

import argparse
import json
from pathlib import Path

from hermes_qwen_review import boot_batches, expected_review, review_batches
from hermes_qwen_runtime import MODEL, local_hermes_profile
from pipeline_ledger import Ledger
from pipeline_routing import SMALL, qualification_key, runtime_identity, small_qualified
from reviewed_experiment import load, save


def batch(name, frames, worst, gate=False, verified=False):
    return dict(candidate=name, frames_recorded=frames, worst_seconds=worst,
                vm_gate_passed=gate, independently_verified=verified)


def cases(state):
    return {
        "recorded_history": boot_batches(state),
        "incomplete_history": {"latest": batch("partial", 1, 10.4), "best": batch(None, 0, None)},
        "threshold_and_functional_checks": {"latest": batch("at-limit", 4, 5.0),
                                             "best": batch("functional-failure", 4, 4.8)},
        "replication": {"latest": batch("unrepeated", 4, 4.9, True),
                        "best": batch("replicated", 4, 4.7, True, True)},
    }


def qualify(state, revision, run_id):
    results = {}
    for name, batches in cases(state).items():
        _, pair = review_batches(batches, "prepared", fallback=False)
        results[name] = {
            "passed": pair["passed"] and pair["model_api_calls"] == 1,
            "calls": pair["model_api_calls"], "seconds": pair["elapsed_seconds"],
            "expected": {view: expected_review(values) for view, values in batches.items()},
            "model_reply": pair["model_reply"],
        }
    return {
        "schema": 1, "key": qualification_key(), "runtime": runtime_identity(SMALL),
        "state_revision": revision, "run_id": run_id, "cases": results,
        "passed": all(result["passed"] for result in results.values()),
    }


def main():
    import os

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--state", type=Path)
    parser.add_argument("--state-revision")
    parser.add_argument("--run-id")
    parser.add_argument("--publish", action="store_true")
    args = parser.parse_args()
    if args.publish:
        proof = load(args.report)
        if proof.get("run_id") != os.environ["GITHUB_RUN_ID"] or not small_qualified(proof):
            raise ValueError("Qualification does not match this run and the pinned review implementation")
        saved = Ledger(os.environ.get("GH_TOKEN")).put_once("qualifications", proof["key"], proof)
        if not small_qualified(saved):
            raise ValueError("Unexpected qualification at the capability key")
        print(f"Verified small-model boot review qualification {proof['key']}")
        return 0
    if MODEL != SMALL or not all((args.state, args.state_revision, args.run_id)):
        parser.error("Live qualification requires the pinned small model and AutoLab snapshot")
    with local_hermes_profile():
        proof = qualify(load(args.state), args.state_revision, args.run_id)
    save(args.report, proof)
    print(json.dumps(proof, indent=2))
    return 0 if proof["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
