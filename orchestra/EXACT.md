# Orchestra | Full-precision CPU tests

The [20-prompt comparison](CONDITIONAL.md) extends these measurements with the smaller Conditional archive and the whole-prompt Paged reader.

This experiment uses the public, pinned SmolLM2-135M checkpoint. Each candidate must restore the source file, tokenizer and config exactly. Disk size, generation speed, scoring speed, resident memory and raw score agreement are tested together on one configuration. No tested configuration reached all three 10× performance goals.

[Run instructions](README.md) · [Local byte comparison](evidence/refit-profile.json) · [Storage measurements](STORAGE.md) · [First CPU run](https://github.com/74127418528426leo-del/Test/actions/runs/52043994939) · [Follow-up results](evidence/strict.json)

## What changed

* **File size.** The new file uses the shape of each matrix to predict which BF16 words are likely. Its size includes the row and column statistics, every escape value, the tokenizer, original model header, index, configuration, license and notice. The compressor needs no external weight file during recovery.
* **Arithmetic.** Earlier kernels sometimes changed floating-point scores even when the winning token stayed the same. The new reader detects how the linked CPU library groups its multiplications and additions. It keeps each row's arithmetic order intact and checks trial outputs against that library. Unsupported arithmetic stops the strict worker.
* **Generation.** The default reader runs the original PyTorch model. The optional `checked` path compares a strict draft with the original generation and only returns the authoritative result. It cannot release a draft if the original fails. It runs both models sequentially and offers no speed guarantee.
* **Measurement.** The follow-up times 32 greedy output tokens from eight input tokens on each prompt, plus a separate 64-position scoring pass. Generation timing includes prompt processing. The incremental PyTorch baseline takes one token per step. The prefix experiment groups up to eight known positions and keeps the original causal attention boundaries. All generated tokens use one step per prediction. Timing excludes setup, archive verification, tokenization and score dumps.

## Normal whole-prompt generation

[Measured run](https://github.com/74127418528426leo-del/Test/actions/runs/52075714577) · [Recorded data](evidence/generate.json) · [Prompts and test](strict/generate.py) · [Recheck](generate_audit.py)

We used the original Transformers `generate()` with greedy decoding, an all-ones prompt mask, the original EOS ID for padding and a limit of 24 new tokens. The 16 fresh prompts ranged from 1 to 62 input tokens. They included English, Spanish, code, arithmetic and directions. Every prompt reached the limit, so each reader produced 384 tokens in total. Both native readers used the identical 175,540,615-byte Refit package. Four CPU threads on an AMD EPYC 7763 were used throughout.

| Reader | Warm seconds, total | Tokens/s | Gain | Peak MiB | Exact score vectors | Matching tokens |
|---|---:|---:|---:|---:|---:|---:|
| Original generate | 22.692 | 16.92 | 1.00× | 1,091.03 | Reference | Reference |
| Strict prefix | 8.070 | 47.58 | 2.81× | 324.46 | 24 / 384 | 384 / 384 |
| Strict whole | 6.161 | 62.33 | 3.68× | 335.73 | 384 / 384 | 384 / 384 |

For the prefix reader, only 2,032,020 of 18,874,368 raw scores were bit-identical. Its largest absolute difference was 0.00005531. The top choice stayed the same at every position. The whole-prompt reader matched every score byte and had zero maximum absolute difference. This difference is why we test the complete prediction scores and the actual generation call.

The whole-prompt algorithm reads one matrix at a time into an FP32 buffer for the initial prompt. It applies the original framework’s linear, masking, attention, normalization and activation operations. It keeps the keys and values and switches to packed projections for autoregressive output. This retains the original prompt calculation order on the tested backend. Input length for this experimental mode is limited to 512 to bound its quadratic attention buffers. The reference mode supports longer inputs within the model context.

Each request had a warm-up for score capture, followed by a timed generation with no raw output dump. Rates use the total original output count divided by summed elapsed time. Workers compute all requested positions. If the original stops early, comparison ends at its stop symbol while full native elapsed time is still charged. Warm times exclude tokenization, verification and load. The whole-prompt worker took another 2.23 seconds to load. Peak worker RSS excludes launcher and tokenizer, and 167.41 MiB of archive pages were cached separately. The PyTorch peak includes loading the model and tokenizer. Neither a cold-start gain nor a whole-machine RAM ratio is established.

These results are on 16 prompts, one hardware and library combination and greedy decoding. The accelerated mode is experimental. The reference mode restores and runs the original. Checked mode now tries the whole-prompt draft for short prompts, then returns the original answer after verification. Longer prompts use an incremental draft before the same reference calculation.

### Vector conversion follow-up

[Measured run](https://github.com/74127418528426leo-del/Test/actions/runs/52076342281) · [Full records](evidence/vector.json) · [Conversion code](strict/unpanel.hpp) · [Exhaustive layout test](STORAGE.md#from-the-file-to-arithmetic)

This independent four-thread test reused the same 16 prompt ID sequences on an Intel Xeon Platinum 8573C. We ran the original model, the prefix reader and both versions of the whole-prompt reader in the same environment. The vector implementation expands groups of adjacent values during the initial matrix operations. In the four-lane layout it transposes the 16-bit values before expanding to FP32. In the 16-lane layout used here, it reverses the column rotation and masks the final duplicated value. Only the prompt conversion code changed between the scalar and vector whole-prompt readers.

| Reader | Warm seconds, total | Tokens/s | Gain | Peak MiB | Exact score vectors | Matching tokens |
|---|---:|---:|---:|---:|---:|---:|
| Original generate | 13.792 | 27.84 | 1.00× | 1,091.04 | Reference | Reference |
| Strict prefix | 6.377 | 60.22 | 2.16× | 321.33 | 24 / 384 | 384 / 384 |
| Whole prompt, scalar | 7.626 | 50.36 | 1.81× | 328.10 | 384 / 384 | 384 / 384 |
| Whole prompt, vector | 5.547 | 69.22 | 2.49× | 328.02 | 384 / 384 | 384 / 384 |

Vector conversion increased observed throughput by 37.46% over scalar conversion here. It matched every one of the 18,874,368 reference scores. Its 3.33× lower worker peak excludes the separate launcher and a 167.41 MiB cached file. Loading took 2.78 s. The prefix reader matched 2,103,378 raw scores. Its largest absolute difference was 0.00006008. The original model made the same 384 greedy choices on the two machines, with different full-score fingerprints. Both whole-prompt measurements use the same prompts, so the second processor adds hardware coverage without doubling the number of prompts.

The current `strict-whole` command uses the vector implementation, with the fallback for unsupported layouts. The older implementation is retained as a benchmark control. The two experiments do not establish gains for other lengths, CPUs, sampling configurations or unseen inputs.

## Four-thread CPU experiments

These runs use the same 512 fixed positions and 256 generated positions as the earlier adaptive benchmark below. Each configuration has a corresponding set of eight prompt timings and a new reference on the same machine. The figures are batch-one warm rates. Speedup uses the ratio of rates, with each rate computed from its median time. Tests used one timing pass after warm-up per prompt. Scoring and generation are separate workloads.

### Cross-CPU reference check

We compared the original four-thread PyTorch reference on the Xeon adaptive run and EPYC BPE run. Identical input IDs, versions and weights produced identical choices at all 768 positions but different full-score digests for both phases. Each accelerated reader must match the reference on its own machine. A universal, hardware-independent raw score promise would already fail for the original computation.

The original incremental PyTorch call computes logits on each prefix step. The native generation path needs logits only at the last known position and each generated step. Both paths return scores for all 64 positions during the separate scoring comparison. Warm rates include the different programming runtimes and their handling of the prefix. Whole-prompt PyTorch generation is available separately and these rates do not measure its latency.

### Refit package with shared prompt blocks

[Measured run](https://github.com/74127418528426leo-del/Test/actions/runs/52075039411) · [Full records](evidence/prefix.json) · [Archive checks](evidence/refit-profile.json)

Intel Xeon 6975P-C. Both local and GitHub encoders produced the same SHA-256 digest for the 175,540,615-byte package. After fitting each row and column, the encoder tries nearby scale and mean settings. It counts the compressed packet and keeps a candidate only after confirming lossless decoding. The earlier BPE reader can restore this file.

| Reader | Generated tokens/s | Generation gain | Score tokens/s | Peak MiB | Cached file MiB |
|---|---:|---:|---:|---:|---:|
| PyTorch | 29.35 | 1.00× | 36.56 | 1,092.16 | — |
| Native FP32 | 41.48 | 1.41× | 46.98 | 633.29 | 167.41 |
| Fused | 98.22 | 3.35× | 113.98 | 320.27 | 167.41 |
| Prefix | 103.65 | 3.53× | 169.20 | 320.33 | 167.41 |

The prefix reader works one layer at a time over groups of up to eight known positions. Each row of attention sees only the current and earlier positions. Weight blocks are reused across projections for those positions. On this processor, the 16-lane kernel was selected. The four-lane implementation can also reuse unpacked weights for pairs of inputs on AVX-512. Synthetic tests exercise both that path and its AVX2 fallback.

All three readers matched all 37,748,736 original raw scores, 512 next-token choices and 256 generated tokens in this paired comparison. The prefix reader also matched the fused reader’s tokens and raw score bytes on eight additional input lengths from 1 to 43, each followed by seven predictions. Those boundary checks compare two native paths. The equal four-thread budget applies to this entire table.

Against fused on the same machine, prefix improved known-input scoring by 48.44% and generation by 5.53%. Against the incremental Python reference, the gains were 4.63× and 3.53×. The worker’s peak RSS was 3.41× lower. The file cache, launcher and tokenizer are separate, and the load time for the scoring worker was 2.18 s. This machine has a different baseline from the BPE benchmark below.

### BPE package

[Measured run](https://github.com/74127418528426leo-del/Test/actions/runs/52074080256) · [Full records](evidence/bpe.json) · [Local verification](evidence/bpe-profile.json)

AMD EPYC 9V74. All four native readers used the 175,662,809-byte file. The grouped reader shares thread launches across the query, key and value projections, the gate and up projections, and the 48 output tiles. Parallelism is over rows. The floating-point order within each row stays fixed.

| Reader | Generated tokens/s | Generation gain | Score tokens/s | Peak MiB | Additional cached file MiB |
|---|---:|---:|---:|---:|---:|
| PyTorch | 13.55 | 1.00× | 16.45 | 1,091.64 | — |
| Native FP32 | 17.77 | 1.31× | 20.30 | 632.92 | 167.53 |
| Packed | 103.23 | 7.62× | 119.42 | 323.82 | 167.53 |
| Fused | 106.71 | 7.87× | 122.78 | 323.78 | 167.53 |
| BF16 | 86.55 | 6.39× | 98.96 | 379.32 | 167.53 |

The fused reader measured 6.01× native FP32 generation speed and 7.46× PyTorch scoring speed. Across the eight individual prompts, generation speedups over PyTorch ranged from 7.58× to 8.13×. Worker peak RSS was 3.37× lower than the reference. It excludes the launcher and file cache. The candidate load time alone was 1.92 seconds. Do not use warm rates as estimates of a cold invocation.

Every tested reader matched all 37,748,736 raw FP32 scores bit for bit, all 512 choices and all 256 generated tokens in the paired test. The public launcher also exercised the check against whole-prompt generation on an additional short example.

### Adaptive package with parallel tiles

[Measured run](https://github.com/74127418528426leo-del/Test/actions/runs/52072864046) · [Full records](evidence/fusion.json)

AMD EPYC 9V74. The first fused implementation shares the packed path on a CPU with four separate accumulation lanes. Its small timing difference from packed on this runner is consistent with variation between trials. The rotated SIMD layout handles a different CPU arithmetic order. Synthetic projection checks cover both orders on supported hardware.

| Reader | File MB | Generated tokens/s | Generation gain | Score tokens/s | Peak MiB | Cached file MiB |
|---|---:|---:|---:|---:|---:|---:|
| PyTorch | 271.17 | 14.25 | 1.00× | 17.51 | 1,091.66 | — |
| Native FP32 | 175.94 | 18.20 | 1.28× | 21.10 | 632.89 | 167.80 |
| Packed | 175.94 | 103.70 | 7.28× | 119.37 | 323.78 | 167.80 |
| Fused | 175.94 | 104.33 | 7.32× | 119.91 | 323.77 | 167.80 |
| Tiled | 175.94 | 66.23 | 4.65× | 77.65 | 322.96 | 167.80 |
| BF16 | 175.94 | 84.91 | 5.96× | 102.63 | 379.31 | 167.80 |
| Window | 202.48 | 26.59 | 1.87× | 31.30 | 121.15 | 193.11 |

The window reader used 9.01× less peak worker memory, with the separately measured 193.11 MiB of cached file pages. It was slower than the resident packed reader. Each path reproduced every score and token on the paired sample.

## Follow-up on the adaptive archive

The [generation benchmark](https://github.com/74127418528426leo-del/Test/actions/runs/52045089664) ran on INTEL(R) XEON(R) PLATINUM 8573C. Each ratio uses the PyTorch reference with the same thread count. Generation measures 32 tokens including the cost of the prefix. Scoring uses a fixed sequence of 64 input tokens.

### 1 thread

| Reader | File MB | Generated tokens/s | Generation gain | Score tokens/s | Peak MiB | File cache MiB |
|---|---:|---:|---:|---:|---:|---:|
| PyTorch | 271.17 | 17.76 | 1.00× | 21.54 | 1091.41 | — |
| Native FP32 | 175.94 | 22.52 | 1.27× | 26.33 | 632.82 | 167.80 |
| Packed | 175.94 | 25.95 | 1.46× | 30.26 | 322.75 | 167.80 |
| BF16 | 175.94 | 30.97 | 1.74× | 36.46 | 379.06 | 167.80 |
| Streamed | 202.48 | 15.96 | 0.90× | 18.66 | 121.04 | 193.11 |

All readers reproduced 512 of 512 top choices and 256 of 256 generated tokens. Each matched all 37,748,736 raw FP32 scores byte for byte with zero maximum absolute difference on these inputs.

The packed reader generated 1.15× as many tokens per second as the native control.

### 4 threads

| Reader | File MB | Generated tokens/s | Generation gain | Score tokens/s | Peak MiB | File cache MiB |
|---|---:|---:|---:|---:|---:|---:|
| PyTorch | 271.17 | 26.68 | 1.00× | 32.19 | 1092.05 | — |
| Native FP32 | 175.94 | 39.28 | 1.47× | 45.90 | 633.16 | 167.80 |
| Packed | 175.94 | 23.09 | 0.87× | 26.85 | 324.41 | 167.80 |
| BF16 | 175.94 | 66.65 | 2.50× | 76.39 | 379.40 | 167.80 |

All readers reproduced 512 of 512 top choices and 256 of 256 generated tokens. Each matched all 37,748,736 raw FP32 scores byte for byte with zero maximum absolute difference on these inputs.

The packed reader generated 0.59× as many tokens per second as the native control.

The fastest configuration was `strict-bf16 --threads 4`. It generated 66.65 tokens/s, 2.50× the Python baseline and 1.70× the native FP32 control. It expanded the exact BF16 weights in RAM. The four-thread packed reader was slower than its single-thread counterpart on this host. The one-thread streaming reader used 9.02× less process memory than PyTorch but generated more slowly. Its cached file occupied an additional 193.11 MiB.

The tables compare native readers with Python PyTorch and a C++ control using the original FP32 linear operator. A speedup over Python combines changes to the execution engine with changes to how it reads weights. Compare the native control to isolate more of the cost. Each timed pass follows a warm-up. The eight measured durations per reader are in the JSON, which also records all choices and full-array fingerprints. The timing sample is small.

The memory column covers peak process RSS across loading and computation. The C++ worker receives token IDs. The separate Python launcher and tokenizer are outside its peak. The PyTorch baseline includes its framework and tokenizer. Linux file pages are a separate residency snapshot. A snapshot may overlap process memory, and an OS may reclaim those pages. The conservative target check includes the full cached file in the candidate budget. It does not establish a whole-machine measurement. Streaming rereads about 203 MB of weights per step from the fast archive and can be substantially slower on a cold drive.

The four prompts from the early experiment plus four new prompts cover short English, Spanish, arithmetic and code examples. Some short texts are repeated to fill the input window. Generation continues for the fixed number of steps, including across any end-of-text token, while the user-facing launcher stops at the first one. Multiple readers and thread counts reuse those prompts. The comparisons establish neither universal prediction identity nor accuracy on a general reasoning task.

## Independent first run

The [first strict measurement](evidence/strict-pilot.json) used the earlier compact file on an AMD EPYC 9V74. Its timing covers scoring only. For each reader, three repeated passes covered eight input streams. The median of those 24 durations sets its rate. The separate untimed continuation had 16 tokens per prompt.

| Threads | PyTorch tokens/s | Native FP32 tokens/s | Packed tokens/s | Packed vs PyTorch | Packed vs native |
|---:|---:|---:|---:|---:|---:|
| 1 | 19.29 | 23.08 | 88.21 | 4.57× | 3.82× |
| 4 | 17.34 | 21.33 | 120.03 | 6.92× | 5.63× |

All 512 top choices, 128 continuation tokens and 31,457,280 raw scores matched on each tested path. The four-thread packed process peaked at 319.91 MiB versus 1,091.29 MiB for PyTorch. The previous fast-file streaming path peaked at 117.64 MiB but scored only 7.68 tokens/s. The follow-up reader uses a vectorized streaming decoder. The pilot results are kept separate from the follow-up.

## Accounting for the missing space

| Item | Bytes |
|---|---:|
| Original model, tokenizer and configuration | 271,165,812 |
| Previous compact package | 178,582,740 |
| Adaptive package | 175,944,997 |
| Bytes removed by the adaptive upgrade | 2,637,743 |
| 10× file limit, rounded down | 27,116,581 |
| Still to remove from adaptive | 148,828,416 |

The adaptive model predicts magnitudes from a quantized row scale and a column scale. A signed column mean predicts asymmetry. A deterministic, integer probability table feeds four interleaved asymmetric numeral system states. A literal path preserves unusual words, and the low four fraction bits are always stored. Each of 258 matrix tiles selected this layout. The 61 normalization vectors selected the earlier entropy code. Any tile that benefits from neither can stay literal. The verification pass reconstructs the exact BF16 words, including every fractional bit. The [local audit](profile_adaptive.py) also compares all recovered file bytes directly with the source.

This archive uses 10.464 bits per weight including overhead. The target allows 1.613. The four lowest bits alone take 67,257,504 bytes. DEFLATE produced 67,275,202 bytes on that stream. The empirical conditional entropy of these bits given the higher twelve bits was about 3.9985 bits per word. Conditioning on the previous low nibble yielded about 3.9996 bits. These particular predictors cannot close the gap. This evidence does not exclude other structural descriptions. A smaller lossy checkpoint, an omitted base model or a remote copy would fail the standalone recovery requirement.

## Reproducing the checks

```sh
python lab.py test
python lab.py strict
python lab.py fusion
python lab.py bpe
python lab.py prefix
python lab.py generate
python lab.py audit
python lab.py targets
python report/exact.py
```

The benchmark downloads the checksum-pinned model if the original is absent. The offline audit checks the archived receipts, and the target command exits nonzero while the joint threshold is unmet. A passing audit does not certify unseen inputs. The strict build links to the pinned CPU PyTorch library for normalization, rotary frequencies, attention and activations. Different hardware, a different library or different generation settings can alter results.

For numerical regression testing, `strict/probe.py` records linear operations on synthetic weights and uses large cancelling values to identify the addition order. The first two samples came from [EPYC 7763](https://github.com/74127418528426leo-del/Test/actions/runs/52043292669) and [EPYC 9V45](https://github.com/74127418528426leo-del/Test/actions/runs/52043476243). On a [Xeon 8573C](https://github.com/74127418528426leo-del/Test/actions/runs/52044673261), the first reader stopped when projections changed. The resulting probe exposed a second arithmetic order. The updated implementation supports both paths and runs trial comparisons at startup. Its tests retain the recorded output fingerprints separately from inference. These tests are independent of the model's prompt results.
