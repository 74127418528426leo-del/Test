# Exact storage and generation on 20 prompts

The Conditional file stores 134,515,008 original weights in **174,930,523 bytes** including the tokenizer and other metadata. That saves 35.49% relative to the 271,165,812-byte source package. No reader reached the combined target of 27,116,581 bytes, ten times the warm generation speed, one tenth the RAM and complete prediction agreement.

[Archive method](#how-the-new-file-works) · [Storage limit for local predictors](#what-would-fit-in-2712-mb) · [Reproduce](#reproduction)

## Standard greedy generation

Both trials use the same 20 prompts. The first 16 continue the previous experiment and four add new input sequences. Each trial uses four CPU threads, a batch of one and the original Transformers generation call. For each prompt we first capture raw scores and then time two runs without a score dump. The table divides the number of original output tokens by the sum of per-prompt mean times. The native readers are charged for all 24 steps even if the reference stops early. All speed comparisons stay within a single trial.

### Parallel loading

AMD EPYC 9V74 80-Core Processor · [GitHub run](https://github.com/74127418528426leo-del/Test/actions/runs/52126014413) · [Per-prompt data](evidence/parallel.json)

| Reader | File MB | Load s | Tokens/s | Speed ratio | Peak MiB | Cache MiB | Peak ratio | Scores matched |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| PyTorch | 271.17 | 1.36 | 15.37 | 1.00× | 1091.01 | — | 1.00× | Reference |
| Whole | 174.93 | 14.57 | 94.28 | 6.14× | 335.92 | 166.83 | 3.25× | 23,592,960 |
| Stripe | 174.93 | 14.96 | 94.20 | 6.13× | 336.20 | 166.83 | 3.25× | 23,592,960 |
| Paged | 202.48 | 0.02 | 31.87 | 2.07× | 133.64 | 193.11 | 8.16× | 23,592,960 |
| Stripe, parallel | 174.93 | 6.31 | 92.25 | 6.00× | 338.38 | 166.83 | 3.22× | 23,592,960 |
| Refit, parallel | 175.54 | 0.84 | 92.32 | 6.01× | 337.09 | 167.41 | 3.24× | 23,592,960 |

Every listed native reader matched 480 of 480 tokens and all 23,592,960 raw scores bit for bit on this host. The reference throughput makes the speed target 153.68 tokens/s. The memory budget is 109.10 MiB.

On this run, decoding the same Conditional file at startup took 14.96 seconds in the serial Stripe reader and 6.31 seconds in the parallel loader. Parallel loading of the earlier Refit file took 0.84 seconds. These are single observations. The parallel loader can use more memory because workers maintain separate buffers.

### First test

INTEL(R) XEON(R) PLATINUM 8573C · [GitHub run](https://github.com/74127418528426leo-del/Test/actions/runs/52124256596) · [Per-prompt data](evidence/comparison.json)

| Reader | File MB | Load s | Tokens/s | Speed ratio | Peak MiB | Cache MiB | Peak ratio | Scores matched |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| PyTorch | 271.17 | 1.48 | 28.09 | 1.00× | 1091.13 | — | 1.00× | Reference |
| Whole | 174.93 | 100.80 | 69.89 | 2.49× | 327.89 | 166.83 | 3.33× | 23,592,960 |
| Stripe | 174.93 | 100.14 | 70.77 | 2.52× | 328.03 | 166.83 | 3.33× | 23,592,960 |
| Paged | 202.48 | 0.03 | 25.13 | 0.89× | 129.32 | 193.11 | 8.44× | 23,592,960 |

Every listed native reader matched 480 of 480 tokens and all 23,592,960 raw scores bit for bit on this host. The reference throughput makes the speed target 280.89 tokens/s. The memory budget is 109.11 MiB.

### Choosing a file

* For the smallest tested download, use Conditional. In the AMD trial the fastest warm mode was Whole at 94.28 tokens/s, versus 15.37 on the original implementation.
* For repeated starts, Refit with the parallel loader was faster to initialize. The AMD worker took 0.84 seconds to load that file and 6.31 seconds to load Conditional. Verification adds time to both paths.
* For low worker memory, Paged used 129.32 MiB on Intel and 133.64 MiB on AMD. It needs a larger archive and the file cache matters.
* To run the original computation with restored files, use the default reference mode. The tests above say how well each alternative matched the original for these examples.

### What those numbers cover

The generation time includes the initial prompt and subsequent output. Model construction, verification, tokenization, file preparation and score dumps are excluded. The load column counts only worker initialization, including conversion and arithmetic checks for the native readers. It excludes the separate launcher verification. Comparing a fresh one-shot invocation requires additional timing.

The original peak includes Python and its tokenizer. Native peak RSS covers the worker from startup through generation. The native launcher is outside that number. Cache is a Linux residency snapshot of the archive file. It can overlap resident memory, and cached pages are reclaimable. The target check conservatively adds cached archive bytes to the native peak. That sum estimates the budget. We did not measure the whole-system peak. There is no 10× memory result under either the worker or the conservative test.

The Whole and Stripe readers use the new Conditional file. Stripe changes the layout in memory so AVX-512 can expand groups of 64 BF16 values using byte shuffles and integer interleaving. The [layout test](test_stripe.cpp) checked 134,479,872 matrix entries and 204,672 dot products per arithmetic order, in both the separate and fused reductions. The 35,136 normalization entries are covered by the original archive checks. The Paged reader uses the larger Fast file. It reads one compressed matrix at a time and expands a single FP32 matrix for the prompt. It pays for a fresh pass through the file for each generated token.

The follow-up adds vectorized arithmetic to the conditional decoder on supported CPUs. The parallel reader uses up to four concurrent packet decoders. Each block has its own destination. The separate verification path digests the source bytes in the original file order. The Refit comparison uses the same Stripe arithmetic and parallel loader on a file that is 610,092 bytes larger. Neither the formula nor the file identity changes between timing and scoring.

### Preserving predictions

The tests cover 20 prompts, reused across runs. A byte-identical model can have different raw scores on different processors or libraries. For the original behavior use the default `reference` reader with the original software, hardware and decoding settings. For an individual check, [score_check.py](score_check.py) compares every output score and always reports the original answer if the reference succeeds. It runs both paths and has no speed claim. A finite sample cannot establish equality on unseen inputs.


## How the new file works

The [original package](evidence/conditional-profile.json) contains 134,515,008 BF16 parameters plus the source header, tokenizer and configuration. The new file also includes the license and notice. It needs only the updated Orchestra decoder to restore the original files. It has no dependency on a second model, a training data set or a lookup service. The two archives used in the comparison are alternative standalone downloads.

The [conditional decoder](native/conditional.hpp) processes a matrix along its shorter dimension. It centers and scales each value using the row and column statistics from Refit. A triangular regression estimates the next value from the coordinates already known. After each vector, a rank-one update revises the estimates for future vectors. The prior controls the strength of that update. All predictor decisions use integer operations. The probability table affects the number of bits required to store the exact value. It never replaces the original value.

The encoder stores the lower four bits directly and uses four interleaved rANS states for the upper bits. Unusual words have a literal escape path. A packet includes the prior, statistics, lower bits, escape data and final states. A decoder starts each packet independently. Keep an updated build because earlier readers do not recognize packet tag 4.

The [search](storage/conditional.py) tried 1,164 settings over 258 matrix packets. For each packet it compared actual lengths, retained the previous representation on a tie and compared the winner's complete decoded bytes against its parent. Every matrix packet shrank. All 61 normalization packets stayed unchanged. The [selection record](evidence/conditional.json) uses null for trials that did not beat Refit. Including the metadata, the savings total 610,092 bytes over 175,540,615 bytes. A second build using the recorded priors produced identical bytes. The complete original checkpoint, configuration and tokenizer matched byte for byte on restoration.

### One-bit negative control

The [integrity test](storage/bitcheck.py) copied the new archive and flipped one bit in the last low nibble of the last matrix packet. Both the intact and modified packets decoded successfully. Exactly one bit of exactly one restored BF16 word differed. The [full-checkpoint verifier rejected the altered copy](evidence/bitcheck.json). No prediction was released. The original archive checksum stayed unchanged.

## What would fit in 27.12 MB?

The complete package must fit in 27,116,581 bytes, or 1.613 bits per parameter before any metadata allowance. The new file uses 10.404. Removing another 147,813,942 bytes would be necessary.

We tested a separate question. Suppose the decoder receives the upper 12 bits of each weight for free. Could a highly local predictor reduce the cost of just the four remaining bits enough?

The [search](storage/lowbits.cpp) visits all 8,407,188 blocks of 16 weights. A block contains four rows of four entries, or 16 consecutive entries in a normalization vector. For a low nibble x, L and U are the low nibbles immediately left and above in the tensor, with zero at a missing boundary. H is the next higher nibble of the same word. We tested the residues of x − aL − bU and x − aL − bH modulo 16 with every coefficient from 0 to 15. There are 496 distinct formulas after accounting for the common b = 0 cases. A constant offset is immaterial to empirical entropy. Predictors can switch freely between blocks.

For each block a decoder is also given its exact residual frequencies at no cost. For an independent symbol table the minimum additive log loss is the sum of f log₂(16/f) over nonzero counts f. For integer arithmetic we round each term down to a multiple of 1/1024 bit before choosing the best predictor. [An independent test](test_lowbits.py) uses powers of integers and bit lengths to reproduce the rounded prices.

| Free information offered to the decoder | Conservative cost for the four bits |
|---|---:|
| Upper bits and fitted table in every block | 53,945,270 bytes |
| Also choose any left and above predictor | 43,055,646 bytes |
| Also allow the other predictor family | 42,027,279 bytes |

[Full counts](evidence/lowbits.json) cover 4,169,965,248 block and predictor combinations. Even granting these advantages, the modeled cost exceeds the entire budget by 14,910,698 bytes. This is a bound for the stated block geometry, residuals and independent symbol costs. It excludes neither general lossless codes nor other forms of prediction, joint coding or structural representations.

## Restoring the checkpoint in parallel

The [parallel restorer](storage/restore_parallel.py) decodes independent packets and writes them to their original offsets in a temporary checkpoint. The tool checks all three digests before publishing the restored directory. The nine local runs on an AMD EPYC 9V74 are separate from the GitHub inference comparison. The operating system could cache file pages across runs. These figures cover reconstruction and verification, excluding interpreter startup, model initialization and generation.

| Workers | Median seconds | Time ratio vs one worker | Highest worker MiB |
|---|---:|---:|---:|
| 1 | 17.97 | 1.00× | 53.98 |
| 4 | 5.81 | 3.09× | 54.80 |
| 8 | 3.55 | 5.06× | 78.05 |

The [timings](evidence/parallel-restore.json) include three measurements per thread count in rotating order. The peak covers the Python process and its worker threads. No claimed inference gain comes from this table.

## Reproduction

Use the [pinned build](README.md#quick-start). The reference reader restores the weights to temporary disk and runs the original PyTorch code. The accelerated modes are experimental. The standalone delivery is the archive. The build dependencies, original reference download and temporary test files are separate.

```sh
bash native/build.sh
python strict/build.py
python run.py SmolLM2-135M-conditional.orc --verify-only
python run.py SmolLM2-135M-conditional.orc "The mountain path" --tokens 32
python storage/restore_parallel.py SmolLM2-135M-conditional.orc recovered --jobs 4
python storage/restore_bench.py SmolLM2-135M-conditional.orc
python profile_adaptive.py recovered SmolLM2-135M-conditional.orc
python storage/bitcheck.py SmolLM2-135M-conditional.orc
OMP_NUM_THREADS=4 python storage/lowbits.py recovered
g++ -std=c++17 -O3 -ffp-contract=off -march=native test_stripe.cpp -o /tmp/orchestra-stripe-check
/tmp/orchestra-stripe-check SmolLM2-135M-conditional.orc
python lab.py generate
python conditional_audit.py
python lab.py targets
```

Use the commands in the [package build instructions](README.md#build-the-packages) to reproduce the selected priors. Omit `--replay` when building to run the entire search again. The complete matrix test runs on AVX-512 BW and DQ hardware. The generation comparison saves new evidence under `strict-out`. The audit checks committed measurements. The targets command exits with a hold unless one configuration passes every sample requirement together.

The [offline report](report/exact.py) also shows continuations reconstructed from the recorded IDs using the original tokenizer. To rebuild the [text samples](evidence/completions.json), run `python report/completions.py recovered`. All 20 input sequences were independently decoded and checked against the test prompts. The reader never consults these examples during generation.
