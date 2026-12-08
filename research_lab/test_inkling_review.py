import json
import unittest
from unittest.mock import patch

from hermes_qwen_qualification import batch
from hermes_qwen_review import expected_review
from inkling_review import DECISION_GRAMMAR, review_case, result_matches
from pipeline_routing import CODER, inkling_enabled, route


class InklingReviewTests(unittest.TestCase):
    def test_full_pipeline_can_add_a_review_without_reassigning_qwen(self):
        self.assertTrue(inkling_enabled("full", True))
        self.assertFalse(inkling_enabled("full", False))
        self.assertFalse(inkling_enabled("image", True))
        self.assertEqual(route("full")["model"], CODER)
        self.assertTrue(inkling_enabled("inkling-review", False))
        self.assertEqual(route("inkling-review")["task"], "facts")
        self.assertIsNone(route("inkling-review")["model"])

    def test_review_receives_observations_and_checks_the_answer(self):
        inputs = {"latest": batch("baseline", 4, 5.0, True),
                  "best": batch("unreplicated", 4, 4.7, True)}
        expected = {view: expected_review(values) for view, values in inputs.items()}
        correct = json.dumps({view: facts["next_step"] for view, facts in expected.items()})
        simulated = {"content": correct, "stop_type": "eos"}
        with patch("inkling_review.request", return_value=simulated) as send:
            self.assertTrue(review_case(inputs)["passed"])
        path, request = send.call_args.args
        self.assertEqual(path, "/completion")
        self.assertEqual(request["grammar"], DECISION_GRAMMAR)
        evidence = request["prompt"].split("<|message_user|><|content_text|>")[1].split("<|end_message|>")[0]
        observations = json.loads(evidence)
        self.assertEqual(observations["latest"]["complete_batch_worst_seconds"], 5.0)
        self.assertEqual(observations["best"]["complete_batch_worst_seconds"], 4.7)
        self.assertTrue(observations["latest"]["vm_gate_passed"])
        simulated.update(stop_type="limit", content=correct[:-1])
        with patch("inkling_review.request", return_value=simulated):
            self.assertFalse(review_case(inputs)["passed"])

    def test_partial_boots_keep_observations_without_qualifying_the_time(self):
        inputs = {"latest": batch("partial", 1, 10.4), "best": batch(None, 0, None)}
        with patch("inkling_review.request", return_value={"content": '{"latest":"measure","best":"measure"}'}) as send:
            checked = review_case(inputs)
        data = send.call_args.args[1]["prompt"].split("<|message_user|><|content_text|>")[1].split("<|end_message|>")[0]
        self.assertIsNone(json.loads(data)["latest"]["complete_batch_worst_seconds"])
        self.assertIsNone(json.loads(data)["latest"]["vm_gate_passed"])
        self.assertEqual(checked["expected"]["latest"]["worst_seconds"], 10.4)
        self.assertTrue(checked["passed"])

    def test_rejects_wrong_decisions_and_unrequested_output(self):
        expected = {"latest": {"candidate": "trial", "worst_seconds": 1, "next_step": "replicate"}}
        self.assertFalse(result_matches('{"latest":"replicate","extra":true}', expected))
        self.assertFalse(result_matches('{"latest":"verified"}', expected))
        self.assertFalse(result_matches("incomplete response", expected))
