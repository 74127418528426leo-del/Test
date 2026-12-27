# Experiment record

## Question

How much can storage and CPU memory fall before the system starts changing correct answers? Measure a fixed pretrained network separately from networks designed under a small storage budget.

## Reuse of the original design ideas

| Engineering question | Implementation and limits |
|---|---|
| Which weights need more precision? | Per-matrix divergence probes and a budgeted optimizer in `benchmark.py` and `codec.py`. The follow-up protects especially sensitive projections. |
| How can the optimizer catch damage? | Keep the original network immutable across trials. Compare held-out answer changes separately from distributional similarity. Evaluate the saved binary. |
| How can damage be repaired? | Propagate weight rounding errors in the pretrained experiment. Use a frozen teacher and quantization-aware updates on the byte models. |
| Can a new network do better? | Train matched baselines and alternatives. Keep the shared Transformer trial as a negative result. |
| How can a CPU use fewer resources? | Repack weights into byte and nibble lanes, accumulate directly from those lanes and reuse attention state. Compare against the same expanded weights. |
| What evidence survives between runs? | Retain thresholds, per-window scores, question IDs and choices, allocation plans, source versions, checkpoint digests, runtime measurements and example models in Git. |

## Next experiments

1. Test whether including held-out *development* questions in the compression score avoids the disagreement between text loss and science accuracy at 4 bits. Use new test questions after locking the next search. Record model and dataset versions and report both corrected answers and newly introduced errors.
2. Repeat each new configuration across more seeds, measure the compute used for recovery and compare against better-trained and size-matched baselines. Evaluate language, reasoning, instruction following and safety on suitable instruction-tuned checkpoints before considering a conversational release.
3. Add a second inference backend only after reproducing latency and memory measurements on that hardware. A smaller package can still require more time to decode.
4. Compare future prediction methods on stored experiment outcomes. A useful predictor must beat simple allocation heuristics at the same evaluation cost. No results here establish that a representation-learning objective can predict model damage.

The current scope is model engineering. Speech synthesis, video, paper mechanics and operating system automation remain independent applications. No third-party agent service, activation deletion, refusal modification, automatic promotion or billing setup is involved.

## Exact preservation and direct execution

1. The progressive archive separates BF16 bits by significance and allocates the initial precision from the sensitivity plan. Every refinement is counted toward the full size. Two partial files and a complete reconstruction were tested after the original files left the working directory. See [the measured restore](evidence/exact.json).
2. The first low-memory PyTorch implementation decoded a projection before each multiplication. On the first host it preserved every tested raw score and reduced peak process memory, but took longer per token. See [the reader measurements](evidence/resident.json).
3. The compact archive uses four interleaved range asymmetric numeral system states. The exponent uses a probability table selected by the two high fraction bits. Sign and fraction remain literal. For speed, the second format stores high-byte codes in four bits, low bytes verbatim, and every outlier in a sparse list. If a tile would grow, it remains raw.
4. The direct kernel combines low bytes with the high-byte lookup in SIMD registers. Rows containing outliers are corrected in a bounded scratch area and recomputed with the same accumulation order. The largest tile has 884,736 weights. Streaming rereads them from a file. The compact-to-packed loader checks every converted tile before use.
5. The benchmark measures CPU-only batch-one inference. It compares one common set of prompts against the pinned PyTorch implementation and separately checks the complete arrays against a dense native control. Source recovery, numeric equality, token agreement, storage, time, process memory and cached file data are different observations.

Related work includes [ZipNN](https://arxiv.org/abs/2411.05239), [lossless tile compression with asymmetric numeral systems](https://arxiv.org/abs/2606.15789), and the [PyTorch numerical accuracy notes](https://docs.pytorch.org/docs/stable/notes/numerical_accuracy.html). The figures in this repository are our runs. They are specific to the checkpoint, workloads and reported CPUs.
