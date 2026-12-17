#!/usr/bin/env python3
"""Plan a Qwen image prompt and verify the renderer's PNG."""

import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageStat

from hermes_qwen_media import plan_media
from hermes_qwen_runtime import MODEL, local_hermes_profile


IMAGE_MODEL = "Qwen/Qwen-Image-2.1-Turbo"
SEED = 8122026
WIDTH = 1024
HEIGHT = 768
BRIEF = {
    "subject": "One immense heavenly throne assembly: radiant enthroned figure in white, crystalline celestial palace, countless worshippers facing the throne, majestic winged guardians, vast formations of airborne angels in gold armor with luminous swords and shields.",
    "composition": "Ultra-wide cinematic panorama, from a low human eye-level viewpoint. Central aisle leads to distant elevated throne, crowds across the foreground and middle ground, huge arching architecture, angels flying across both sides and high above. Keep throne visually supreme; angels are secondary. Strong depth, coherent perspective, complete wings, no repeated identical figures.",
    "art_direction": "Photoreal cinematic biblical fantasy, intricate feathers, engraved gold armor, flowing ivory robes, luminous crystal, dark charcoal storm clouds contrasting with soft silver-white and warm gold rays, richly detailed textures and natural atmospheric perspective.",
    "constraints": "Preserve readable details rather than clipping all highlights. One coherent environment, no suburban houses, no modern objects, no text, no logos. Wide horizontal composition with no important subject at the edges."
}


def plan_image():
    return plan_media(
        BRIEF, medium="image", target="Qwen-Image",
        direction="Prioritize the panorama composition.",
    )


def verified_sha256(output):
    with Image.open(output) as image:
        if image.format != "PNG" or image.size != (WIDTH, HEIGHT):
            raise ValueError(f"Expected a {WIDTH}x{HEIGHT} PNG")
        if max(ImageStat.Stat(image.convert("RGB")).stddev) < 8:
            raise ValueError("Image output appears blank")
    return hashlib.sha256(output.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("plan", "verify"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    out = args.output
    out.mkdir(parents=True, exist_ok=True)
    receipt = out / "image-example.json"
    if args.stage == "plan":
        report = {
            "passed": False, "planning_model": MODEL, "image_model": IMAGE_MODEL,
            "backend": "stable-diffusion.cpp CPU", "seed": SEED, "width": WIDTH, "height": HEIGHT,
        }
        with local_hermes_profile():
            report.update(plan_image())
        print(f"Image prompt ready after {report['qwen_calls']} Qwen calls", flush=True)
    else:
        report = json.loads(receipt.read_text(encoding="utf-8"))
        if report.get("tool_reads") != ["brief"] or report.get("qwen_calls", 0) < 2:
            raise ValueError("Missing verified prompt-planning evidence")
        report["sha256"] = verified_sha256(out / "puppy50-qwen-image.png")
        report["passed"] = True
        print(f"Verified Qwen image {WIDTH}x{HEIGHT} on CPU", flush=True)
    receipt.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(main())
