# Galilee 5 · Starfall adaptation and evaluation

This experiment separates three questions. Can the Wan decoder reconstruct unseen art more accurately? Does a new diffusion configuration generate better action? Does a learned decoder help when the diffusion latent is held fixed? A gain on one question cannot stand in for the others.

## Run status

The [validation workflow](https://github.com/74127418528426leo-del/Test/actions/workflows/galilee5-run.yml) links to the generated report in its job summary. Each run writes a separate data-only branch named `galilee5-progress-<run ID>`. The board updates after every completed batch. GitHub Actions shows individual steps between checkpoints. It can run after chat closes. A cancellation, missing runner, upstream outage or repository limit can stop it. Check Actions if the chart goes stale.

## Weight training and storage

[Training run 50673003747](https://github.com/74127418528426leo-del/Test/actions/runs/50673003747) used the SHA-verified Wan 2.2 VAE from the existing renderer. The 5B transformer remains frozen. The final causal convolution inside the video decoder is updated. No face replacement, frame interpolation, postprocessing filters, external inference APIs or paid runners are used.

- Training uses 12 existing artwork fixtures and six high-change windows from previously rejected renders. Failed samples teach reconstruction of fine spatial and temporal structure. They provide no ground truth for correct gestures.
- The supervised objective regresses the remaining pixel error against the current head features, spatial differences and lagged differences. Edge residuals get bounded extra weight. Ridge regularization and step size are chosen on three other paintings and two failed clips. Only the training set enters the regression matrix.
- Five disjoint paintings and two unused clips from an earlier embrace comparison measure generalization after the choice is locked. The two clips share the embrace setting with training examples, so only the five paintings represent wholly new scenes. The reported change is mean PSNR gain across seven examples. Replays use the modified convolution on real latent tensors and verify numerical equivalence to the regression. See [fit.json](weights/fit.json) for split IDs, all trials, hashes, individual PSNR readings and replay errors.
- [head.b64](weights/head.b64) stores three groups of 12 × 256 float32 coefficients for the nonzero parts of the kernel. Run `python research_lab/galilee5/restore.py` from the repository root with NumPy installed. This recovers the training artifact and checks its digest. `adapt.verify_file` also rejects an incompatible original layer.
- Workflows use public standard CPU runners, pin upstream releases and keep write permission confined to publishing jobs. Native videos are retained for 14 days as Actions artifacts. The fit, metrics and negative examples' metadata are committed for reuse. Repeating historical extraction requires the original video artifacts while available. Starting the search from the stored fit does not depend on those downloads.

## Learning loop

[Calibration run 50673270216](https://github.com/74127418528426leo-del/Test/actions/runs/50673270216) evaluated the starting clips and historical attempts. The committed data also includes the corresponding original frame counts and flags from [the previous run](https://github.com/74127418528426leo-del/Test/actions/runs/50629441096). The baseline is 66.12 across three scenes. Only changes to validated settings count.

The controller in [policy.py](policy.py) refits a small kernel regression policy after each batch. Its first observations cover three original settings and eight rejected attempts. It learns from each new configuration, including failures and decoder ablations. Its variables are the action description, denoising sigmas, strength of negative guidance inside diffusion and scale of the learned Wan weight update. The regression uses measurement errors and motion deficits. Exploration favors uncertain configurations while discouraging repeated failed cues. The acquisition utility only picks the next test. It cannot alter scores or acceptance criteria. The fitted decoder direction stays fixed, and subsequent rounds optimize its strength. Neither arbitrary generated code nor automatic deployment is allowed.

Each candidate renders 33 native frames at 11 fps on the reference search seed. For a given latent, the stock and modified convolution receive identical feature tensors and causal caches. The MP4s are encoded separately using the original crop and codec settings. Artifacts contain the model script, conditioning, stock comparison, layer hashes, latent digest and measurements. The original V4.3 score code is checksum-locked. A gain must be at least one point, pass the original guards, preserve local movement, clear independent checks and avoid a material loss against the stock readout. The best search result and confirmed result are separate. A fresh fixed seed tests each surviving configuration alongside its prior control at the same precision. The held-out seed is excluded from the search policy. The chart's confirmed score uses only the original-seed results of configurations that also passed this second test.

[Independent review](audit.py) uses OpenAI CLIP ViT-B/32 on nine time samples and tracked patches. It measures action text margin, appearance similarity, late movement, and four-frame repetitions. The action margin is a difference of cosine similarities scaled by 100. It is not a probability. The reference tests reject a freeze, a camera pan, heavy blur and shuffled frames. These signals can still miss bad faces, impossible hands, poor paddle contact and narrative errors. Watch the native clips before making claims about visual quality.

Up to four search batches run with three public CPU workers at once. Stop early after three flat batches or two batches missing all measurements. At most six additional paired renders test surviving changes. This is a bounded benchmark of the repository's rendering software, with no self-triggering job chain. One successful pair cannot guarantee the same benefit on every scene.

## Checks

Run `python research_lab/galilee5/test_lab.py` to exercise the controller offline. Fixtures are synthetic and stay in temporary directories. Run `python research_lab/galilee5/restore.py` to check the actual fitted weight digest. The GitHub run verifies the real sampler script before diffusion and validates the recorded weights before scoring.
