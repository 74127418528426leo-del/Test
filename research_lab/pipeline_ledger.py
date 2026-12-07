"""Immutable, bounded JSON records on the Puppy50 draft's evidence branch."""

import base64
import hashlib
import json
import os
import re
import time
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import Request, urlopen

REPOSITORY = "74127418528426leo-del/Test"
BRANCH = "puppy50-agent-ledger-20261207"
MAX_BYTES = 65536
KINDS = {"checkpoints", "runs", "experiments", "experiment-attempts", "qualifications", "phone-receipts"}


def canonical(record):
    return json.dumps(record, ensure_ascii=True, allow_nan=False, sort_keys=True, separators=(",", ":")).encode()


def fingerprint(record):
    return hashlib.sha256(canonical(record)).hexdigest()


def valid_id(value):
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None


class Ledger:
    def __init__(self, token):
        if not token or os.environ.get("GITHUB_REPOSITORY") != REPOSITORY:
            raise ValueError("The Puppy50 draft ledger requires the repository's Actions token")
        self.token = token

    def _call(self, method, kind, key, body=None):
        if kind not in KINDS or not valid_id(key):
            raise ValueError("Invalid ledger record address")
        path = f"pipeline-ledger/{kind}/{key}.json"
        address = f"https://api.github.com/repos/{REPOSITORY}/contents/{path}"
        if method == "GET":
            address += f"?ref={quote(BRANCH)}"
        request = Request(address, method=method, data=canonical(body) if body is not None else None, headers={
            "Accept": "application/vnd.github+json", "Authorization": f"Bearer {self.token}",
            "X-GitHub-Api-Version": "2022-11-28", "Content-Type": "application/json",
            "User-Agent": "Puppy50-pipeline-ledger",
        })
        with urlopen(request, timeout=15) as response:
            return json.loads(response.read(4 * MAX_BYTES))

    def read(self, kind, key):
        try:
            response = self._call("GET", kind, key)
        except HTTPError as error:
            if error.code == 404:
                return None
            raise
        if response.get("encoding") != "base64" or response.get("size", MAX_BYTES + 1) > MAX_BYTES:
            raise ValueError("Unexpected ledger content format or size")
        raw = base64.b64decode(response["content"])
        if len(raw) > MAX_BYTES:
            raise ValueError("Oversized ledger record")
        return json.loads(raw)

    def put_once(self, kind, key, record):
        raw = canonical(record) + b"\n"
        if len(raw) > MAX_BYTES:
            raise ValueError("Oversized ledger record")
        for attempt in range(3):
            old = self.read(kind, key)
            if old is not None:
                return old
            try:
                self._call("PUT", kind, key, {
                    "message": f"Record Puppy50 {kind} evidence [skip ci]", "branch": BRANCH,
                    "content": base64.b64encode(raw).decode(),
                })
                return record
            except HTTPError as error:
                if error.code not in (409, 422) or attempt == 2:
                    raise
                time.sleep(attempt + 1)
        raise AssertionError("unreachable")
