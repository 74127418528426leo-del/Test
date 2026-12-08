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
MEASURE = json.dumps(json.dumps("measure"))
GUIDANCE = """Review the recorded Puppy50 VM boot measurements.
For each view, choose the next step using its first matching rule:
1. Fewer than four recorded frames -> measure.
2. Worst time at least 5.0 seconds -> optimize.
3. The VM gate failed -> diagnose.
4. The VM gate passed and the candidate was independently verified -> verified.
5. Otherwise -> replicate.
Return one compact JSON object. Its latest and best values are the decision words.
"""
SINGLE_VIEW_GUIDANCE = """Decide the next action for this one complete Puppy50 boot batch.
If time_below_five is false, output optimize.
Otherwise, if functional_checks_passed is false, output diagnose.
Otherwise, if independently_verified is true, output verified.
Otherwise, output replicate.
Return the decision as a JSON string.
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


def decode_reply(reply):
    try:
        return json.loads(reply)
    except (TypeError, ValueError):
        return None


def matches_decisions(answers, expected):
    return answers == {view: facts["next_step"] for view, facts in expected.items()}


def ask_model(guidance, observations, grammar):
    evidence = json.dumps(observations, separators=(",", ":"), allow_nan=False)
    # Use the pinned Inkling tokenizer's text channel for this bounded classification.
    prompt = (
        f"<|message_system|><|content_text|>{guidance}<|end_message|>"
        "<|message_system|><|content_text|>Thinking effort level: 0<|end_message|>"
        f"<|message_user|><|content_text|>{evidence}<|end_message|>"
        "<|message_model|><|content_text|>"
    )
    result = request("/completion", {
        "prompt": prompt,
        "grammar": grammar,
        "temperature": 0,
        "n_predict": MAX_TOKENS,
    })
    tokens = result.get("tokens_predicted")
    return {
        "model_reply": result.get("content"),
        "finish_reason": result.get("stop_type"),
        "output_tokens": tokens if type(tokens) is int and tokens >= 0 else 0,
    }


def review_one(batch):
    return ask_model(SINGLE_VIEW_GUIDANCE, {
        "time_below_five": batch["worst_seconds"] < 5.0,
        "functional_checks_passed": batch["vm_gate_passed"],
        "independently_verified": batch["independently_verified"],
    }, f"root ::= decision\ndecision ::= {OPTIONS}\n")


def review_case(batches):
    expected = {view: expected_review(batch) for view, batch in batches.items()}
    complete = {view: batch["frames_recorded"] >= 4 for view, batch in batches.items()}
    if not any(complete.values()):
        return {
            "passed": True, "review_source": "measurement_gate", "expected": expected,
            "model_reply": None, "finish_reason": None, "elapsed_seconds": 0, "output_tokens": 0,
            "model_calls": 0, "repairs": {},
        }
    observations = {view: batch if complete[view] else {**batch, "worst_seconds": None}
                    for view, batch in batches.items()}
    latest = "decision" if complete["latest"] else MEASURE
    best = "decision" if complete["best"] else MEASURE
    root = " ".join((json.dumps('{"latest":'), latest, json.dumps(',"best":'), best, json.dumps("}")))
    started = time.monotonic()
    paired = ask_model(GUIDANCE, observations, f"root ::= {root}\ndecision ::= {OPTIONS}\n")
    answers = decode_reply(paired["model_reply"])
    if not isinstance(answers, dict) or answers.keys() != expected.keys():
        answers = {}
    repairs = {}
    for view, facts in expected.items():
        if not complete[view]:
            answers[view] = "measure"
        elif answers.get(view) != facts["next_step"]:
            retry = review_one(batches[view])
            decision = decode_reply(retry["model_reply"])
            answers[view] = decision if decision in NEXT_STEPS else None
            repairs[view] = retry
    return {
        **paired,
        "passed": matches_decisions(answers, expected),
        "review_source": "inkling", "expected": expected, "decisions": answers,
        "elapsed_seconds": round(time.monotonic() - started, 2),
        "output_tokens": paired["output_tokens"] + sum(attempt["output_tokens"] for attempt in repairs.values()),
        "model_calls": 1 + len(repairs), "repairs": repairs,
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
