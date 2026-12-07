"""Check the limited evidence returned by the separate Android GitHub worker."""

import argparse
import base64
from hashlib import sha256
import json
import math
from pathlib import Path
import re
import secrets

from pipeline_ledger import fingerprint, valid_id

MAX_PAYLOAD = 16384


def number(value, maximum):
    return type(value) in (int, float) and math.isfinite(value) and 0 < value <= maximum


def legacy_receipt(task, reply, issue, comment, observed_at):
    if (type(task.get("protocol")) is not int or task["protocol"] != 1 or task.get("task") != "sha256_benchmark"
            or reply.get("status") != "SUCCESS" or reply.get("iterations") != task.get("iterations")):
        raise ValueError("Phone reply does not match the submitted benchmark")
    record = {
        "schema": 1, "status": "worker_reported", "task": "sha256_benchmark",
        "transport": "private_github_worker",
        "iterations": reply["iterations"], "seconds": reply["seconds"],
        "hashes_per_second": reply["hashes_per_second"],
        "issue": issue, "comment": comment, "observed_at": observed_at,
    }
    return validate_receipt({**record, "id": fingerprint(record)})


def validate_receipt(receipt):
    body = {key: value for key, value in receipt.items() if key != "id"}
    if receipt.get("id") != fingerprint(body) or receipt.get("schema") != 1:
        raise ValueError("Phone receipt identity differs")
    if receipt.get("transport") != "private_github_worker" or any(
        type(receipt.get(key)) is not int or receipt[key] < 1 for key in ("issue", "comment")
    ):
        raise ValueError("Phone receipt is missing its GitHub provenance")
    if not re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", receipt.get("observed_at", "")):
        raise ValueError("Phone receipt is missing its observation time")
    if receipt.get("status") == "worker_reported" and receipt.get("task") == "sha256_benchmark":
        n = receipt.get("iterations")
        seconds = receipt.get("seconds")
        rate = receipt.get("hashes_per_second")
        if (type(n) is not int or not 1 <= n <= 1000000 or not number(seconds, 300)
                or not number(rate, 1000000000) or abs(rate * seconds - n) > max(1, n * .01)):
            raise ValueError("Phone reported an inconsistent SHA-256 benchmark")
    elif (receipt.get("status"), receipt.get("task")) == ("digest_verified", "receipt_digest"):
        if not valid_id(receipt.get("sha256")) or not valid_id(receipt.get("request_id")):
            raise ValueError("Phone digest response lacks a content and request identity")
    else:
        raise ValueError("Unknown phone task or evidence level")
    return receipt


def digest_task(payload, nonce):
    if not 1 <= len(payload) <= MAX_PAYLOAD or not valid_id(nonce):
        raise ValueError("Invalid phone receipt challenge")
    return {"protocol": 2, "task": "receipt_digest", "nonce": nonce,
            "payload_b64": base64.b64encode(payload).decode(), "expected_sha256": sha256(payload).hexdigest()}


def digest_receipt(task, reply, issue, comment, observed_at):
    encoded = task.get("payload_b64")
    if not isinstance(encoded, str) or len(encoded) > 4 * ((MAX_PAYLOAD + 2) // 3):
        raise ValueError("Receipt challenge is missing or oversized")
    payload = base64.b64decode(encoded, validate=True)
    if digest_task(payload, task.get("nonce")) != task:
        raise ValueError("Receipt challenge does not match the declared bytes and digest")
    expected = {"protocol": 2, "task": "receipt_digest", "request_id": fingerprint(task),
                "status": "SUCCESS", "sha256": task["expected_sha256"], "bytes": len(payload)}
    if expected != reply or type(reply.get("bytes")) is not int:
        raise ValueError("The worker response does not match this receipt challenge")
    record = {
        "schema": 1, "status": "digest_verified", "task": "receipt_digest",
        "transport": "private_github_worker", "request_id": expected["request_id"],
        "sha256": expected["sha256"], "issue": issue, "comment": comment, "observed_at": observed_at,
    }
    return validate_receipt({**record, "id": fingerprint(record)})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("challenge").add_argument("receipt", type=Path)
    verify = commands.add_parser("verify")
    verify.add_argument("--task", type=Path, required=True)
    verify.add_argument("--reply", type=Path, required=True)
    verify.add_argument("--issue", type=int, required=True)
    verify.add_argument("--comment", type=int, required=True)
    verify.add_argument("--observed-at", required=True)
    args = parser.parse_args()
    if args.command == "challenge":
        with args.receipt.open("rb") as stream:
            result = digest_task(stream.read(MAX_PAYLOAD + 1), secrets.token_hex(32))
    else:
        result = digest_receipt(json.loads(args.task.read_text()), json.loads(args.reply.read_text()),
                                args.issue, args.comment, args.observed_at)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
