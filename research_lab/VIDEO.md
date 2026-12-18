# Video tests with Hermes and Qwen

This branch adds a short text-to-video integration test to the existing media workflow. It runs only on public repositories and uses a standard Linux runner. No API key, stored credential, GPU runner, scheduler or private data is required. The scene description, prompt, logs and sample are public.

## V3 multi-frame enhancement

The [V3 guide](video3/README.md) covers the enhancement networks, frozen weights, evaluation method and replay commands. The original FastWan model and the smaller CPU sample remain available. The CPU video route on this branch passes the verified artifact to an isolated Ubuntu 24.04 job for enhancement. The source and 30 fps results have separate one-day artifacts. Neither H3 planning nor non-video tasks invoke V3.

The [larger grid test](https://github.com/74127418528426leo-del/Test/actions/runs/50230682291) reused the stored Qwen prompt and seed 72183. It generated 33 distinct 448 × 800 frames at 10 fps with three sampling steps. The CPU renderer took 962 seconds and peaked at 5.52 GiB RSS. This is a new 3.3-second shot with a different composition. The benchmark uses all frames, including the early change in color and contrast. The [frozen source](video3/fixtures/Boat_448.mp4) allows further testing without another generation run.

## Verified CPU benchmark

[Run 50190627226](https://github.com/74127418528426leo-del/Test/actions/runs/50190627226) completed on December 17, 2026 in Miami. The runner used four vCPUs on Ubuntu 26.04 with the Haswell CPU backend. The model and frame decoder ran on that same runner. The workflow did not send an inference request to any external provider.

| Measurement | Result |
| --- | --- |
| Whole successful job, including setup | 14 min 9 s |
| Model inference and frame decoding | 10 min 32 s |
| Three sampling steps | 589.68 s |
| TAEHV decoding | 17.02 s |
| Peak resident memory for sd-cli | 5.40 GiB |
| Output | 49 distinct frames, 288 × 512, 10 fps, 4.9 s, silent H.264 |
| Decoded output | [Prompt, dimensions and SHA-256](video_example/fastwan-check.json) |
| Optional H3 input | [Unsubmitted request](video_example/minimax-h3-request.json) |

A second decode of the downloaded MP4 matched the recorded hash and frame count. Nine frames sampled across the clip show a sailboat rocking on moving water at sunrise. The sail is triangular and amber, although the prompt specified a square ivory sail. This small sample illustrates motion and does not establish historical accuracy.

Two earlier tests informed the final settings. The [1.3B conversion](https://github.com/74127418528426leo-del/Test/actions/runs/50183781541) failed model detection. The [61-frame run](https://github.com/74127418528426leo-del/Test/actions/runs/50184609388) completed sampling and reached the 35-minute inference limit during full VAE decoding. The successful run changed the decoder, frame count and runner hardware, so these are not controlled speed comparisons.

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
