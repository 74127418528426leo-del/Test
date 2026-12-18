# FastWan V4 on CPU

The V4 experiment separates generation from decoding. The [stored latent](sample/scene.npy) holds the generated scene before the image decoder, video codec and enhancement stack. Its dimensions are 1 × 48 × 9 × 50 × 28. It occupies about 2.31 MiB and can be replayed without downloading the 5B transformer. [The sampling graph](sample/sample.dgl) uses the same prompt, seed, grid, quantized transformer and three LCM sampling steps as the 448 × 800 V3 test. The CUDA-compatible random-number sequence runs on the CPU. Every model backend and PyTorch wheel used in this experiment is CPU-only.

The 5B transformer is unchanged. There are three trainable components in this experiment.

- The two preview options have separate learned changes to their RGB output convolutions. Each delta modifies 6,924 values and works only with its matching decoder. Loading the original checkpoint reverses the change.
- The detail network starts with the V3 checkpoint and can adapt its spatial reconstruction to the specific decoded shot.
- The last motion correction network can adapt to that shot. The six-way motion fusion weights stay fixed. The unmodified V3 checkpoint is always a candidate for both selection steps.

## Running a check

The [paired workflow](../../.github/workflows/fastwan-v4-decode.yml) tests both modes from the same 33-frame sample. The [new-scene workflow](../../.github/workflows/fastwan-v4-latent.yml) can first generate a new latent. The optional Hermes workflow task is `cpu-video-v4`. It passes the Qwen prompt and seed to the new-scene workflow. The existing `cpu-video` behavior is preserved. GitHub's manual task list depends on which workflow is installed on the default branch. Everything in this branch is a public test. Avoid using confidential prompts or files.

For a local replay, use Linux x86-64, Python 3.12, FFmpeg, ffprobe, curl and SHA-256 tools. The setup script downloads pinned decoder implementations and weights and creates an isolated PyTorch CPU environment. It can use sudo to install FFmpeg if missing. Run from the repository root with Bash.

```sh
export RUNNER_TEMP="$(mktemp -d)"
export GITHUB_PATH="$RUNNER_TEMP/tool-path"
export GITHUB_ENV="$RUNNER_TEMP/tool-env"
bash research_lab/video4/setup.sh
export DECODER_ASSETS="$RUNNER_TEMP/v4"
export PATH="$DECODER_ASSETS/.cpu/bin:$PATH"
bash research_lab/video4/super.sh
sha256sum --check research_lab/video4/SHA256SUMS
sha256sum --check research_lab/video3/weights/SHA256SUMS
python research_lab/video4/decode_scene.py research_lab/video4/sample/scene.npy base full
python research_lab/video4/adapt.py base/teacher.npy result
python research_lab/video4/master.py base/teacher.npy result result/Galilee_V4.mp4
```

Use `preview` in place of `full` to run the faster mode. Set `ONLY_PREVIEW=yes` before setup to omit the large VAE download in that mode. In both modes the raw, uncompressed RGB sequence is called `teacher.npy`. Preview uses the adjusted Super output. Full mode uses the original Wan VAE. The 448 × 800 frames are upscaled by 2.5, center-cropped from 1120 × 2000 to 1080 × 1920 and encoded as H.264 with Rec. 709 color metadata. The untrimmed master has 97 frames at 30 fps. Rendering ends on the last source frame instead of holding it for two extra ticks.

## Decoder controls

The independent [codec test](https://github.com/74127418528426leo-del/Test/actions/runs/50246214732) encoded 25 frames from the earlier 288 × 512 clip with the full Wan encoder. The full decoder reached 29.77 dB RGB PSNR against those known frames. The original small decoder reached 28.26 dB. The reference was generated footage, so this tests fidelity to known pixels, not realism. Runtime on this particular four-vCPU runner was 186.35 s for full decoding and 2.25 s for the original small decoder, excluding encoding and setup.

The [projection test](https://github.com/74127418528426leo-del/Test/actions/runs/50246988752) used the same latent and full reconstruction. Each fit used a regularized least-squares correction on the last convolution's real activations. Frames 1–13 supplied the fit, 14–18 selected regularization and 19–25 were reserved for comparison. The full decoder was the teacher. The encoder and the upstream 5B weights were never optimized.

| Decoder | RGB PSNR against source, last 7 | RGB PSNR against full decoder, last 7 |
| --- | ---: | ---: |
| Original small | 28.30 dB | 28.02 dB |
| Adjusted small | 29.03 dB | 29.11 dB |
| Original Super | 29.60 dB | 32.24 dB |
| Adjusted Super | 29.92 dB | 32.66 dB |
| Full | 30.26 dB | Reference |

[Round-trip measurements](reports/codec.json) · [Small fit](reports/preview-fit.json) · [Super fit](reports/super-fit.json)

To repeat the two fits after full setup, run the following from the repository root.

```sh
python research_lab/video4/probe.py
python research_lab/video4/projection.py probe fit-small
python research_lab/video4/projection.py probe fit-super --super
```

## Scope of the evidence

The larger shot uses a related prompt and different grid. It is independent of the RGB projection fit. The downstream shot adaptation intentionally uses its first 17 decoded frames for fitting, frames 18–25 for selection and frames 26–33 for testing. Only visible input frames within each split enter the motion estimates. Accuracy tests shrink known frames and hide two frames in three. The paired tests use overlapping windows and do not establish native full-HD accuracy, physical realism or performance on other subjects. The model can still blur or distort moving texture. Timings depend on the CPU and native BF16 support.

## Implementation sources

[Wan2.2 VAE](https://github.com/Wan-Video/Wan2.2/blob/1ea34ff48f87168174e12956e200b1d908b1c5ff/wan/modules/vae2_2.py) · [TAEHV](https://github.com/madebyollin/taehv/tree/9055eee0391548d1787938d040a161cbe396bf98) · [Stable-diffusion.cpp DGL](https://github.com/leejet/stable-diffusion.cpp/blob/0d71f963af9c94941f4a67e8ea145935651dd756/docs/dgl.md) · [Original sampling run](https://github.com/74127418528426leo-del/Test/actions/runs/50245843203) · [Paired CPU run](https://github.com/74127418528426leo-del/Test/actions/runs/50247489939)

## Verified V4 results

The full decode took 1,352 seconds. In a separate job the adapted Super preview took 9.05 seconds for decoding alone. Against the same full decode, original tiny scored 25.46 dB, Super 30.19 dB and adjusted Super 30.51 dB. These scores measure agreement with the full decoder. They do not measure real-world accuracy.

On full-decoder frames 26–33, detail reconstruction improved from 33.56 to 33.91 dB and combined reconstruction improved from 23.51 to 23.56 dB after adapting both networks for 800 steps each. The original V3 motion mixer stays frozen. Reuse the weights/full or weights/preview pair only for its own saved scene and mode.

The [matched audit](reports/audit.json) compares 90 aligned frames. Median relative gradient mismatch on inserted frames fell from 18.85% to 9.07%. Mean RGB change in two low-motion hill regions fell from 1.48 to 0.83. The variation in step size increased from 3.87% to 4.45%, and water chroma variation was similar. These are scene-specific proxies. The viewing copy omits seven unstable opening frames. The generation and decoder jobs ran separately on the archived graph. The optional live Qwen handoff was checked offline only.
