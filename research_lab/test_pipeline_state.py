from copy import deepcopy
import json
import unittest

from hermes_qwen_review import boot_batches, expected_review
from phone_evidence import digest_receipt, digest_task, legacy_receipt, validate_receipt
from pipeline_checkpoints import identity, pack, verified_record
from pipeline_ledger import REPOSITORY, fingerprint
from pipeline_routing import BOOT_CASES, CODER, SMALL, qualification_key, route, runtime_identity


class PipelineStateTests(unittest.TestCase):
    def test_boot_review_route_requires_all_qualified_cases(self):
        evidence = {"key": qualification_key(), "runtime": runtime_identity(SMALL), "passed": True,
                    "cases": {case: {"passed": True, "calls": 1} for case in BOOT_CASES}}
        self.assertEqual(route("boot-review", qualification=evidence)["model"], SMALL)
        self.assertEqual(route("engineering", qualification=evidence)["model"], CODER)
        self.assertIsNone(route("facts", qualification=evidence)["model"])
        self.assertEqual(route("boot-benchmark", qualification=evidence)["model"], CODER)
        evidence["cases"]["replication"]["calls"] = 2
        self.assertEqual(route("boot-review", qualification=evidence)["model"], CODER)

    def test_review_checkpoint_requires_original_facts_model_and_digest(self):
        revision = "a" * 40
        state = {"history": [], "vm_goal_verified": False}
        report = {"source_repository": REPOSITORY, "state_revision": revision, "model": CODER,
                  "context_tokens": 65536, "passed": True, "reviews": {}}
        for view, batch in boot_batches(state).items():
            expected = expected_review(batch)
            report["reviews"][view] = {"passed": True, "observed_batch": batch,
                                        "expected_review": expected, "model_reply": json.dumps(expected)}
        manifest = identity("review", CODER, revision)
        record = pack(manifest, {"review.json": report}, {"run_id": "1"}, state)
        self.assertEqual(verified_record(record, manifest, state), record)
        with self.assertRaises(ValueError):
            verified_record(record, identity("review", CODER, "b" * 40), state)
        tampered = deepcopy(record)
        tampered["payload"]["review.json"]["reviews"]["latest"]["model_reply"] = "{}"
        with self.assertRaises(ValueError):
            verified_record(tampered, manifest, state)

    def test_phone_legacy_receipt_has_bounded_worker_reported_provenance(self):
        task = {"protocol": 1, "task": "sha256_benchmark", "iterations": 1000}
        reply = {"status": "SUCCESS", "iterations": 1000, "seconds": 0.025,
                 "hashes_per_second": 40000, "device": "discarded"}
        record = legacy_receipt(task, reply, 1, 1, "2026-12-07T17:00:00Z")
        self.assertEqual(record["status"], "worker_reported")
        self.assertNotIn("device", record)
        self.assertEqual(validate_receipt(record), record)
        with self.assertRaises(ValueError):
            legacy_receipt(task, {**reply, "iterations": 99}, 1, 1, record["observed_at"])

    def test_phone_digest_is_bound_to_the_exact_request_and_bytes(self):
        task = digest_task(b"pipeline receipt", "a" * 64)
        reply = {"protocol": 2, "task": "receipt_digest", "request_id": fingerprint(task),
                 "status": "SUCCESS", "sha256": task["expected_sha256"], "bytes": 16}
        receipt = digest_receipt(task, reply, 3, 1, "2026-12-07T17:00:00Z")
        self.assertEqual(receipt["status"], "digest_verified")
        with self.assertRaises(ValueError):
            digest_receipt({**task, "nonce": "b" * 64}, reply, 3, 1, receipt["observed_at"])
