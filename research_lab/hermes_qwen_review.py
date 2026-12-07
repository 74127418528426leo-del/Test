"""Run a read-only Hermes review of recorded Puppy50 VM boot measurements."""

import argparse
import json
import re
import sys
import time
from pathlib import Path

from hermes_qwen_runtime import MODEL, READ_MODES, answer_from_evidence, local_hermes_profile, task_agent

sys.path.insert(0, str(Path(__file__).parent / "hermes_skills/puppy50-progress/scripts"))
from status import REPOSITORY, snapshot

TOOL = "read_boot_batch"
VIEWS = {"latest": "the latest VM trial", "best": "the fastest complete VM batch"}
PAIR = "both"
SYSTEM_PROMPT = """You report recorded Puppy50 QEMU Firefox boot tests.
Call read_boot_batch with the requested view to retrieve the results.
Return only JSON with the tool's candidate, worst_seconds, and next_step.
Copy the three values exactly, including null for missing measurements.
"""
RESPONSE_FORMAT = {
    "type": "json_schema",
    "json_schema": {
        "name": "puppy50_boot_review",
        "strict": True,
        "schema": {
            "type": "object",
            "properties": {
                "candidate": {"type": ["string", "null"]},
                "worst_seconds": {"type": ["number", "null"]},
                "next_step": {"enum": ["measure", "optimize", "diagnose", "verified", "replicate"]},
            },
            "required": ["candidate", "worst_seconds", "next_step"],
            "additionalProperties": False,
        },
    },
}
PAIR_RESPONSE_FORMAT = {
    "type": "json_schema",
    "json_schema": {
        "name": "puppy50_boot_reviews",
        "strict": True,
        "schema": {
            "type": "object",
            "properties": {view: RESPONSE_FORMAT["json_schema"]["schema"] for view in VIEWS},
            "required": list(VIEWS),
            "additionalProperties": False,
        },
    },
}


def boot_batches(state):
    if not isinstance(state, dict) or not isinstance(state.get("history"), list):
        raise ValueError("AutoLab state is missing its experiment history")
    observations = snapshot(state, {}, {})
    best = observations["best_complete_4boot_candidate"] or {}
    batches = {}
    for view, candidate, frames, passed in (
        ("latest", observations["latest_candidate"], observations["latest_observed_frames"],
         observations["latest_vm_passed"]),
        ("best", best.get("candidate"), best.get("frames", {}), best.get("strict_vm_goal_passed")),
    ):
        if not isinstance(candidate, str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,65}", candidate):
            candidate = None
        if candidate == "unknown":
            candidate = None
        batches[view] = {
            "candidate": candidate,
            "frames_recorded": len(frames),
            "worst_seconds": max(frames.values(), default=None),
            "vm_gate_passed": passed is True,
            "independently_verified": (
                candidate is not None
                and observations["vm_goal_verified"]
                and candidate == observations["vm_goal_candidate"]
            ),
        }
    return batches


def expected_review(batch):
    if batch["frames_recorded"] < 4:
        next_step = "measure"
    elif batch["worst_seconds"] >= 5.0:
        next_step = "optimize"
    elif not batch["vm_gate_passed"]:
        next_step = "diagnose"
    elif batch["independently_verified"]:
        next_step = "verified"
    else:
        next_step = "replicate"
    return {
        "candidate": batch["candidate"],
        "worst_seconds": batch["worst_seconds"],
        "next_step": next_step,
    }


def verified_reply(result, tool_reads, view, *, min_calls=2):
    calls = result.get("api_calls")
    if result.get("completed") is not True or tool_reads != [view]:
        return None
    if type(calls) is not int or calls < min_calls:
        return None
    try:
        return json.loads(result.get("final_response"))
    except (TypeError, ValueError):
        return None


def matches_review(answer, expected):
    return answer == expected and type(answer["worst_seconds"]) is not bool


def review_passed(result, tool_reads, view, expected):
    return matches_review(verified_reply(result, tool_reads, view), expected)


def pair_passed(result, tool_reads, expected, *, min_calls=2):
    answer = verified_reply(result, tool_reads, PAIR, min_calls=min_calls)
    return (
        isinstance(answer, dict) and answer.keys() == expected.keys()
        and all(matches_review(answer[view], expected[view]) for view in VIEWS)
    )


def review_batches(batches, read_mode, *, fallback=True):
    from tools.registry import registry

    expected = {view: expected_review(batch) for view, batch in batches.items()}
    reads = []

    def read_batch(args, **_):
        view = args.get("view")
        if set(args) != {"view"} or not isinstance(view, str) or view not in (*VIEWS, PAIR):
            return json.dumps({"error": "Select both, latest, or best"})
        reads.append(view)
        return json.dumps(expected if view == PAIR else expected[view])

    registry.register(
        name=TOOL,
        toolset="puppy50_review",
        schema={
            "name": TOOL,
            "description": "Read both Puppy50 boot reviews together, or select one view and its recommended next step.",
            "parameters": {
                "type": "object",
                "properties": {"view": {"type": "string", "enum": [PAIR, *VIEWS]}},
                "required": ["view"],
                "additionalProperties": False,
            },
        },
        handler=read_batch,
    )

    def ask(view, request, schema, mode):
        reads.clear()
        started = time.monotonic()
        if mode == "prepared":
            evidence = registry.dispatch(TOOL, {"view": view})
            result = answer_from_evidence(
                "Report the latest and best boot results from the supplied evidence.",
                evidence,
                "Copy each view's candidate, worst_seconds and next_step exactly. "
                "Return one JSON object with keys latest and best. Preserve null values.",
                schema, max_tokens=256, timeout=105,
            )
        else:
            result = ask_interactively(view, request, schema)
        return result, {
            "read_mode": mode,
            "tool_reads": list(reads),
            "model_api_calls": result.get("api_calls"),
            "elapsed_seconds": round(time.monotonic() - started, 2),
        }

    def ask_interactively(view, request, schema):
        def constrain_reply(_call_id, name, _args, _result):
            if name == TOOL and reads == [view]:
                # Tool selection remains automatic. Once the data arrives, request a typed answer.
                agent.request_overrides.update(
                    tools=[], tool_choice="none", response_format=schema
                )

        agent = task_agent(
            "puppy50_review", TOOL,
            max_iterations=4,
            max_tokens=256 if view == PAIR else 192,
            run_budget_seconds=150,
            request_overrides={"temperature": 0, "tool_choice": "auto", "timeout": 105},
            tool_complete_callback=constrain_reply,
        )
        guidance = (
            'Call read_boot_batch with view "both" once to read both reports. '
            'Return one JSON object with keys "latest" and "best". '
            'Copy each view\'s candidate, worst_seconds and next_step exactly, including null values.'
            if view == PAIR else SYSTEM_PROMPT
        )
        return agent.run_conversation(request, system_message=guidance)

    paired, pair_attempt = ask(
        PAIR, 'Report both the latest and best boot results. Select view "both".',
        PAIR_RESPONSE_FORMAT, read_mode,
    )
    pair_attempt["passed"] = pair_passed(
        paired, pair_attempt["tool_reads"], expected,
        min_calls=1 if read_mode == "prepared" else 2,
    )
    reply = paired.get("final_response")
    pair_attempt["model_reply"] = reply[:2400] if isinstance(reply, str) else None
    if pair_attempt["passed"]:
        answer = json.loads(reply)
        return {
            view: {
                "passed": True,
                "observed_batch": batches[view],
                "expected_review": expected[view],
                "model_reply": json.dumps(answer[view]),
            }
            for view in VIEWS
        }, pair_attempt
    if not fallback:
        return {}, pair_attempt

    reviews = {}
    for view, description in VIEWS.items():
        result, attempt = ask(
            view, f"Report {description} (view: {view}). Return only the JSON object.",
            RESPONSE_FORMAT, "interactive",
        )
        reply = result.get("final_response")
        reviews[view] = {
            "passed": review_passed(result, attempt["tool_reads"], view, expected[view]),
            **attempt,
            "observed_batch": batches[view],
            "expected_review": expected[view],
            "model_reply": reply[:1200] if isinstance(reply, str) else None,
        }
    return reviews, pair_attempt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state", type=Path, required=True)
    parser.add_argument("--state-revision", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--read-mode", choices=READ_MODES, default="prepared")
    args = parser.parse_args()
    if not re.fullmatch(r"[0-9a-f]{40}", args.state_revision):
        parser.error("--state-revision must be a Git commit SHA")

    batches = boot_batches(json.loads(args.state.read_text(encoding="utf-8")))
    with local_hermes_profile() as context:
        reviews, pair_attempt = review_batches(batches, args.read_mode)
    passed = all(review["passed"] for review in reviews.values())
    strategy = "paired" if pair_attempt["passed"] else "individual fallback"
    calls = [pair_attempt["model_api_calls"]]
    if not pair_attempt["passed"]:
        calls.extend(review["model_api_calls"] for review in reviews.values())
    total_calls = sum(calls) if all(type(c) is int for c in calls) else None
    report = {
        "source_repository": REPOSITORY,
        "state_revision": args.state_revision,
        "model": MODEL,
        "context_tokens": context,
        "passed": passed,
        "strategy": strategy,
        "model_api_calls": total_calls,
        "paired_attempt": pair_attempt,
        "reviews": reviews,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    for view, review in reviews.items():
        verdict = "PASS" if review["passed"] else "FAIL"
        print(f"{view} review: {verdict}")
    print(f"{args.read_mode} {strategy} boot review: {total_calls} Qwen calls")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
