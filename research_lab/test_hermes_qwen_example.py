import json
import sys
import tempfile
import unittest
from contextlib import nullcontext
from pathlib import Path
from unittest.mock import patch

from hermes_qwen_example import main, verified_source


class CodingReplyTests(unittest.TestCase):
    def test_prepared_submission_requires_the_brief_and_a_complete_response(self):
        source = "def plan_runs(jobs, memory_limit):\n    return []"
        result = {"completed": True, "api_calls": 1, "final_response": json.dumps({"source": source})}
        saved, evidence, error = verified_source(result, ["brief"], "prepared", 1.0)
        self.assertEqual(saved, source + "\n")
        self.assertEqual(evidence["qwen_calls"], 1)
        self.assertIsNone(error)

        cases = (
            (result, [], "prepared"),
            (result, ["brief"], "interactive"),
            (dict(result, completed=False), ["brief"], "prepared"),
            (dict(result, final_response=json.dumps({"source": source, "extra": True})),
             ["brief"], "prepared"),
        )
        for reply, reads, mode in cases:
            with self.subTest(reply=reply, reads=reads, mode=mode):
                saved, _, error = verified_source(reply, reads, mode, 1.0)
                self.assertEqual(saved, "")
                self.assertIsNotNone(error)

    def test_entry_point_uses_grader_feedback_for_one_interactive_repair(self):
        source = "def plan_runs(jobs, memory_limit):\n    return []\n"
        verdicts = [
            {"passed": 58, "total": 59, "failures": ["Dependency ordering"]},
            {"passed": 59, "total": 59, "failures": []},
        ]
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.object(sys, "argv", ["example", "--output", tmp, "--read-mode", "prepared"]),
            patch("hermes_qwen_example.subprocess.run"),
            patch("hermes_qwen_example.local_hermes_profile", return_value=nullcontext(65536)),
            patch("hermes_qwen_example.grade", side_effect=verdicts),
            patch("hermes_qwen_example.generate_source", return_value=(source, {}, None)) as generate,
        ):
            self.assertEqual(main(), 0)
            report = json.loads((Path(tmp) / "coding-example.json").read_text())
        self.assertTrue(report["passed"])
        self.assertEqual([call.args[2] for call in generate.call_args_list], ["prepared", "interactive"])
        self.assertEqual(generate.call_args.args[1], {
            "grader_feedback": ["Dependency ordering"], "previous_source": source,
        })


if __name__ == "__main__":
    unittest.main()
