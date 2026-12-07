#!/usr/bin/env python3
"""Render a prepared image prompt with the public, quota-limited Qwen Turbo GPU demo."""

import argparse
import hashlib
import io
import json
import os
import re
import time
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
from uuid import uuid4

from PIL import Image, ImageStat


SPACE = "hugging-apps/qwen-qwen-image-2-1-turbo"
SPACE_REVISION = "75660854b565a39386dfa9d30d7e08680eb2fc4a"
HOST = "https://hugging-apps-qwen-qwen-image-2-1-turbo.hf.space"
MODEL = "Qwen/Qwen-Image-2.1-Turbo"
SIZE = (1216, 896)
MAX_IMAGE_BYTES = 16 * 1024 * 1024
DEFAULT_PROMPT = Path(__file__).with_name("pipeline_image_prompt.txt")


class ZeroGPUQuotaExceeded(RuntimeError):
    pass


def call_gpu(prompt, seed):
    metadata_url = f"https://huggingface.co/api/spaces/{SPACE}"
    with urlopen(metadata_url, timeout=20) as response:
        metadata = json.load(response)
    runtime = metadata.get("runtime", {})
    hardware = runtime.get("hardware", {}).get("current", "")
    if runtime.get("sha") != SPACE_REVISION or metadata.get("host") != HOST:
        raise RuntimeError("The public GPU demo has changed. Review its model and API before rendering.")
    if runtime.get("stage") != "RUNNING" or not hardware or not hardware.startswith("zero-"):
        raise RuntimeError("The public ZeroGPU demo is unavailable")

    endpoint = f"{HOST}/gradio_api/call/generate"
    payload = {"data": [prompt, [], seed, 1024, "4:3"], "session_hash": uuid4().hex}
    request = Request(endpoint, json.dumps(payload).encode(), {"Content-Type": "application/json"})
    started = time.monotonic()
    with urlopen(request, timeout=25) as response:
        event_id = json.load(response)["event_id"]
    if not re.fullmatch(r"[0-9a-f]{32}", event_id):
        raise RuntimeError("The public demo returned an invalid request identifier")

    event = None
    with urlopen(f"{endpoint}/{event_id}", timeout=30) as response:
        for raw_line in response:
            line = raw_line.decode().strip()
            if line.startswith("event:"):
                event = line.removeprefix("event:").strip()
            if not line.startswith("data:"):
                continue
            data = line.removeprefix("data:").strip()
            if event == "error":
                try:
                    details = json.loads(data)
                except ValueError:
                    details = None
                if isinstance(details, dict) and details.get("title") == "ZeroGPU quota exceeded":
                    raise ZeroGPUQuotaExceeded("Hugging Face rejected the render because the ZeroGPU quota was exhausted")
                raise RuntimeError(f"Public ZeroGPU request ended with an error ({data[:400]})")
            if event == "complete":
                file_data = json.loads(data)[0]
                return file_data["url"], round(time.monotonic() - started, 3), hardware
    raise RuntimeError("The public GPU demo closed the request before returning an image")


def render_inputs(prepared_prompt, seed):
    prompt = prepared_prompt.strip()
    source = "operator" if prompt else "preset"
    if not prompt:
        prompt = DEFAULT_PROMPT.read_text(encoding="utf-8").strip()
    if not 40 <= len(prompt) <= 1100:
        raise ValueError("The image prompt must contain 40–1100 characters")
    if type(seed) is not int or not 0 <= seed < 2**31:
        raise ValueError("The seed must be an integer from 0 to 2147483647")
    return prompt, source


def image_key(prepared_prompt, seed):
    prompt, source = render_inputs(prepared_prompt, seed)
    inputs = (prompt, source, seed, MODEL, SPACE_REVISION, SIZE,
              hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    return "puppy50-image-" + hashlib.sha256(json.dumps(inputs).encode()).hexdigest()


def reuse_image(out, prepared_prompt, seed):
    started = time.monotonic()
    receipt = out / "image-example.json"
    path = out / "puppy50-qwen-image.png"
    if not (receipt.is_file() and path.is_file()):
        return False
    prompt, source = render_inputs(prepared_prompt, seed)
    try:
        saved = json.loads(receipt.read_text(encoding="utf-8"))
        if (saved.get("passed") is not True or saved.get("status") != "rendered"
                or saved.get("image_model") != MODEL or saved.get("space_revision") != SPACE_REVISION
                or saved.get("prompt") != prompt or saved.get("prompt_source") != source
                or saved.get("seed") != seed or saved.get("render_key") != image_key(prepared_prompt, seed)
                or path.stat().st_size > MAX_IMAGE_BYTES
                or hashlib.sha256(path.read_bytes()).hexdigest() != saved.get("sha256")):
            raise ValueError("Restored image identity or checksum differed")
        with Image.open(path) as image:
            if image.size != SIZE or image.format != "PNG":
                raise ValueError("Restored image has the wrong size or format")
            image.verify()
    except (OSError, ValueError, KeyError, TypeError):
        print("The restored image could not be verified. Requesting a fresh render.")
        path.unlink(missing_ok=True)
        receipt.unlink(missing_ok=True)
        return False
    saved.update(status="reused", original_gpu_request_seconds=saved["gpu_request_seconds"],
                 gpu_request_seconds=0, render_stage_seconds=round(time.monotonic() - started, 3))
    receipt.write_text(json.dumps(saved, indent=2) + "\n", encoding="utf-8")
    print("Reused a verified PNG for the same prompt, seed, and model.")
    return True


def render(out, prepared_prompt, seed):
    prompt, source = render_inputs(prepared_prompt, seed)

    out.mkdir(parents=True, exist_ok=True)
    receipt = out / "image-example.json"

    started = time.monotonic()
    url, request_seconds, hardware = call_gpu(prompt, seed)
    parsed = urlsplit(url)
    if (
        parsed.scheme != "https" or parsed.netloc != urlsplit(HOST).netloc
        or not parsed.path.startswith("/gradio_api/file=")
    ):
        raise RuntimeError("The public demo returned an unexpected image URL")
    with urlopen(url, timeout=25) as response:
        raw = response.read(MAX_IMAGE_BYTES + 1)
    if len(raw) > MAX_IMAGE_BYTES:
        raise ValueError("The public demo returned an oversized image")

    output = out / "puppy50-qwen-image.png"
    with Image.open(io.BytesIO(raw)) as image:
        if image.size != SIZE or max(ImageStat.Stat(image.convert("RGB")).stddev) < 8:
            raise ValueError(f"Expected a nonblank {SIZE[0]}x{SIZE[1]} image")
        if image.format == "PNG":
            output.write_bytes(raw)
        else:
            image.save(output, format="PNG")
    with Image.open(output) as image:
        image.verify()
    report = dict(
        image_model=MODEL,
        prompt=prompt,
        prompt_source=source,
        text_model_calls=0,
        seed=seed,
        backend="Hugging Face public ZeroGPU Space",
        space=SPACE,
        space_revision=SPACE_REVISION,
        space_hardware=hardware,
        steps=8,
        width=SIZE[0],
        height=SIZE[1],
        gpu_request_seconds=request_seconds,
        render_stage_seconds=round(time.monotonic() - started, 3),
        sha256=hashlib.sha256(output.read_bytes()).hexdigest(),
        render_key=image_key(prepared_prompt, seed),
        origin_run_id=os.environ.get("GITHUB_RUN_ID"),
        status="rendered",
        passed=True,
    )
    receipt.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Verified {SIZE[0]}x{SIZE[1]} Qwen Turbo image. GPU request took {request_seconds:.2f}s.")


def write_failure(output, seed, reason):
    output.mkdir(parents=True, exist_ok=True)
    report = {
        "image_model": MODEL,
        "space": SPACE,
        "space_revision": SPACE_REVISION,
        "seed": seed,
        "text_model_calls": 0,
        "status": "blocked" if reason in {"quota_exhausted", "rate_limited"} else "failed",
        "reason": reason,
        "passed": False,
    }
    (output / "image-example.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--cache-key", action="store_true")
    parser.add_argument("--reuse", action="store_true")
    args = parser.parse_args()
    try:
        prompt = os.environ.get("P50_IMAGE_PROMPT", "")
        if args.cache_key:
            print(image_key(prompt, args.seed))
            return
        if args.reuse and reuse_image(args.output, prompt, args.seed):
            return
        render(args.output, prompt, args.seed)
    except ZeroGPUQuotaExceeded as error:
        write_failure(args.output, args.seed, "quota_exhausted")
        parser.exit(1, f"{error}.\n")
    except HTTPError as error:
        write_failure(args.output, args.seed, "rate_limited" if error.code == 429 else "http_error")
        parser.exit(1, f"Free GPU request failed with HTTP {error.code}.\n")
    except (RuntimeError, ValueError, OSError, KeyError) as error:
        write_failure(args.output, args.seed, "render_error")
        parser.exit(1, f"Free GPU render failed: {error}\n")


if __name__ == "__main__":
    main()
