# Galilee 6 · Starfall CPU validation

This experiment asks whether choosing motion early and refining appearance late helps three short, full-motion anime scenes. The frozen reference is **66.12 / 100** across Compass, Boat and Embrace. It includes a weak-motion warning on Compass. A high number alone cannot establish that a character actually grasped a prop or that an oar obeys physics.

## What changes

1. Render three one-step FastWan estimates per scene from the same seed and source. Decode all 33 frames with TAEHV. Reject frozen, repeated or discontinuous estimates. Compare local motion, CLIP action evidence, tracked head crops, line stability and detail. These previews are ineligible for the chart.
2. [V-JEPA 2](https://huggingface.co/facebook/vjepa2-vitl-fpc64-256) sees the first eight frames of each 16-frame window. Its predictor estimates the embeddings of the next eight. Compare those with a separate observation of the full window. Evaluate offsets 0, 8 and 17. The model sees a 256-pixel square resize. The action region is fixed before the run. Forecast similarity can reward stillness.
3. Enable prediction guidance only where the reference beats the shuffled control by more than 0.002 cosine. Bound its direct influence to two draft ranking points. Allow two calibration scales of downward variation at the final gate. This is a heuristic calibrated on very few clips.
4. Refit a small kernel regression selector on the three archived stock-decoder trials per scene and new search results. A failure changes the next ranking weights and the next pool uses two previously unseen prompts. Fresh-seed checks never enter this memory.
5. Recompute the selected path using the original three-step schedule. Keep the action prompt for two evaluations and introduce additional identity and geometry wording on the last evaluation. Decode with the original full Wan VAE. Neither FastWan nor V-JEPA weights change. The [prior decoder experiment](https://github.com/74127418528426leo-del/Test/actions/runs/50674093490) lost detail on all nine matched clips.
6. Preserve the [existing benchmark](../galilee_rsi/measure.py) and [visual vetoes](../galilee5/policy.py). Require at least one point over the reference and no disqualifying regression. Test each finalist against its reference at the same fresh seed and precision, without screening or retries. Each must again win by at least one point. Only then can the original-seed chart change. An invalid comparison earns no improvement.

The design draws on [WMReward](https://facebookresearch.github.io/WMReward/) and [Physics First, Aesthetics Later](https://arxiv.org/abs/2612.11706). This CPU adaptation uses prompt screening and a late conditioning switch. Its checks cannot certify hands, water physics or identity. Review the native MP4s. One new seed per scene is a small replication test.

## Evidence and limits

All three references scored above their shuffled controls. Freezing the opening of Embrace produced higher similarity than the matching moving window. For that scene, higher predictability earns no bonus. Substantial drops can still trigger a rejection.

| Scene | Ordered | Shuffled | Moving opening | Frozen opening |
|---|---:|---:|---:|---:|
| Compass | 0.5941 | 0.5730 | 0.5973 | 0.5588 |
| Boat | 0.5807 | 0.5463 | 0.5884 | 0.5261 |
| Embrace | 0.5423 | 0.5195 | 0.5295 | 0.5629 |

- [Archive calibration](https://github.com/74127418528426leo-del/Test/actions/runs/50733668992) covers three references and nine stock renders, each matched by SHA-256. The frozen control uses the first window only. See [inputs](fixtures.json) and [readings](calibration.json).
- The [workflow](../../.github/workflows/galilee6-run.yml) uses standard public GitHub CPU runners. The budget is two search batches at most, then one verification batch if any scene qualifies. It stops without a paid fallback or repeating timer.
- Track progress on the per-run branch named `galilee6-progress-RUN_ID`. Every batch publishes a checkpoint with actual elapsed time, accepted and rejected outcomes and raw measurements. The Actions page shows the live job clock. Download the matching `v6-*` artifacts there within 14 days.
- Native format is 33 generated frames at 11 fps, 640 × 700 or 448 × 672 after removing reference padding. There is no frame interpolation, source overlay, added camera motion or sharpening pass.
- Run the controller checks from the repository root with `PYTHONPATH=research_lab/galilee5 python3 research_lab/galilee6/test_lab.py`. Synthetic tests stay separate from measured results.

## Live monitor

Read the latest [live.json](https://github.com/74127418528426leo-del/Test/blob/galilee6-live/live.json) with the GitHub connector using the branch `galilee6-live`. Look at `run`, `phase`, `updated` and `jobs`. Check the job status in Actions when an update is late or a job is cancelled. Use this small file for an in-progress status check. The checkpoint branch remains the source of confirmed results.

A supervisor observes native sampler output, stage transitions and partial measurements. During long computations it also samples CPU seconds and resident memory approximately every 90 seconds. CPU seconds include all active cores. No iteration is inferred from the wall clock. The setup phase may take several minutes without samples. The feed includes numeric data and fixed status labels only. It excludes application logs, authorization headers, prompts and video bytes. Render evidence stays in the normal run artifacts.

For a bounded diagnostic, a workflow-file push with the literal marker `[live diagnostic]` in the head commit message tests Compass cue 1 at the original search seed, skipping selection. This replay cannot promote a configuration. An ordinary run follows the original selection and verification path.

## Looking ahead from one-step previews

The [first search](https://github.com/74127418528426leo-del/Test/actions/runs/50736042421) produced 15 preview measurements. Its three full renders plus one [Compass diagnostic](https://github.com/74127418528426leo-del/Test/actions/runs/50776052832) provide four matched pairs. The latter went from 0.249 px to 1.029 px of local motion. It also illustrates a limitation of the benchmark. The brass prop grows conspicuously during the shot despite the favorable score. That diagnostic stays outside confirmed results.

The planner estimates how the average magnitude of residual local motion between consecutive frames changes after full denoising and decoding. Measurements use the benchmark's 288-pixel-wide analysis grid. Take the median ratio within each scene, then the median across scenes. The smallest and largest ratios give scenarios, without any statistical coverage claim. All matches use the original search seeds. The independent verification seeds stay out of the estimates.

On four selected pairs, omitting each entire scene in turn, the mean absolute error was 0.288 px against 1.256 px for copying the raw preview value. This is a retrospective check after seeing the data. These examples are too few and too selectively sampled to establish general accuracy or predict visual quality.

The first prospective test uses archived measurements and the exact generation inputs listed in forecast-inputs.json. It sets aside completed options, checks which branches were discarded for early motion, then prioritizes candidates that could clear the motion floor even under the lowest observed scaling. It spends one full render before deciding whether a matched verification is warranted. It never awards a point for a forecast. Reusing 15 cached previews and deferring other candidates avoids redundant work, while actual savings depend on which jobs would otherwise run.

A workflow-file push marked `[forecast trial]` records the plan before rendering. See galilee6-plan-0 and the live feed for the prediction. At the next checkpoint the controller records the actual movement and absolute error, then either stops or compares against a fresh control. Ordinary searches also have a fallback when every preview was rejected for low activity. All final checks remain unchanged.
