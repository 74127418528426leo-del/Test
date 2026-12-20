# Galilee 5 · Starfall

**No eligible gain before the search stopped** · [Live jobs and video artifacts](https://github.com/74127418528426leo-del/Test/actions/runs/50674093490)

![CPU benchmark with all measured attempts](chart-3.svg)

Checkpoint 20 Dec 2026 · 22:32 UTC. Refresh after each batch. Elapsed time includes queues through this checkpoint. Check Actions for current job status, cancellations and failures.

## What changed

[Decoder training](https://github.com/74127418528426leo-del/Test/actions/runs/50673003747) changed **18,432 weights** in the final Wan decoder convolution. Reconstruction improved **+0.376 dB** across seven held-out examples. This measures pixel fidelity only.

[Visual checks](https://github.com/74127418528426leo-del/Test/actions/runs/50673270216) combine motion tests with independent CLIP readings on the scene, action and tracked head regions. These checks can miss contact, body and identity mistakes. Inspect the videos before drawing conclusions about animation.

## Video quality

The reference is the previous verified selection. Search gains stay provisional until a new seed beats a matching control. The percentage is relative to the original three-scene mean.

| Stage | Time | Search | Confirmed | Gain |
| --- | --- | --- | --- | --- |
| Start | 0m | 66.12 | 66.12 | +0.00% |
| 1 | 1h 00m | 66.12 | 66.12 | +0.00% |
| 2 | 1h 42m | 66.12 | 66.12 | +0.00% |
| 3 | 2h 21m | 66.12 | 66.12 | +0.00% |

| Scene | Start | Best | New seed |
| --- | --- | --- | --- |
| Compass | 71.96 | 71.96 | — |
| Boat | 58.27 | 58.27 | — |
| Embrace | 68.14 | 68.14 | — |

## Every attempt

| Artifact | Score | Stock | Decision |
| --- | --- | --- | --- |
| v5-1-Compass | 67.937 | 68.506 | continuity regression |
| v5-1-Boat | 65.8 | 59.78 | detail regression |
| v5-1-Embrace | 67.483 | 68.088 | detail regression |
| v5-2-Compass | 71.295 | 71.378 | timing regression |
| v5-2-Boat | 64.876 | 65.954 | weaker local movement |
| v5-2-Embrace | 63.599 | 65.575 | detail regression |
| v5-3-Compass | 71.668 | 72.601 | weak local action |
| v5-3-Boat | 65.35 | 65.212 | detail regression |
| v5-3-Embrace | 64.622 | 66.228 | detail regression |

Stock uses the same diffusion latent with the unmodified decoder. A missing score never counts as an improvement. The paired seed and the original search seed serve different purposes.

## Visual evidence

| Attempt | Action margin | Head similarity | Local motion |
| --- | --- | --- | --- |
| v5-1-Compass | 0.64 | 0.911 | 0.79 |
| v5-1-Boat | 1.23 | 0.684 | 4.44 |
| v5-1-Embrace | 3.44 | 0.85 | 3.38 |
| v5-2-Compass | -0.29 | 0.936 | 0.78 |
| v5-2-Boat | -0.83 | 0.827 | 1.31 |
| v5-2-Embrace | 1.49 | 0.915 | 3.45 |
| v5-3-Compass | -0.11 | 0.933 | 0.4 |
| v5-3-Boat | 0.91 | 0.663 | 5.09 |
| v5-3-Embrace | 3.37 | 0.828 | 3.31 |

## Evidence and limits

[Method and saved weights](https://github.com/74127418528426leo-del/Test/tree/ce36c9d2b2281c9e187164694692b49b3c18efc6/research_lab/galilee5) · [Full data](state.json) · [Previous benchmark](https://github.com/74127418528426leo-del/Test/tree/galilee-rsi-50629441096)

The policy learns from rejected trials. It stops after four search batches, three consecutive batches without gains or two batches without valid data. Any surviving changes face a final paired test unless the run failed. The charts update automatically while jobs run.

Download the native MP4 and stock comparison from Actions within 14 days. Full clips are 33 frames at 11 fps with no replacements or interpolation. A score of 100 would only mean the automated targets were met.
