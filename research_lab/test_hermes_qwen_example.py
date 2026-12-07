import json
import unittest

from hermes_qwen_example import verified_source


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


if __name__ == "__main__":
    unittest.main()
