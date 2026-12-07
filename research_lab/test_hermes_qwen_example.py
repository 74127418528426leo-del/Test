import json
import sys
import tempfile
import unittest
from contextlib import nullcontext
from pathlib import Path
from unittest.mock import patch

from hermes_qwen_example import main, verified_source


class CodingReplyTests(unittest.TestCase):
    def test_submission_requires_the_brief_and_a_complete_response(self):
        source = "def plan_runs(jobs, memory_limit):\n    return []"
        result = {"completed": True, "api_calls": 2, "final_response": json.dumps({"source": source})}
        saved, evidence, error = verified_source(result, ["brief"], 1.0)
        self.assertEqual(saved, source + "\n")
        self.assertEqual(evidence["qwen_calls"], 2)
        self.assertIsNone(error)

        cases = (
            (result, []),
            (dict(result, api_calls=1), ["brief"]),
            (dict(result, completed=False), ["brief"]),
            (dict(result, final_response=json.dumps({"source": source, "extra": True})), ["brief"]),
        )
        for reply, reads in cases:
            with self.subTest(reply=reply, reads=reads):
                saved, _, error = verified_source(reply, reads, 1.0)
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
            patch.object(sys, "argv", ["example", "--output", tmp]),
            patch("hermes_qwen_example.subprocess.run"),
            patch("hermes_qwen_example.local_hermes_profile", return_value=nullcontext(65536)),
            patch("hermes_qwen_example.grade", side_effect=verdicts),
            patch("hermes_qwen_example.generate_source", return_value=(source, {}, None)) as generate,
        ):
            self.assertEqual(main(), 0)
            report = json.loads((Path(tmp) / "coding-example.json").read_text())
        self.assertTrue(report["passed"])
        self.assertEqual(generate.call_count, 2)
        self.assertEqual(generate.call_args_list[0].args[1], {})
        self.assertEqual(generate.call_args.args[1], {
            "grader_feedback": ["Dependency ordering"], "previous_source": source,
        })


if __name__ == "__main__":
    unittest.main()
