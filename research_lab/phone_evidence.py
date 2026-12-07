"""Check the limited evidence returned by the separate Android GitHub worker."""

import math
import re

from pipeline_ledger import fingerprint, valid_id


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
