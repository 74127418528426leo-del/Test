# Galilee RSI · Starfall video regression lab

RSI here is an iterative search over a fixed set of **inference settings**. The controller uses measured errors to select the next prompt emphasis and three-step noise schedule. It cannot write code, change its tests, train weights, deploy a winner or call a paid model. It benchmarks three fixtures of the CPU video pipeline. A score of 100 means saturation of these particular tests. It cannot certify artistic quality, faces, hands, physical contact, 4K detail or the other 17 scenes.

## Follow a run

Open the [workflow](https://github.com/74127418528426leo-del/Test/actions/workflows/galilee-rsi.yml) and use the **Open the Galilee progress chart** link in the job summary. The data-only branch is named `galilee-rsi-<run ID>`. Refresh the branch after a batch. Elapsed wall time starts at the initial checkpoint and includes queues. A batch has no score until it finishes. The Actions page has the current job and cancellation status. A cancellation or unexpected publication failure leaves the last successful snapshot in place.

## Protocol

1. The starting measurements in `baseline.json` come from [V4.3 run 50598818388](https://github.com/74127418528426leo-del/Test/actions/runs/50598818388), original MP4s from action-3 (compass), action-7 (boat) and action-1 (embrace). Each entry records the MP4 SHA-256. Each trial uses the original input, 33 full-VAE frames, 11 fps and the same crop (640 × 700 or 448 × 672). Compare the originals and results at native scale.
2. Up to three batches test a new configuration per scene on its original seed. Deficits, earlier attempts and the best retained configuration drive each next proposal. The initial proposal changes the action language. Later proposals may also change both interior sigma values. No interpolation, compositing, sharpening, stabilization or frame substitution is used. The CUDA-compatible noise generator is deterministic sampler syntax. All computation runs on CPU.
3. The seven common scores are averaged per scene. Boat adds an eighth score. Each scene counts equally toward the displayed mean. Gain is 100 × (current mean ÷ baseline mean − 1). Points are the absolute difference. A flagged original remains as a reference until replaced. A flagged candidate cannot be selected. Search scores are provisional and can overfit.
4. A new setting must clear all guards and gain at least a point. It must retain 70% of local displacement and may lose at most 10 points of motion, detail or head tracking and 15 on other tests. A final batch runs each winning setting against the original on a different paired seed (+2026). Only a second win supports a recommendation. Failed or missing pairs remain unconfirmed. See the paired table and the score after discarding unconfirmed changes.
5. Stop after verification, after three batches without a winner, or after two consecutive batches with no measurements. If all metrics saturate early, go directly to verification. Maximum 15 native test renders and 3 concurrent standard Linux jobs. Missing data cannot increase the previous score. Actions enforces a 165 minute limit per render job. A stopped run does not reschedule itself. The workflow is restricted to the public lab branch. Each run has its own report. GitHub retains test artifacts for up to 14 days.

## What is measured

Scores are linear engineering targets, clipped at 0 and 100. These limits are heuristic and have no human-quality calibration. See `measure.py` for thresholds and the `raw` fields in state.json for the readings. Flow and point tracking use a 288-pixel analysis width. The native files stay unchanged.

| Check | Measurement | Blind spot |
| --- | --- | --- |
| Detail | Lower fifth of edge acutance relative to source | Sharpening artifacts can look detailed |
| Line stability | 90th percentile line bending under estimated flow | Curved edges, occlusion and perspective |
| Head tracks | Round-trip keypoint and rigid fit survival near two initial heads | Tracking can drift and cannot identify a face |
| Motion | Local action after subtracting border camera estimates, with active-frame coverage | Direction and the exact gesture |
| Continuity | Upper tenth of optical-flow prediction error | Real disocclusions can raise error |
| Timing | Normalized change in successive local flow | Fast intentional movements |
| Palette | Color histogram distance from the reference | Lighting and legitimate camera changes |
| Water motion | Residual flow in the right-side water region | Oar grip, splash physics and moving objects entering that region |

Visual review still needs to check that the compass stays in the hands, the paddle enters the water, the hull stays rigid, both faces remain recognizable and arms make anatomically plausible contact.

## Reproduce locally

From the repository root, use Python 3.12 with NumPy 2.2.6 and opencv-python-headless 4.12.0.88. Unpack the three original artifacts into `act/3`, `act/7` and `act/1` respectively. Save originals before the upstream artifact expiry. Results can vary slightly with CPU and codec builds.

```sh
python research_lab/galilee_rsi/test_lab.py
python research_lab/galilee_rsi/measure.py act /tmp/measurements.json
```

The controller tests use temporary artificial scores, which are never included in the real report. The renderer gets read-only access. Only reporting jobs can push the generated README, SVG and JSON to the per-run report branch. The native artifacts contain the exact prompt, schedule, seed, sampler program, MP4 and measured result.
