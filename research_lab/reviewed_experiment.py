"""Handoff a verified review to one guarded, matched Zstd experiment."""

import argparse
from collections import defaultdict
import json
import math
import os
from pathlib import Path
import re
from statistics import mean

from hermes_qwen_review import boot_batches, expected_review, matches_review
from lab import VALID, ident
from pipeline_ledger import Ledger, REPOSITORY, fingerprint, valid_id

BASE_ISO = "a7fe532f501b9541c3a4fc22455e57ef79b8389eac6561720c25d7e188231b83"
BOOTS = ("bios1", "uefi1", "bios2", "uefi2")
TRIAL = re.compile(r"nice(-?\d+)_zstd([1-8])")
SHA = re.compile(r"[0-9a-f]{40}")
RUN = re.compile(r"[1-9][0-9]{0,19}")


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def frame_map(values):
    return isinstance(values, dict) and set(values) == set(BOOTS) and all(
        type(t) in (int, float) and math.isfinite(t) and 0 < t < 600 for t in values.values()
    )


def complete_trial(trial):
    receipts = trial.get("post_eject_http200_by_boot")
    return (
        frame_map(trial.get("frames")) and valid_id(trial.get("iso_sha256"))
        and isinstance(receipts, dict) and set(receipts) == set(BOOTS)
        and all(receipts[boot] is True for boot in BOOTS)
        and RUN.fullmatch(str(trial.get("run_id"))) is not None
    )


def checked_views(state, review, revision):
    if (not SHA.fullmatch(revision) or review.get("state_revision") != revision
            or review.get("passed") is not True or review.get("source_repository") != REPOSITORY):
        raise ValueError("Review did not pass on the selected AutoLab snapshot")
    batches = boot_batches(state)
    if set(review["reviews"]) != set(batches):
        raise ValueError("Both independently validated review views are required")
    for view, batch in batches.items():
        evidence = review["reviews"][view]
        facts = expected_review(batch)
        if (evidence.get("passed") is not True or evidence.get("observed_batch") != batch
                or evidence.get("expected_review") != facts
                or not matches_review(json.loads(evidence["model_reply"]), facts)):
            raise ValueError(f"Review disagrees with the AutoLab {view} evidence")
    return {view: expected_review(batch) for view, batch in batches.items()}


def propose(state, review, revision, source_run):
    if not RUN.fullmatch(str(source_run)):
        raise ValueError("A review workflow run ID is required")
    views = checked_views(state, review, revision)
    if state.get("vm_goal_verified") is True or views["latest"]["next_step"] != "optimize":
        return None
    recent = state["history"][-1]
    baseline = TRIAL.fullmatch(views["latest"]["candidate"] or "")
    if not baseline or recent["candidate_id"] != baseline[0] or not complete_trial(recent):
        return None
    nice, control = map(int, baseline.groups())
    if (nice, control) not in VALID:
        return None
    support = defaultdict(dict)
    for trial in state["history"]:
        candidate = TRIAL.fullmatch(trial.get("candidate_id", ""))
        if candidate and int(candidate[1]) == nice and complete_trial(trial):
            zstd = int(candidate[2])
            if zstd < control and (nice, zstd) in VALID:
                support[zstd][str(trial["run_id"])] = max(trial["frames"].values())
    plausible = {
        zstd: runs for zstd, runs in support.items()
        if len(runs) >= 2 and all(t < views["latest"]["worst_seconds"] for t in runs.values())
    }
    if not plausible:
        return None
    zstd = min(plausible, key=lambda z: (-len(plausible[z]), mean(plausible[z].values()), z))
    proposal = {
        "schema": 1, "factor": "zstd_level", "source_revision": revision,
        "review_sha256": fingerprint(review), "review_run_id": str(source_run),
        "base_iso_sha256": BASE_ISO, "reference_run_id": str(recent["run_id"]),
        "candidate": {"id": ident(nice, zstd), "nice": nice, "zstd": zstd},
        "control": {"id": ident(nice, control), "nice": nice, "zstd": control},
        "supporting_runs": sorted(plausible[zstd]),
        "test": "same-host-4+4", "prefetch_mib": 256,
    }
    return {**proposal, "id": fingerprint(proposal)}


def validate_approval(envelope, state, revision):
    if set(envelope) != {"decision", "proposal", "review"} or envelope["decision"] != "approved":
        raise ValueError("Expected the reviewed approval file")
    submitted = envelope["proposal"]
    computed = propose(state, envelope["review"], revision, submitted["review_run_id"])
    if computed is None or fingerprint(computed) != fingerprint(submitted):
        raise ValueError("Approved proposal is stale or differs from the reviewed experiment")
    return computed


def measurement_key(proposal):
    # An identical experiment can be proposed by more than one review.
    fields = ("schema", "factor", "base_iso_sha256", "reference_run_id",
              "candidate", "control", "test", "prefetch_mib")
    return fingerprint({field: proposal[field] for field in fields})


def measured_result(proposal, report, run_id):
    pair = report["matched_compression_control"]
    if (pair.get("base_iso_sha256") != BASE_ISO
            or pair.get("fixed_firefox_nice") != proposal["candidate"]["nice"]
            or pair.get("candidate_zstd_level") != proposal["candidate"]["zstd"]
            or pair.get("reference_zstd_level") != proposal["control"]["zstd"]
            or pair.get("paired_run_id") != run_id or pair.get("fixed_prefetch_mib") != 256
            or pair.get("control_and_candidate_functional") is not True
            or not valid_id(pair.get("shared_cpio_sha256"))
            or report.get("checksum_verified_whole_root_in_RAM_all_four") is not True
            or report.get("virtual_CD_removed_after_RAM_all_four") is not True
            or report.get("original_Zstd_root_and_full_RAM_recovery_preserved") is not True
            or report.get("real_browser_HTTP200_receipts_after_CD_removal") != 4):
        raise ValueError("Experiment evidence does not match all approved conditions")
    candidate = pair.get("candidate_frame_seconds")
    control = pair.get("control_frame_seconds")
    if (not frame_map(candidate) or not frame_map(control)
            or candidate != report.get("first_visible_Firefox_frame_seconds")
            or not valid_id(pair.get("reference_iso_sha256")) or not valid_id(pair.get("candidate_iso_sha256"))
            or pair["candidate_iso_sha256"] != report.get("sha256")
            or pair["reference_iso_sha256"] == pair["candidate_iso_sha256"]):
        raise ValueError("Incomplete, mismatched, or identical ISO measurements")
    differences = {boot: round(control[boot] - candidate[boot], 3) for boot in BOOTS}
    if all(t > 0 for t in differences.values()):
        direction = "candidate_faster_in_all_pairs"
    elif all(t < 0 for t in differences.values()):
        direction = "control_faster_in_all_pairs"
    else:
        direction = "mixed_or_equal"
    return {
        "schema": 1, "status": "measured", "proposal": proposal, "run_id": run_id,
        "control_frames": control, "candidate_frames": candidate,
        "control_iso_sha256": pair["reference_iso_sha256"], "candidate_iso_sha256": pair["candidate_iso_sha256"],
        "shared_cpio_sha256": pair["shared_cpio_sha256"], "paired_seconds_saved": differences,
        "mean_seconds_saved": round(mean(differences.values()), 3), "direction": direction,
        "candidate_worst_seconds": max(candidate.values()), "control_worst_seconds": max(control.values()),
        "all_candidate_boots_under_five": all(t < 5 for t in candidate.values()),
        "replication_required": True, "physical_acer_tested": False,
    }


def outputs(values):
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as stream:
        for key, value in values.items():
            print(f"{key}={value}", file=stream)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("propose", "plan", "record"):
        command = commands.add_parser(name)
        command.add_argument("--state", type=Path, required=True)
        command.add_argument("--revision", required=True)
        command.add_argument("--output", type=Path, required=True)
        if name == "propose":
            command.add_argument("--review", type=Path, required=True)
            command.add_argument("--review-run", required=True)
        else:
            command.add_argument("--approval", type=Path, required=True)
    commands.choices["record"].add_argument("--report", type=Path, required=True)
    commands.choices["record"].add_argument("--success", choices=("true", "false"), required=True)
    args = parser.parse_args()
    state = load(args.state)
    if args.command == "propose":
        review = load(args.review)
        proposal = propose(state, review, args.revision, args.review_run)
        save(args.output, {"decision": "pending_review" if proposal else "no_supported_candidate",
                           "proposal": proposal, "review": review})
        return

    proposal = validate_approval(load(args.approval), state, args.revision)
    ledger = Ledger(os.environ.get("GH_TOKEN"))
    if args.command == "plan":
        key = measurement_key(proposal)
        prior = ledger.read("experiments", key) or ledger.read("experiments", proposal["id"])
        if prior is not None and (prior.get("status") != "measured"
                                  or measurement_key(prior["proposal"]) != key):
            raise ValueError("The experiment result does not match the approved plan")
        save(args.output, {"proposal": proposal, "previous_result": prior})
        outputs({
            "should_run": str(prior is None).lower(), "candidate_id": proposal["candidate"]["id"],
            "nice": proposal["candidate"]["nice"], "zstd": proposal["candidate"]["zstd"],
            "control_zstd": proposal["control"]["zstd"], "prefetch": proposal["prefetch_mib"],
            "state_revision": args.revision, "proposal_id": proposal["id"],
        })
        print("Queued the one approved experiment." if prior is None else "Resumed the verified VM outcome.")
        return

    run_id, attempt = os.environ["GITHUB_RUN_ID"], os.environ["GITHUB_RUN_ATTEMPT"]
    attempt_id = fingerprint({"proposal_id": proposal["id"], "run": run_id, "attempt": attempt})
    result = {"status": "failed", "proposal": proposal, "run_id": run_id, "attempt": attempt}
    if args.success == "true":
        result = measured_result(proposal, load(args.report), run_id)
        record = ledger.put_once("experiments", proposal["id"], result)
        if record.get("proposal") != proposal or record.get("status") != "measured":
            raise ValueError("The existing result has an inconsistent identity")
        indexed = ledger.put_once("experiments", measurement_key(proposal), result)
        if indexed.get("status") != "measured" or measurement_key(indexed["proposal"]) != measurement_key(proposal):
            raise ValueError("The matched comparison index has an inconsistent identity")
    ledger.put_once("experiment-attempts", attempt_id, result)
    save(args.output, result)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
