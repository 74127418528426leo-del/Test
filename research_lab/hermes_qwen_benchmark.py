"""Compare verified boot reports on the same GitHub Actions runner."""

import argparse
import json
from pathlib import Path


def evidence(directory, mode):
    review_path = directory / "review.json"
    if not review_path.is_file():
        return {"passed": False, "missing_report": review_path.name}
    review = json.loads(review_path.read_text(encoding="utf-8"))
    pair = review["paired_attempt"]
    if pair["read_mode"] != mode:
        raise ValueError(f"Boot review did not start in {mode} mode")
    review_seconds = pair["elapsed_seconds"]
    if not pair["passed"]:
        review_seconds += sum(view["elapsed_seconds"] for view in review["reviews"].values())
    return {
        "model": review["model"],
        "context_tokens": review["context_tokens"],
        "state_revision": review["state_revision"],
        "boot_views": {view: batch["expected_review"] for view, batch in review["reviews"].items()},
        "passed": review["passed"],
        "review_calls": review["model_api_calls"],
        "review_seconds": round(review_seconds, 2),
    }


def coding_evidence(path):
    if not path.is_file():
        return {"passed": False, "missing_report": path.name}
    coding = json.loads(path.read_text(encoding="utf-8"))
    attempts = coding["submissions"]
    final = attempts[-1]
    calls = [attempt["qwen_calls"] for attempt in attempts]
    return {
        "model": coding["model"],
        "context_tokens": coding["context_tokens"],
        "score": f"{final['passed']}/{final['total']}",
        "passed": coding["passed"],
        "coding_calls": sum(calls) if all(type(count) is int for count in calls) else None,
        "coding_seconds": round(sum(attempt["elapsed_seconds"] for attempt in attempts), 2),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepared", type=Path, required=True)
    parser.add_argument("--interactive", type=Path, required=True)
    args = parser.parse_args()
    prepared = evidence(args.prepared, "prepared")
    interactive = evidence(args.interactive, "interactive")
    coding = coding_evidence(args.prepared / "coding-example.json")
    runtime_keys = ("model", "context_tokens")
    matched_keys = (*runtime_keys, "state_revision", "boot_views")
    comparable = (
        prepared["passed"] and interactive["passed"] and coding["passed"]
        and all(type(mode["review_calls"]) is int for mode in (interactive, prepared))
        and all(prepared[key] == interactive[key] for key in matched_keys)
        and all(prepared[key] == coding[key] for key in runtime_keys)
    )
    report = {"comparable": comparable, "prepared": prepared, "interactive": interactive, "coding": coding}
    if comparable:
        report["calls_saved"] = interactive["review_calls"] - prepared["review_calls"]
        report["seconds_saved"] = round(interactive["review_seconds"] - prepared["review_seconds"], 2)
    (args.prepared / "benchmark.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0 if comparable else 1


if __name__ == "__main__":
    raise SystemExit(main())
