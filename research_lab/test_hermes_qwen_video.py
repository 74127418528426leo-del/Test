"""Video unit tests. The CI integration job additionally decodes a real model sample."""
import json
import unittest
from unittest.mock import patch

from hermes_qwen_video import WAN, h3_request, make_plan, verify


class VideoTest(unittest.TestCase):
    def setUp(self):
        self.data = dict(prompt="A fishing boat sails across the Sea of Galilee at dawn.",
                         tool_reads=["brief"], qwen_calls=2)

    def test_dry_request(self):
        plan = make_plan(self.data)
        self.assertEqual(plan["status"], "planned")
        self.assertEqual(plan["video_model"], WAN)
        self.assertEqual(h3_request(plan), {
            "model": "MiniMax-H3", "content": [{"type": "text", "text": self.data["prompt"]}],
            "duration": 5, "resolution": "768P", "ratio": "9:16",
        })

    def test_planner_evidence(self):
        for override in ({"tool_reads":[]}, {"qwen_calls":True}, {"qwen_calls":1},
                         {"prompt":"x"}, {"prompt": "x"*1101}, {"prompt":"::warning::" + "x"*50}):
            with self.assertRaises(ValueError):
                make_plan({**self.data, **override})

    def test_reject_frozen_or_short(self):
        metadata = json.dumps(dict(streams=[dict(codec_type="video", codec_name="h264",
                                                  width=256, height=448, avg_frame_rate="12/1")]))
        for n in [60, 61]:
            with patch("subprocess.check_output", side_effect=[metadata, bytes(range(48))*84*n]):
                with self.assertRaises(ValueError):
                    verify("fixture.mp4")


if __name__ == "__main__":
    unittest.main()
