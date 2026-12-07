"""Compare two verified engineering runs on the same GitHub Actions runner."""

import argparse
import json
from pathlib import Path


def evidence(directory, mode):
    review_path = directory / "review.json"
    coding_path = directory / "coding-example.json"
    missing = [path.name for path in (review_path, coding_path) if not path.is_file()]
    if missing:
        return {"passed": False, "missing_reports": missing}
    review = json.loads(review_path.read_text(encoding="utf-8"))
    coding = json.loads(coding_path.read_text(encoding="utf-8"))
    pair = review["paired_attempt"]
    attempts = coding["submissions"]
    if pair["read_mode"] != mode or attempts[0]["read_mode"] != mode:
        raise ValueError(f"Reports did not start in {mode} mode")
    if review["model"] != coding["model"] or review["context_tokens"] != coding["context_tokens"]:
        raise ValueError("Both engineering tasks must use the same inference setup")
    final = attempts[-1]
    review_seconds = pair["elapsed_seconds"]
    if not pair["passed"]:
        review_seconds += sum(view["elapsed_seconds"] for view in review["reviews"].values())
    coding_calls = [attempt["qwen_calls"] for attempt in attempts]
    return {
        "model": review["model"],
        "context_tokens": review["context_tokens"],
        "state_revision": review["state_revision"],
        "boot_views": {view: batch["expected_review"] for view, batch in review["reviews"].items()},
        "score": f"{final['passed']}/{final['total']}",
        "passed": review["passed"] and coding["passed"],
        "review_calls": review["model_api_calls"],
        "coding_calls": sum(coding_calls) if all(type(count) is int for count in coding_calls) else None,
        "review_seconds": round(review_seconds, 2),
        "coding_seconds": round(sum(attempt["elapsed_seconds"] for attempt in attempts), 2),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepared", type=Path, required=True)
    parser.add_argument("--interactive", type=Path, required=True)
    args = parser.parse_args()
    prepared = evidence(args.prepared, "prepared")
    interactive = evidence(args.interactive, "interactive")
    matched_keys = ("model", "context_tokens", "state_revision", "boot_views", "score")
    call_keys = ("review_calls", "coding_calls")
    comparable = (
        prepared["passed"] and interactive["passed"]
        and all(type(mode[key]) is int for mode in (interactive, prepared) for key in call_keys)
        and all(prepared[key] == interactive[key] for key in matched_keys)
    )
    report = {"comparable": comparable, "prepared": prepared, "interactive": interactive}
    if comparable:
        report["calls_saved"] = sum(interactive[key] - prepared[key] for key in call_keys)
        report["seconds_saved"] = round(sum(interactive[k] - prepared[k]
                                            for k in ("review_seconds", "coding_seconds")), 2)
    (args.prepared / "benchmark.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0 if comparable else 1


if __name__ == "__main__":
    raise SystemExit(main())
