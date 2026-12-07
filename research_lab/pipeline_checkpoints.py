"""Restore independently verified review and coding work by exact input identity."""

import argparse
from hashlib import sha256
import os
from pathlib import Path
from urllib.error import URLError

from hermes_qwen_review import boot_batches, expected_review
from pipeline_ledger import Ledger, REPOSITORY, fingerprint
from pipeline_routing import REVIEW_FILES, code_digests, runtime_identity
from reviewed_experiment import checked_views, load, outputs, save

REVIEW = "review.json"
CODING = "coding-example.json"
CODE_FILES = ("hermes_qwen_example.py", "hermes_qwen_runtime.py",
              "coding_example/PROJECT.md", "coding_example/grade.py")
STAGES = {"engineering": ("review", "coding"), "boot-review": ("review",), "coding-example": ("coding",)}


def identity(stage, model, state_revision):
    manifest = {"schema": 1, "stage": stage, **runtime_identity(model)}
    if stage == "review":
        return {**manifest, "state_revision": state_revision, "code": code_digests(REVIEW_FILES)}
    if stage == "coding":
        return {**manifest, "code": code_digests(CODE_FILES)}
    raise ValueError("Unknown pipeline checkpoint stage")


def verify_payload(payload, manifest, state):
    model = manifest["model"]
    if manifest["stage"] == "review":
        review = payload[REVIEW]
        if (set(payload) != {REVIEW} or review.get("model") != model
                or review.get("context_tokens") != manifest["context_tokens"]):
            raise ValueError("Review checkpoint has a different model or format")
        checked_views(state, review, manifest["state_revision"])
        return

    coding = payload[CODING]
    attempts = coding.get("submissions")
    if (coding.get("passed") is not True or coding.get("model") != model
            or coding.get("context_tokens") != manifest["context_tokens"]
            or not isinstance(attempts, list) or not 1 <= len(attempts) <= 2):
        raise ValueError("Coding checkpoint does not contain a passing result")
    final = attempts[-1]
    if (final.get("passed") != 59 or final.get("total") != 59 or final.get("failures") != []
            or final.get("source_file") != f"submission-{len(attempts)}.py"):
        raise ValueError("Coding checkpoint did not pass the whole isolated grader")
    files = {CODING}
    for i, attempt in enumerate(attempts, start=1):
        file = attempt.get("source_file")
        if attempt.get("number") != i:
            raise ValueError("Coding checkpoint has an inconsistent attempt number")
        if file is not None:
            if file != f"submission-{i}.py":
                raise ValueError("Unexpected scheduler filename")
            source = payload[file]
            if not isinstance(source, str) or len(source.encode()) > 12001:
                raise ValueError("Unexpected scheduler content")
            if sha256(source.encode()).hexdigest() != attempt.get("source_sha256"):
                raise ValueError("Scheduler source checksum differs from its grade receipt")
            files.add(file)
    if set(payload) != files:
        raise ValueError("Coding checkpoint contains unrelated artifacts")


def pack(manifest, payload, origin, state):
    verify_payload(payload, manifest, state)
    data = {"manifest": manifest, "payload": payload, "origin": origin}
    return {**data, "key": fingerprint(manifest), "digest": fingerprint(data)}


def verified_record(record, manifest, state):
    if not isinstance(record, dict):
        raise ValueError("Checkpoint is not a JSON record")
    checked = pack(manifest, record["payload"], record["origin"], state)
    if checked != record:
        raise ValueError("Checkpoint identity or content checksum failed verification")
    return checked


def restore(args, state, ledger):
    reused = {}
    for stage in STAGES.get(args.task, ()):
        manifest = identity(stage, args.model, args.revision)
        try:
            record = ledger.read("checkpoints", fingerprint(manifest))
            if record is None:
                continue
            record = verified_record(record, manifest, state)
        except (ValueError, KeyError, TypeError, URLError, TimeoutError) as error:
            print(f"{stage} checkpoint could not be verified. Running that stage fresh. {type(error).__name__}")
            continue
        for file, contents in record["payload"].items():
            target = args.proof / file
            if file.endswith(".py"):
                target.write_text(contents, encoding="utf-8")
            else:
                save(target, contents)
        reused[stage] = record["origin"]
    save(args.proof / "reuse.json", reused)
    outputs({
        "review_reused": str("review" in reused).lower(),
        "coding_reused": str("coding" in reused).lower(),
        "needs_model": str(any(stage not in reused for stage in STAGES.get(args.task, ()))).lower(),
    })


def capture(args, state):
    reused = args.proof / "reuse.json"
    origins = load(reused) if reused.is_file() else {}
    origin = {"run_id": os.environ["GITHUB_RUN_ID"], "attempt": os.environ["GITHUB_RUN_ATTEMPT"],
              "commit": os.environ["GITHUB_SHA"]}
    for stage in STAGES.get(args.task, ()):
        if stage in origins:
            continue
        name = REVIEW if stage == "review" else CODING
        path = args.proof / name
        if not path.is_file():
            continue
        report = load(path)
        if report.get("passed") is not True:
            continue
        payload = {name: report}
        if stage == "coding":
            for i, attempt in enumerate(report["submissions"], start=1):
                expected = f"submission-{i}.py"
                if attempt.get("source_file") == expected:
                    payload[expected] = (args.proof / expected).read_text(encoding="utf-8")
        record = pack(identity(stage, args.model, args.revision), payload, origin, state)
        save(args.proof / f"checkpoint-{stage}.json", record)


def publish(args, state, ledger):
    origin = {"run_id": os.environ["GITHUB_RUN_ID"], "attempt": os.environ["GITHUB_RUN_ATTEMPT"],
              "commit": os.environ["GITHUB_SHA"]}
    for stage in STAGES.get(args.task, ()):
        path = args.proof / f"checkpoint-{stage}.json"
        if not path.is_file():
            continue
        manifest = identity(stage, args.model, args.revision)
        record = verified_record(load(path), manifest, state)
        if record["origin"] != origin:
            raise ValueError("Only this workflow attempt can publish its new checkpoints")
        saved = ledger.put_once("checkpoints", record["key"], record)
        verified_record(saved, manifest, state)
        print(f"{stage} checkpoint {record['key']}")


def facts(args, state):
    observations = boot_batches(state)
    save(args.proof / REVIEW, {
        "source_repository": REPOSITORY, "state_revision": args.revision, "model": None,
        "passed": True, "strategy": "deterministic_facts", "model_api_calls": 0,
        "paired_attempt": {"read_mode": "deterministic"},
        "reviews": {view: {"observed_batch": values, "expected_review": expected_review(values),
                           "passed": True} for view, values in observations.items()},
    })


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("restore", "capture", "publish", "facts"))
    parser.add_argument("--task", required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--state", type=Path, required=True)
    parser.add_argument("--revision", required=True)
    parser.add_argument("--proof", type=Path, required=True)
    args = parser.parse_args()
    args.proof.mkdir(parents=True, exist_ok=True)
    state = load(args.state) if args.state.is_file() else None
    if args.command == "restore":
        restore(args, state, Ledger(os.environ.get("GH_TOKEN")))
    elif args.command == "publish":
        publish(args, state, Ledger(os.environ.get("GH_TOKEN")))
    elif args.command == "capture":
        capture(args, state)
    else:
        facts(args, state)


if __name__ == "__main__":
    main()
