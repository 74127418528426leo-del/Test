"""Plan a video with Hermes and local Qwen. Check actual decoded frames separately."""
import argparse
import hashlib
import json
import statistics
import subprocess
from fractions import Fraction
from pathlib import Path

from hermes_qwen_media import plan_media
from hermes_qwen_runtime import MODEL, local_hermes_profile

WAN = "FastVideo/FastWan2.2-TI2V-5B-FullAttn-Diffusers"
PROFILE = dict(width=288, height=512, frames=49, fps=10, steps=3, seed=72183)


def make_plan(response):
    prompt = response["prompt"]
    if (not isinstance(prompt, str) or not 40 <= len(prompt.strip()) <= 1100
            or response.get("tool_reads") != ["brief"]
            or type(response.get("qwen_calls")) is not int or response["qwen_calls"] < 2):
        raise ValueError("Missing a valid Hermes + Qwen video plan")
    prompt = " ".join(prompt.split())
    if len(prompt) < 40 or any(c in prompt for c in "<>\x00") or "##[" in prompt or "::" in prompt:
        raise ValueError("Unsupported prompt markup")
    return dict(status="planned", planning_model=MODEL, video_model=WAN,
                tool_reads=["brief"], qwen_calls=response["qwen_calls"],
                prompt=prompt, **PROFILE)


def h3_request(plan):
    # A request document only. The free job never submits a metered request.
    return {"model": "MiniMax-H3", "content": [{"type": "text", "text": plan["prompt"]}],
            "resolution": "768P", "duration": 5, "ratio": "9:16"}


def verify(path):
    data = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_streams", "-of", "json", str(path)
    ], timeout=20))
    stream, = [s for s in data["streams"] if s["codec_type"] == "video"]
    w, h = stream["width"], stream["height"]
    fps = Fraction(stream["avg_frame_rate"])
    if (w, h, fps, stream["codec_name"]) != (PROFILE["width"], PROFILE["height"], PROFILE["fps"], "h264"):
        raise ValueError("Unexpected MP4 format or dimensions")
    pixels = subprocess.check_output([
        "ffmpeg", "-v", "error", "-xerror", "-i", str(path), "-an",
        "-vf", "scale=45:80,format=gray", "-vsync", "0", "-f", "rawvideo", "-"
    ], timeout=30)
    size = 45 * 80
    if len(pixels) != size * PROFILE["frames"]:
        raise ValueError("Missing frames")
    frames = [pixels[i:i+size] for i in range(0, len(pixels), size)]
    contrast = statistics.median(statistics.pstdev(f) for f in frames)
    motion = [sum(abs(a-b) for a, b in zip(s, t))/size for s, t in zip(frames, frames[1:])]
    if contrast < 6 or statistics.median(motion) < 0.45 or len(set(frames)) < 0.8 * len(frames):
        raise ValueError("Blank, frozen or repetitive output")
    return dict(status="decoded", decoder="TAEHV taew2_2", decoded_frames=len(frames), distinct_samples=len(set(frames)),
                duration_s=round(len(frames)/float(fps), 3), median_luma_delta=round(statistics.median(motion),3),
                median_contrast=round(contrast, 3), sha256=hashlib.sha256(path.read_bytes()).hexdigest())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("plan", "verify"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    out = args.output
    out.mkdir(exist_ok=True, parents=True)
    receipt = out / "video-plan.json"
    if args.stage == "plan":
        brief = json.loads(Path(__file__).with_name("video_brief.json").read_text())
        with local_hermes_profile():
            result = plan_media(brief, medium="video", target="text-to-video",
                                direction="Describe the scene, subject motion, light and camera in one unbroken shot.")
        plan = make_plan(result)
        receipt.write_text(json.dumps(plan, indent=2) + "\n")
        (out/"minimax-h3-request.json").write_text(json.dumps(h3_request(plan), indent=2) + "\n")
        print("VIDEO_PLAN", json.dumps(plan), flush=True)
    else:
        plan = json.loads(receipt.read_text())
        if plan != make_plan(plan):
            raise ValueError("Plan changed before verification")
        report = {**plan, **verify(out/"Galilee_FastWan.mp4")}
        (out/"video-check.json").write_text(json.dumps(report, indent=2) + "\n")
        print("VIDEO_CHECK", json.dumps(report))


if __name__ == "__main__":
    main()
