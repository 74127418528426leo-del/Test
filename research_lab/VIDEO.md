# Video tests with Hermes and Qwen

This branch adds a short text-to-video integration test to the existing media workflow. It runs only on public repositories and uses a standard Linux runner. No API key, stored credential, GPU runner, scheduler or private data is required. The scene description, prompt, logs and sample are public.

## How a run works

1. Hermes exposes one read-only tool for [the scene description](video_brief.json). Qwen3.5-4B runs on the CPU through the existing loopback llama.cpp server. It reads the description and writes the shot prompt.
2. The workflow stops the language model and removes its downloaded weights before loading the video model. The CPU script checks the download hashes and loads the [Q8_0 FastWan transformer](https://huggingface.co/Green-Sky/FastWan2.2-TI2V-5B-FullAttn-GGUF). It uses the multilingual UMT5 encoder and [TAEHV](https://github.com/madebyollin/taehv) for the Wan 2.2 5B decoder. This smaller decoder trades some fine detail for speed.
3. Stable-diffusion.cpp renders 49 frames in three sampling steps. The test uses a small 288 × 512 portrait canvas. FFmpeg encodes the frames as silent H.264 at 10 fps, or 4.9 seconds. There is no still-image animation or frame interpolation.
4. The checker decodes the resulting MP4, measures contrast and frame differences and records its SHA-256 hash. It rejects incomplete, blank and frozen videos. These tests measure file integrity and motion. Visual review still matters for subject fidelity, geometry and flicker.

## Running the test

On this branch, changing the scene JSON or video implementation triggers the existing [workflow](../.github/workflows/puppy50-hermes-qwen.yml). Keep the scene public and non-sensitive. This test uses a wooden fishing boat at sunrise. To repeat a run without edits, use **Re-run jobs** on the corresponding Actions run. The small test artifact expires after one day. The model files are temporary.

For repositories where the workflow is installed on the default branch, the manual task list also includes two video modes.

| Task | Output | Inference |
| --- | --- | --- |
| `cpu-video` | MP4, verification report and optional H3 request document | Qwen and FastWan run locally on the GitHub runner |
| `h3-plan` | Ready-to-review MiniMax H3 request in the run summary | Only Qwen runs. No billable request is sent |

The [H3 request format](https://platform.minimax.io/docs/api-reference/video-generation-v2-create) specifies a 5-second portrait clip at 768P. The request is a separate option. H3 weights are never downloaded, and the workflow cannot spend MiniMax credits. [MiniMax publishes restrictions on where its open weights may be used](https://design.minimax.io/h3).

### Local checks

From the repository root, with Python 3 and Bash installed, run

```sh
python3 -m unittest discover -s research_lab -p test_hermes_qwen_video.py
bash -n research_lab/render_fastwan_cpu.sh
```

The full CPU job uses Ubuntu 26.04, x86-64, FFmpeg, jq, curl, unzip, GNU time and the existing pinned Hermes and llama.cpp setup. [FastWan 2.2](https://huggingface.co/FastVideo/FastWan2.2-TI2V-5B-FullAttn-Diffusers) was trained on a larger landscape canvas. Smaller sizes help test the integration on CPU and can lose detail. [Stable-diffusion.cpp](https://github.com/leejet/stable-diffusion.cpp) also supports GPU builds. This test explicitly selects the CPU backend.

GitHub covers [standard public runner compute](https://docs.github.com/en/actions/concepts/billing-and-usage). Keep this workflow tied to [testing the repository's software](https://docs.github.com/en/site-policy/github-terms/github-terms-for-additional-products-and-features#actions). Large runners, external services and storage beyond included limits can have separate costs.
