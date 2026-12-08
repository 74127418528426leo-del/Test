"""Plan a bounded run and publish its provenance, status, and next decision."""

import argparse
import json
import os
from pathlib import Path
from urllib.error import URLError

from phone_evidence import validate_receipt
from pipeline_ledger import Ledger, fingerprint, valid_id
from pipeline_routing import inkling_enabled, qualification_key, route
from reviewed_experiment import load, measurement_key, outputs, propose, save

PUSH_SCOPES = {
    "puppy50-agent-pipeline-benchmark": "boot-benchmark",
    "puppy50-closed-loop-lite-20261207": "boot-review",
    "puppy50-closed-loop-facts-20261207": "facts",
    "puppy50-inkling-ad-iq2-m": "inkling-review",
}


def read_optional(ledger, kind, key):
    try:
        return ledger.read(kind, key)
    except (URLError, TimeoutError, ValueError) as error:
        print(f"Could not read the {kind} record. {type(error).__name__}.")
        return None


def plan():
    scope = os.environ.get("P50_REQUESTED_SCOPE")
    if not scope:
        scope = PUSH_SCOPES.get(os.environ.get("GITHUB_REF_NAME"), "full")
    selected = os.environ.get("P50_REQUESTED_MODEL") or "auto"
    proof = None
    if scope == "boot-review" and selected == "auto":
        proof = read_optional(Ledger(os.environ.get("GH_TOKEN")), "qualifications", qualification_key())
    choice = route(scope, selected, proof)
    inkling = inkling_enabled(scope, os.environ.get("P50_REQUESTED_INKLING") == "true")
    outputs({
        "scope": scope, "task": choice["task"], "model": choice["model"] or "",
        "reason": choice["reason"], "gpu": str(scope in {"image", "full"}).lower(),
        "inkling": str(inkling).lower(),
    })
    print(json.dumps({"scope": scope, **choice, "inkling": inkling}, indent=2))


def feedback(args):
    if not args.review.is_file():
        return
    review = load(args.review)
    if review.get("passed") is not True or review.get("model") is None:
        return
    reuse = args.review.with_name("reuse.json")
    from_run = load(reuse).get("review", {}).get("run_id") if reuse.is_file() else None
    proposal = propose(load(args.state), review, args.revision, from_run or os.environ["GITHUB_RUN_ID"])
    if proposal is None:
        save(args.output, {"decision": "no_supported_candidate"})
        return
    prior = read_optional(Ledger(os.environ.get("GH_TOKEN")), "experiments", measurement_key(proposal))
    if prior is not None:
        if prior.get("status") != "measured" or measurement_key(prior["proposal"]) != measurement_key(proposal):
            raise ValueError("Prior experiment outcome does not match this proposal")
        next_step = ("replicate_on_independent_runner"
                     if prior["direction"] == "candidate_faster_in_all_pairs" else "review_tradeoff_or_test_another_factor")
        save(args.output, {"decision": next_step, "measured_experiment": prior})
        print(f"Returned matched VM evidence from run {prior['run_id']} to the review.")
        return
    save(args.output, {"decision": "pending_review", "proposal": proposal, "review": review})


def report(output):
    env = os.environ

    def value(name):
        return env.get(name) or None

    def decoded(name):
        raw = value(name)
        return json.loads(raw) if raw else None

    scope = env.get("P50_SCOPE") or PUSH_SCOPES.get(env.get("GITHUB_REF_NAME"), "full")
    engineering = env["P50_ENGINEERING_STATUS"]
    image = env["P50_IMAGE_STATUS"]
    revision = value("P50_STATE_REVISION")
    inkling_status = value("P50_INKLING_STATUS")
    inkling_requested = value("P50_INKLING_REQUESTED") == "true"
    inkling_proof = decoded("P50_INKLING_PROOF") or {}
    inkling_passed = (inkling_status == "success" and inkling_proof.get("passed") is True
                      and revision is not None and inkling_proof.get("state_revision") == revision)
    passed = (env["P50_PLAN_STATUS"] == "success"
              and engineering == ("skipped" if scope == "image" else "success")
              and image == ("success" if scope in {"full", "image"} else "skipped")
              and (not inkling_requested or inkling_passed))
    result = {
        "schema": 1, "commit": env["GITHUB_SHA"], "run_id": env["GITHUB_RUN_ID"],
        "attempt": int(env["GITHUB_RUN_ATTEMPT"]), "scope": scope, "passed": passed,
        "route": value("P50_ROUTE"), "state_revision": revision,
        "engineering": {
            "status": engineering, "model": value("P50_MODEL"), "weight_bytes": decoded("P50_MODEL_BYTES"),
            "setup_seconds": decoded("P50_MODEL_SETUP_SECONDS"), "review_calls": decoded("P50_REVIEW_CALLS"),
            "review_strategy": value("P50_REVIEW_STRATEGY"), "coding_calls": decoded("P50_CODING_CALLS"),
            "coding_score": value("P50_CODING_SCORE"), "read_modes": decoded("P50_READ_MODES"),
            "reuse": decoded("P50_REUSE") or {}, "benchmark": decoded("P50_BENCHMARK_RESULT"),
            "metrics": decoded("P50_METRICS") or {},
            "decision": value("P50_EXPERIMENT_DECISION"),
        },
        "image": {
            "status": image, "gpu_request_seconds": decoded("P50_GPU_SECONDS"), "render_seconds": decoded("P50_RENDER_SECONDS"),
            "seed": decoded("P50_IMAGE_SEED"), "sha256": value("P50_IMAGE_SHA256"),
            "outcome": value("P50_IMAGE_OUTCOME"), "reason": value("P50_IMAGE_REASON"),
        },
    }
    if inkling_requested:
        result["inkling"] = {"status": inkling_status, "passed": inkling_passed, "proof": inkling_proof}
    if engineering == "failure":
        result["escalation"] = {"owner": "Codex", "reason": "engineering_validation_or_runtime_failed"}
    pointer = Path(__file__).with_name("pipeline_phone_receipt.json")
    phone_key = value("P50_PHONE_RECEIPT")
    if not phone_key and pointer.is_file():
        phone_key = load(pointer)["id"]
    if phone_key:
        if not valid_id(phone_key):
            raise ValueError("Invalid phone receipt ID")
        phone = read_optional(Ledger(env.get("GH_TOKEN")), "phone-receipts", phone_key)
        if phone is None:
            result["phone"] = {"status": "receipt_unavailable", "id": phone_key}
        else:
            checked = validate_receipt(phone)
            if checked["id"] != phone_key:
                raise ValueError("Phone receipt does not match the requested ID")
            result["phone"] = checked
    save(output, result)
    with open(env["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as stream:
        print(f"## Puppy50 {scope}", f"Result **{'passed' if passed else 'incomplete'}**", "",
              f"Engineering {engineering}. Image {image}.", sep="\n", file=stream)
        if inkling_requested:
            print(f"Inkling review {'passed' if inkling_passed else 'incomplete'}.", file=stream)
        print("\nSee pipeline.json for evidence and retry status.", file=stream)
    print(json.dumps(result, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("plan")
    handoff = commands.add_parser("feedback")
    handoff.add_argument("--review", type=Path, required=True)
    handoff.add_argument("--state", type=Path, required=True)
    handoff.add_argument("--revision", required=True)
    handoff.add_argument("--output", type=Path, required=True)
    for command in ("report", "publish"):
        commands.add_parser(command).add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "plan":
        plan()
    elif args.command == "feedback":
        feedback(args)
    elif args.command == "report":
        report(args.output)
    else:
        result = load(args.output)
        identity = {field: result[field] for field in ("commit", "run_id", "attempt")}
        expected = {"commit": os.environ["GITHUB_SHA"], "run_id": os.environ["GITHUB_RUN_ID"],
                    "attempt": int(os.environ["GITHUB_RUN_ATTEMPT"])}
        if identity != expected:
            raise ValueError("Run receipt does not match this publishing attempt")
        key = fingerprint(identity)
        saved = Ledger(os.environ.get("GH_TOKEN")).put_once("runs", key, result)
        if saved != result:
            raise ValueError("Run receipt differs from the immutable ledger")
        print(f"Run ledger key {key}")


if __name__ == "__main__":
    main()
