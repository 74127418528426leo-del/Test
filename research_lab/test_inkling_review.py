import json
import unittest
from unittest.mock import patch

from hermes_qwen_qualification import batch
from hermes_qwen_review import expected_review
from inkling_review import MEASURE, decode_reply, matches_decisions, review_case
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
        self.assertEqual(request["grammar"].splitlines()[0].split().count("decision"), 2)
        evidence = request["prompt"].split("<|message_user|><|content_text|>")[1].split("<|end_message|>")[0]
        self.assertEqual(json.loads(evidence), inputs)
        simulated.update(stop_type="limit", content=correct[:-1])
        with patch("inkling_review.request", return_value=simulated):
            self.assertFalse(review_case(inputs)["passed"])

    def test_partial_boots_keep_observations_without_qualifying_the_time(self):
        inputs = {"latest": batch("partial", 1, 10.4), "best": batch("complete", 4, 4.7, True)}
        with patch("inkling_review.request", return_value={"content": '{"latest":"measure","best":"replicate"}'}) as send:
            checked = review_case(inputs)
        request = send.call_args.args[1]
        data = request["prompt"].split("<|message_user|><|content_text|>")[1].split("<|end_message|>")[0]
        self.assertIsNone(json.loads(data)["latest"]["worst_seconds"])
        self.assertIn(MEASURE, request["grammar"].splitlines()[0])
        self.assertEqual(checked["expected"]["latest"]["worst_seconds"], 10.4)
        self.assertTrue(checked["passed"])

    def test_two_incomplete_views_use_the_measurement_gate_without_inference(self):
        inputs = {"latest": batch("partial", 1, 10.4), "best": batch(None, 0, None)}
        with patch("inkling_review.request") as send:
            checked = review_case(inputs)
        send.assert_not_called()
        self.assertTrue(checked["passed"])
        self.assertEqual(checked["review_source"], "measurement_gate")
        self.assertEqual(checked["expected"]["latest"]["next_step"], "measure")

    def test_a_disagreement_gets_one_isolated_retry_for_that_view(self):
        inputs = {"latest": batch("at-limit", 4, 5.0, True), "best": batch("gate-failed", 4, 4.8)}
        pair = {"content": '{"latest":"optimize","best":"optimize"}'}
        with patch("inkling_review.request", side_effect=[pair, {"content": '"diagnose"'}]) as send:
            checked = review_case(inputs)
        self.assertTrue(checked["passed"])
        self.assertEqual(checked["model_calls"], 2)
        self.assertEqual(set(checked["repairs"]), {"best"})
        retry = send.call_args.args[1]["prompt"].split("<|message_user|><|content_text|>")[1].split("<|end_message|>")[0]
        self.assertEqual(json.loads(retry), {"time_below_five": True,
                                            "functional_checks_passed": False, "independently_verified": False})
        with patch("inkling_review.request", side_effect=[pair, {"content": '"optimize"'}]) as send:
            self.assertFalse(review_case(inputs)["passed"])
            self.assertEqual(send.call_count, 2)

    def test_rejects_wrong_decisions_and_unrequested_output(self):
        expected = {"latest": {"candidate": "trial", "worst_seconds": 1, "next_step": "replicate"}}
        self.assertFalse(matches_decisions(decode_reply('{"latest":"replicate","extra":true}'), expected))
        self.assertFalse(matches_decisions(decode_reply('{"latest":"verified"}'), expected))
        self.assertFalse(matches_decisions(decode_reply("incomplete response"), expected))
