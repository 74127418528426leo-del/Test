"""Route Puppet50 tasks using verified capability and explicit budgets."""

from hashlib import sha256
from pathlib import Path

from pipeline_ledger import fingerprint

ROOT = Path(__file__).resolve().parent
SMALL = "Qwen3.5-4B"
CODER = "Qwen3.6-35B-A3B"
BOOT_CASES = {"recorded_history", "incomplete_history", "threshold_and_functional_checks", "replication"}
MODEL_WEIGHTS = {
    SMALL: "217002fa8008ef4fc6d548353a3aebef055a96e6ff8e0e2c0953ef8254a89c14",
    CODER: "2be7ef1ed7e1af8b10d3829102cf9a6c2bd5ddb64d675b4ece23a60799403d43",
}
HERMES_REVISION = "a6d60eda2aa6d0bf59189a79647ca8e35600a141"
LLAMA_SHA256 = "0bc1f091e8916102b6d8f2cf944233a620e90a0f856c72d0ce41150c65c2e72e"
REVIEW_FILES = (
    "hermes_qwen_review.py", "hermes_qwen_runtime.py",
    "hermes_skills/puppy50-progress/scripts/status.py",
)
ROUTES = {
    "full": "engineering", "engineering": "engineering",
    "image": "none", "facts": "facts", "boot-review": "boot-review", "boot-benchmark": "boot-review",
    "inkling-review": "facts",
}


def inkling_enabled(scope, requested):
    return scope == "inkling-review" or (requested and scope in {"full", "engineering", "boot-review"})


def code_digests(paths):
    return {path: sha256((ROOT / path).read_bytes()).hexdigest() for path in paths}


def runtime_identity(model):
    return {"model": model, "weights_sha256": MODEL_WEIGHTS[model],
            "hermes_revision": HERMES_REVISION, "llama_sha256": LLAMA_SHA256, "context_tokens": 65536}


def qualification_key():
    return fingerprint({
        "schema": 1, "capability": "prepared_boot_review", **runtime_identity(SMALL),
        "code": code_digests((*REVIEW_FILES, "hermes_qwen_qualification.py")),
    })


def small_qualified(evidence):
    if not isinstance(evidence, dict) or evidence.get("passed") is not True:
        return False
    cases = evidence.get("cases")
    return (
        evidence.get("key") == qualification_key() and evidence.get("runtime") == runtime_identity(SMALL)
        and isinstance(cases, dict) and set(cases) == BOOT_CASES
        and all(isinstance(v, dict) and v.get("passed") is True and type(v.get("calls")) is int and v["calls"] == 1
                for v in cases.values())
    )


def route(scope, model="auto", qualification=None):
    if scope not in ROUTES or model not in {"auto", *MODEL_WEIGHTS}:
        raise ValueError("Unsupported pipeline scope or model")
    task = ROUTES[scope]
    if task in {"none", "facts"}:
        return {"task": task, "model": None, "reason": "image_backend" if task == "none" else "deterministic_facts"}
    if model != "auto":
        return {"task": task, "model": model, "reason": "explicit_model"}
    if scope == "boot-review" and small_qualified(qualification):
        return {"task": task, "model": SMALL, "reason": "qualified_for_prepared_boot_review"}
    return {"task": task, "model": CODER, "reason": "verified_engineering_runtime"}
