# FastWan CPU enhancer V3

V3 learns spatial reconstruction from nearby frames and predicts two intervening frames for every 100 ms interval. The Hermes and Qwen workflow keeps the original FastWan MP4 and produces a separate enhanced artifact. The three downstream networks have 215,337 trainable parameters in total. The FastWan transformer and TAEHV weights remain unchanged.

## Replay

Run from the repository root on a CPU machine with Python 3.12, FFmpeg and ffprobe. The pinned CPU environment in the [inference workflow](../../.github/workflows/fastwan-v3-apply.yml) is the reference environment.

```sh
python3 -m venv .env
.env/bin/pip install torch==2.7.1+cpu --index-url https://download.pytorch.org/whl/cpu
.env/bin/pip install numpy==2.2.6 opencv-python-headless==4.12.0.88
sha256sum --check research_lab/video3/weights/SHA256SUMS
.env/bin/python research_lab/video3/checks/tests.py
.env/bin/python research_lab/video3/precision.py research_lab/video_example/Galilee_FastWan.mp4 results/Galilee_V3.mp4
.env/bin/python research_lab/video3/checks/audit.py research_lab/video_example/Galilee_FastWan.mp4 results/Galilee_V3.mp4
```

Use one continuous, silent 10 fps portrait shot of 8–81 frames. The 288 × 512 path gives 720 × 1280. For 448 × 800 input the renderer makes 1120 × 2000, then removes 20 pixels per side and 40 top and bottom to yield 1080 × 1920. Each original frame occupies every third output position. The last frame is held for the remaining two ticks to preserve duration. No audio is copied.

## How it works

1. The 149,401-parameter detail network receives a low-resolution frame plus two motion-aligned neighbors. It discounts mismatches using round-trip flow and brightness errors. Four mirrored evaluations predict a 5:2 luminance correction. A bounded projection reduces drift when the result is shrunk back to source size.
2. The 35,572-parameter motion network learns to weight six warped views built from both endpoints using different motion scales. The color weights sum to one. A small learned luminance residual is bounded by eight levels. The renderer applies the predicted weights to the reconstructed endpoint images.
3. The finishing stage measures local edge contrast against the motion-aligned endpoints. It limits the extra correction to nine levels on an 8-bit scale. The model uses no text or photograph generator to invent missing objects.
4. The 30,364-parameter refiner compares each inserted frame with aligned endpoint textures. Training included native and reduced-resolution inputs. Its luminance change is bounded by 19.2 levels before rounding. It leaves the original sample times alone. A held-out validation score selected 1,200 updates and full correction strength.
5. The decoder checks resolution, frame rate, frame count and distinct anchor thumbnails. A separate FFmpeg audit checks brightness, gradients and frame timing. Gradient consistency is a proxy for visible pulsing. It cannot prove that textures or motion are correct.

## Reproduce training and calibration

[Training run](https://github.com/74127418528426leo-del/Test/actions/runs/50231170822) · [Calibration run](https://github.com/74127418528426leo-del/Test/actions/runs/50232202685) · [Multiscale refinement](https://github.com/74127418528426leo-del/Test/actions/runs/50232851946)

```sh
.env/bin/python research_lab/video3/train.py research_lab/video_example/Galilee_FastWan.mp4 scratch-fit
.env/bin/python research_lab/video3/render.py research_lab/video_example/Galilee_FastWan.mp4 scratch-fit/unadjusted.mp4 --weights scratch-fit
.env/bin/python research_lab/video3/finalize.py research_lab/video_example/Galilee_FastWan.mp4 scratch-cal/Galilee_V3.mp4 --calibrate
.env/bin/python research_lab/video3/precision.py research_lab/video_example/Galilee_FastWan.mp4 scratch-final/Galilee_V3.mp4 --fit
```

Training writes to a separate directory. The calibration command uses the archived networks and selects a finishing profile from six candidates. The precision command uses those archived networks and profile, fits the third network, and writes the new weights and validation history alongside its video. To test replacement checkpoints use a separate checkout. Replace detail.npz and motion.npz under weights, repeat calibration, save the selected profile under the selected key in weights/profile.json, refit the refiner, copy its refiner.npz and selection.json into weights, and regenerate weights/SHA256SUMS. No checkpoint is automatically promoted. CPU backends, codecs and thread schedules can produce small numerical differences.

The original clip provides frames 1–32 for fitting, 33–40 for checkpoint and profile selection and 41–49 for comparison. No alignment crosses these boundaries in evaluation. The development process revisited the same clip, so the second render is a stronger check on transfer. The motion checkpoint selected at 1,200 updates had a lower validation loss than the final 1,600-update checkpoint. Detail training used 3,200 updates.

## V2 to V3 results

Original 49-frame clip, frames 41–49 for the reconstruction tests. Lower error and lower relative deviation are better.

| Measurement | V2 | V3 |
| --- | ---: | ---: |
| Detail PSNR | 32.875 dB | 33.403 dB |
| Detail SSIM | 0.9319 | 0.9375 |
| Combined PSNR | 23.866 dB | 24.243 dB |
| Combined SSIM | 0.7159 | 0.7283 |
| Combined edge MAE | 20.737 | 19.331 |
| Median inserted-frame gradient deviation, decoded full clip | 20.86% | 15.18% |
| Mean variation of the three step sizes, decoded full clip | 5.24% | 3.69% |

Using the center alone achieved 33.249 dB. Adding the aligned neighbors brought this to 33.388 dB before the last projection. In the combined test the aggressive contrast correction alone produced only 23.689 dB. The final refiner recovered accuracy with a smaller improvement in gradient consistency. The measurements therefore reflect a tradeoff. These tests revisit one shot and should be interpreted as development results.

[Original comparison](reports/holdout.json) · [Calibration and V2 reference](reports/calibration.json) · [Refiner selection](weights/selection.json) · [Final reconstruction](reports/final.json) · [Independently decoded MP4s](reports/comparison.json)

## Interpreting the evidence

- Detail tests downsample a divisible-by-five crop with area filtering and reconstruct it. They evaluate luma before encoding. The same-area V2 score can be checked against the archived V2 report. The center-only control zeros the neighbor features of V3 with weights held fixed.
- Motion tests hide one or two real frames between visible inputs. Combined tests additionally downsample the inputs. Each of three starting offsets runs independently. Counts are overlapping predictions, not independent scenes. V2 interpolates before upscaling. V3 upscales before high-resolution motion fusion.
- PSNR uses the pooled mean squared error. Higher PSNR and structural similarity (SSIM) are preferable. Mean absolute error (MAE) and edge MAE should be lower. Edge MAE uses a Sobel magnitude of at least 96 in the reference.
- The decoded audit compares the mean absolute spatial gradient of each inserted frame with a linear interpolation of the endpoint values. The median absolute relative deviation excludes the held tail. The step variation is a separate measure of how evenly the three successive frame differences are distributed.
- The tests address two short shots from one text prompt. They cannot establish performance across other subjects, rapid cuts or native HD ground truth. Translucent spray, occlusions, thin rigging, soft reflections and fine water texture can still distort. Save the source alongside each result.

## Second-shot transfer test

[High-resolution FastWan source run](https://github.com/74127418528426leo-del/Test/actions/runs/50230682291) · [Reusable job verification](https://github.com/74127418528426leo-del/Test/actions/runs/50233235463) · [Paired results](reports/transfer.json) · [Decoded audit](reports/transfer-decode.json)

This second shot used the same Qwen description and seed, a larger grid, and a different duration and composition. Its 33 frames were excluded from training, profile selection and checkpoint selection. With all three networks fixed, the detail test rose from 33.521 to 34.031 dB. The combined test on 60 overlapping predictions rose from 23.165 to 23.438 dB, and SSIM rose from 0.7611 to 0.7632. These are modest gains on a related scene. They do not predict a percentage change in perceived quality.

```sh
.env/bin/python research_lab/video3/precision.py research_lab/video3/fixtures/Boat_448.mp4 results/FastWan_V3.mp4 --benchmark
```

The full 99-frame output includes the source's initial color transient and a two-frame tail hold. The phone viewing copy uses frames 7–96 inclusive with zero-based numbering. It is a three-second silent portrait H.264 file. To create it from the full output with FFmpeg, run

```sh
ffmpeg -v error -xerror -i results/FastWan_V3.mp4 -vf 'trim=start_frame=7:end_frame=97' -fps_mode passthrough -pix_fmt yuv420p -f rawvideo - | ffmpeg -v error -f rawvideo -s 1080x1920 -pix_fmt yuv420p -r 30 -i - -an -c:v libx264 -threads 6 -preset medium -crf 11 -movflags +faststart Galilee_V3_1080p.mp4
```

Both producer workflows call the same [enhancement job](../../.github/workflows/fastwan-v3-apply.yml) after verifying the source. The [integration check](../../.github/workflows/fastwan-v3-validation.yml) stages the saved 448 × 800 fixture in the same artifact layout. The test used the saved source to exercise the download, checksum check, CPU dependency installation, invariants, frozen models, encoding and output audit. The two generation jobs ran separately from this handoff test.
