"""Check Puppy50 boot measurements with a pinned, loopback-only Inkling reviewer."""

import argparse
from http.client import HTTPConnection, HTTPException
import json
from pathlib import Path
import time

from hermes_qwen_qualification import cases
from hermes_qwen_review import RESPONSE_FORMAT, expected_review
from reviewed_experiment import SHA, load, save

RUNTIME = load(Path(__file__).with_name("inkling-runtime.json"))
MODEL = RUNTIME["model"]
PORT = 18081
REQUEST_SECONDS = 110
MAX_RESPONSE_BYTES = 65_536
MAX_TOKENS = 32
NEXT_STEPS = RESPONSE_FORMAT["json_schema"]["schema"]["properties"]["next_step"]["enum"]
# GBNF literals include the JSON quotes around each option.
OPTIONS = " | ".join(json.dumps(json.dumps(option)) for option in NEXT_STEPS)
DECISION_GRAMMAR = (
    'root ::= "{\\"latest\\":" decision ",\\"best\\":" decision "}"\n'
    f"decision ::= {OPTIONS}\n"
)
GUIDANCE = """Decide the next step for each Puppy50 VM boot view independently.
A complete measurement requires four recorded boots. The time is null until then.
Use the first matching rule for each view:
1. complete_batch_worst_seconds is null -> measure.
2. complete_batch_worst_seconds is at least 5.0 -> optimize.
3. vm_gate_passed is false -> diagnose.
4. independently_verified is true -> verified.
5. Otherwise -> replicate.
Return one compact JSON object. Its latest and best values are the decision words.
"""


def request(path, payload=None):
    connection = HTTPConnection("127.0.0.1", PORT, timeout=REQUEST_SECONDS)
    try:
        if payload is None:
            connection.request("GET", path)
        else:
            connection.request("POST", path, json.dumps(payload), {"Content-Type": "application/json"})
        response = connection.getresponse()
        if response.status != 200:
            raise ValueError(f"Inkling server returned HTTP {response.status}")
        body = response.read(MAX_RESPONSE_BYTES + 1)
        if len(body) > MAX_RESPONSE_BYTES:
            raise ValueError("Inkling response exceeded its size limit")
        return json.loads(body)
    finally:
        connection.close()


def validate_backend():
    models = request("/v1/models")["data"]
    if [model["id"] for model in models] != [MODEL]:
        raise ValueError("The local endpoint is serving a different model")
    context = request("/props")["default_generation_settings"]["n_ctx"]
    if context != RUNTIME["context_tokens"]:
        raise ValueError("The local endpoint is using a different context size")


def result_matches(reply, expected):
    try:
        parsed = json.loads(reply)
    except (TypeError, ValueError):
        return False
    return parsed == {view: facts["next_step"] for view, facts in expected.items()}


def review_case(batches):
    expected = {view: expected_review(batch) for view, batch in batches.items()}
    observations = {}
    for view, batch in batches.items():
        complete = batch["frames_recorded"] >= 4
        observations[view] = {
            "frames_recorded": batch["frames_recorded"],
            "complete_batch_worst_seconds": batch["worst_seconds"] if complete else None,
            "vm_gate_passed": batch["vm_gate_passed"] if complete else None,
            "independently_verified": batch["independently_verified"] if complete else None,
        }
    evidence = json.dumps(observations, separators=(",", ":"), allow_nan=False)
    # Use the pinned Inkling tokenizer's text channel for this bounded classification.
    prompt = (
        f"<|message_system|><|content_text|>{GUIDANCE}<|end_message|>"
        "<|message_system|><|content_text|>Thinking effort level: 0<|end_message|>"
        f"<|message_user|><|content_text|>{evidence}<|end_message|>"
        "<|message_model|><|content_text|>"
    )
    started = time.monotonic()
    result = request("/completion", {
        "prompt": prompt,
        "grammar": DECISION_GRAMMAR,
        "temperature": 0,
        "n_predict": MAX_TOKENS,
    })
    reply = result.get("content")
    return {
        "passed": result_matches(reply, expected),
        "expected": expected,
        "model_reply": reply,
        "finish_reason": result.get("stop_type"),
        "elapsed_seconds": round(time.monotonic() - started, 2),
        "output_tokens": result.get("tokens_predicted"),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state", type=Path, required=True)
    parser.add_argument("--state-revision", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--setup-seconds", type=int, default=0)
    args = parser.parse_args()
    if not SHA.fullmatch(args.state_revision):
        parser.error("Expected the exact AutoLab commit SHA")
    inputs = cases(load(args.state))
    report = {
        "schema": 1, "model": MODEL, "state_revision": args.state_revision,
        "weights_sha256": RUNTIME["weights_sha256"], "weight_bytes": RUNTIME["weight_bytes"],
        "llama_build": RUNTIME["llama_build"], "llama_sha256": RUNTIME["llama_sha256"],
        "context_tokens": RUNTIME["context_tokens"], "setup_seconds": args.setup_seconds,
        "cases": {}, "passed": False,
    }
    try:
        validate_backend()
        for label, batches in inputs.items():
            result = review_case(batches)
            report["cases"][label] = result
            verdict = "PASS" if result["passed"] else "FAIL"
            print(f"{label}: {verdict} in {result['elapsed_seconds']:.2f} s", flush=True)
        report["passed"] = all(result["passed"] for result in report["cases"].values())
    except (OSError, HTTPException, ValueError, KeyError, TypeError, IndexError) as error:
        report["error"] = f"{type(error).__name__}: {error}"
        print(f"Inkling review stopped: {report['error']}", flush=True)
    save(args.output, report)
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
