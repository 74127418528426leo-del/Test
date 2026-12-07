import json
import unittest
from copy import deepcopy

from hermes_qwen_review import boot_batches, expected_review
from pipeline_ledger import REPOSITORY
from reviewed_experiment import BASE_ISO, BOOTS, measured_result, propose, validate_approval


class ReviewedExperimentTests(unittest.TestCase):
    def setUp(self):
        revision = self.revision = "a" * 40
        history = []
        for number, level, seconds in [(1, 2, 8.8), (2, 2, 9.1), (3, 4, 10.2)]:
            history.append({
                "candidate_id": f"nice-11_zstd{level}", "run_id": str(number),
                "iso_sha256": "f" * 64, "frames": dict.fromkeys(BOOTS, seconds),
                "post_eject_http200_by_boot": dict.fromkeys(BOOTS, True), "vm_passed": False,
            })
        self.state = {"history": history, "vm_goal_verified": False}
        self.review = {"state_revision": revision, "source_repository": REPOSITORY,
                       "passed": True, "reviews": {}}
        for name, batch in boot_batches(self.state).items():
            expected = expected_review(batch)
            self.review["reviews"][name] = {
                "observed_batch": batch, "expected_review": expected,
                "model_reply": json.dumps(expected), "passed": True,
            }

    def test_different_or_stale_proposal_cannot_be_run(self):
        proposal = propose(self.state, self.review, self.revision, "100")
        self.assertEqual(proposal["candidate"]["nice"], proposal["control"]["nice"])
        self.assertEqual((proposal["candidate"]["zstd"], proposal["control"]["zstd"]), (2, 4))
        envelope = {"decision": "approved", "proposal": proposal, "review": self.review}
        self.assertEqual(validate_approval(envelope, self.state, self.revision), proposal)
        with self.assertRaises(ValueError):
            validate_approval(envelope, self.state, "b" * 40)
        tampered = deepcopy(envelope)
        tampered["proposal"]["candidate"]["nice"] = -10
        with self.assertRaises(ValueError):
            validate_approval(tampered, self.state, self.revision)

    def test_outcome_requires_complete_matched_functional_evidence(self):
        proposal = propose(self.state, self.review, self.revision, "100")
        control = dict.fromkeys(BOOTS, 9.0)
        candidate = dict.fromkeys(BOOTS, 8.7)
        report = {
            "sha256": "a" * 64, "first_visible_Firefox_frame_seconds": candidate,
            "checksum_verified_whole_root_in_RAM_all_four": True, "virtual_CD_removed_after_RAM_all_four": True,
            "original_Zstd_root_and_full_RAM_recovery_preserved": True,
            "real_browser_HTTP200_receipts_after_CD_removal": 4,
            "matched_compression_control": {
                "base_iso_sha256": BASE_ISO, "fixed_firefox_nice": -11, "fixed_prefetch_mib": 256,
                "candidate_zstd_level": 2, "reference_zstd_level": 4, "paired_run_id": "101",
                "control_and_candidate_functional": True, "shared_cpio_sha256": "c" * 64,
                "reference_iso_sha256": "b" * 64, "candidate_iso_sha256": "a" * 64,
                "candidate_frame_seconds": candidate, "control_frame_seconds": control,
            },
        }
        result = measured_result(proposal, report, "101")
        self.assertEqual(result["mean_seconds_saved"], 0.3)
        self.assertTrue(result["replication_required"])
        self.assertFalse(result["all_candidate_boots_under_five"])
        with self.assertRaises(ValueError):
            measured_result(proposal, report, "102")
        report["matched_compression_control"]["control_frame_seconds"].pop("bios2")
        with self.assertRaises(ValueError):
            measured_result(proposal, report, "101")
