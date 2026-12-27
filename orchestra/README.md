# Orchestra · exact model storage and CPU inference

Orchestra runs SmolLM2-135M from a standalone lossless archive on a Linux CPU. It verifies the original configuration, tokenizer and all 134,515,008 parameters before inference. The default uses the original PyTorch computation. The optional strict CPU reader measures the arithmetic used on the machine and verifies its projections before inference. All experiments use local computation without model agents, hosted inference, credentials for inference or scheduled jobs.

[Conditional archive and 20-prompt test](CONDITIONAL.md) · [Earlier CPU measurements](EXACT.md) · [Storage research](STORAGE.md) · [Earlier direct readers](RESULTS.md) · [Experiment register](EXPERIMENTS.md) · [First CPU comparison](https://github.com/74127418528426leo-del/Test/actions/runs/52040716501) · [Second CPU comparison](https://github.com/74127418528426leo-del/Test/actions/runs/52041051874) · [Stored evidence](evidence/)

## Which file should I use?

| Package | On disk | Recommended use |
|---|---:|---|
| Original three files | 271.17 MB | Reference |
| `SmolLM2-135M-conditional.orc` | 174.93 MB | Smallest tested file. Requires the updated reader. It learns from already decoded weights. |
| `SmolLM2-135M-refit.orc` | 175.54 MB | Loads faster. Reuses the same decoder as BPE. |
| `SmolLM2-135M-bpe.orc` | 175.66 MB | Stores the tokenizer using pairs of prior token IDs. |
| `SmolLM2-135M-adaptive.orc` | 175.94 MB | First row and column probability model. |
| `SmolLM2-135M-compact.orc` | 178.58 MB | Previous format. Select `packed` to convert one tile at a time into the fast layout in memory. |
| `SmolLM2-135M-fast.orc` | 202.48 MB | Shorter startup for the direct CPU path. Select `stream` to read one tile at a time. |

These are alternative, independent files. Each one can restore all three original files. The extension is specific to this project. The earlier `.oq` format below changes the weights. Choose `.orc` for preservation.

The [20-prompt comparison](CONDITIONAL.md) reproduced all 480 generated IDs and 23,592,960 raw scores on each of two CPUs. On the four-thread AMD EPYC 9V74 run, the Conditional archive with `strict-whole` generated **94.28 tokens/s versus 15.37**, or **6.14×** the warm rate of the original call. The worker used 335.92 MiB and there were 166.83 MiB of cached archive pages. A separate four-thread Intel Xeon test reached 2.52× with Stripe. The same inputs were used for both tests. A finite test cannot guarantee equality for every possible input.

For short sessions on a supported CPU, the Refit file with `strict-parallel` loaded in 0.84 seconds on the AMD test, compared with 6.31 seconds for Conditional in that reader. It costs 610,092 extra bytes. These figures exclude the separate verification and tokenization step. Use the default reference path to run the original computation.

For the earlier 16-prompt comparison, see [the whole-prompt test](EXACT.md#normal-whole-prompt-generation). The four-thread `strict-whole` reader reproduced all 384 generated tokens and 18,874,368 scores on 16 prompts. The [vector version](EXACT.md#vector-conversion-follow-up) produced 69.22 tokens/s versus 27.84 for the original Transformers `generate()` call on a Xeon Platinum 8573C. It reached 2.49× warm throughput with 3.33× lower peak worker memory. On an AMD EPYC 7763, the previous scalar version produced 62.33 versus 16.92 tokens/s with identical scores against that machine’s baseline. This test uses the 175.54 MB Refit archive. It does not guarantee every unseen prediction.

On a four-thread Intel Xeon 6975P-C, the prefix reader generated 103.65 tokens/s from the Refit archive, versus 29.35 for incremental PyTorch. Every raw score matched across the eight test prompts. On a different four-thread AMD EPYC 9V74, the BPE fused reader generated 106.71 versus 13.55 tokens/s. Peak worker memory was lower by factors of 3.41 and 3.37 respectively. These comparisons exclude file cache and the native reader’s launcher. Different CPU libraries can give different score bytes on the original checkpoint.

**The 10× target remains open.** A successful configuration must meet all the size, speed, memory and equality requirements together. See [the measurements and limitations](EXACT.md). Build the new offline report with `python report/exact.py`. The earlier report remains available through `python report/build.py`.

## Quick start

Run from the `orchestra` directory on Linux x86-64 with AVX2, FMA, Python 3.12 and a C++17 compiler. Build on the machine where you will run inference. Place one archive here or pass an absolute path. The `.orc` files use the Orchestra reader.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install --index-url https://download.pytorch.org/whl/cpu torch==2.9.1+cpu
python -m pip install -r requirements.txt
bash native/build.sh
python strict/build.py
python run.py SmolLM2-135M-conditional.orc --verify-only
python run.py SmolLM2-135M-conditional.orc "The mountain path" --tokens 32
```

The default `reference` mode temporarily restores the original files and runs PyTorch generation. Allow extra disk and memory for the restored model. To keep a permanent restored copy in a new directory, run `python weights.py restore SmolLM2-135M-refit.orc recovered`. After installation, inference from an archive works offline.

For a separate four-thread recovery, run `python storage/restore_parallel.py SmolLM2-135M-conditional.orc recovered --jobs 4` with a fresh output directory. To compare the score bytes on your own prompt, use `python score_check.py SmolLM2-135M-conditional.orc "The mountain path" --mode whole --threads 4 --tokens 24`. This extra check runs both paths, prints the original answer and exits with an error if the comparison fails. The model runs offline. No prompt or answer is uploaded.

### Choose a reader

| Mode | What it does |
|---|---|
| `reference` | Runs the original generation code. Use this when preserving the original prediction takes priority. |
| `checked` | Runs the strict candidate, compares visible token IDs and returns the original PyTorch answer. Falls back when the candidate fails. Pays the cost of both readers. |
| `strict` | Verifies the CPU arithmetic and executes one token at a time using a packed, lossless layout. |
| `strict-parallel` | Loads up to four packets concurrently, checks each converted matrix and uses the Stripe calculation. |
| `strict-stripe` | Uses AVX-512 BW and DQ to unpack 64 weights per group. Supports whole prompts up to 512 tokens. |
| `strict-paged` | Requires the Fast file. Reads one projection at a time for the prompt and for each output token. File-backed memory matters. |
| `strict-whole` | Runs the whole-prompt matrix operations for 1 to 512 input tokens, then reads the packed weights for each new token. |
| `strict-fused` | Shares CPU threads across projections with the same input and checks the host’s reduction order. |
| `strict-prefix` | Reuses weights across blocks of up to eight known prompt positions and decodes one unknown token at a time. |
| `strict-tiled` | Decodes small groups of rows to thread-local buffers. |
| `strict-window` | Parallel tile decoding from the fast archive with a smaller worker memory footprint. |
| `strict-bf16` | Expands to exact 16-bit weights in memory and uses the same CPU arithmetic checks. |
| `strict-stream` | Reads one projection at a time. Requires the fast package. File caching and storage bandwidth strongly influence its performance. |

```sh
python run.py SmolLM2-135M-conditional.orc "The mountain path" --mode strict-parallel --threads 4 --tokens 32
python run.py SmolLM2-135M-conditional.orc "The mountain path" --mode strict-stripe --threads 4 --tokens 32
python run.py SmolLM2-135M-fast.orc "The mountain path" --mode strict-paged --threads 4 --tokens 32
python run.py SmolLM2-135M-refit.orc "The mountain path" --mode checked --tokens 32
python run.py SmolLM2-135M-refit.orc "The mountain path" --mode strict-whole --threads 4 --tokens 32
python run.py SmolLM2-135M-refit.orc "The mountain path" --mode strict-fused --threads 4 --tokens 32
python run.py SmolLM2-135M-refit.orc "The mountain path" --mode strict-prefix --threads 4 --tokens 32
python run.py SmolLM2-135M-refit.orc "The mountain path" --mode strict-bf16 --tokens 32
python run.py SmolLM2-135M-fast.orc "The mountain path" --mode strict-stream --tokens 32
```

The `--threads` argument sets the strict worker's CPU thread count. Every strict reader is experimental. It checks the projection arithmetic of the current host and stops if it cannot match the trial outputs. Incremental decoding can differ from processing a whole prompt at once. Only the reference and checked modes always return the original generation when successful. Reproducibility requires matching runtime, hardware and settings.

Earlier AVX2 readers remain available with `packed`, `bf16`, `stream` and `dense`. These use a different reduction order and can change raw scores. They require only NumPy, tokenizers and `bash native/build.sh`. Use the fast file for streaming.

### Build the packages

Use the full environment above for the original public checkpoint. Files include the license and notice. Each archive is independently restorable. Choose a new path for each output.

```sh
python reference.py
python weights.py pack .cache/smol SmolLM2-135M-adaptive.orc --mode adaptive
python weights.py pack .cache/smol SmolLM2-135M-compact.orc --mode compact
python weights.py pack .cache/smol SmolLM2-135M-fast.orc --mode fast
python weights.py pack .cache/smol SmolLM2-135M-bpe.orc --mode bpe
python storage/refit.py SmolLM2-135M-bpe.orc SmolLM2-135M-refit.orc
python storage/conditional.py SmolLM2-135M-refit.orc SmolLM2-135M-conditional.orc --replay
python profile_adaptive.py .cache/smol SmolLM2-135M-conditional.orc
```

## Independent checks

* `python lab.py test` builds the kernels and runs the unit tests. Install the full environment to include PyTorch tests.
* `python lab.py audit` checks stored evidence using NumPy, including paired uncertainty intervals, per-question predictions, score array fingerprints, timing ratios and package decisions.
* `python lab.py targets` returns a nonzero status when no single configuration passes every target. An audit can succeed and this check can still reject the performance claim.
* `python lab.py strict` builds and reruns the CPU arithmetic probes, recovery, scoring and actual generation benchmark. It writes `strict-out/strict.json` and leaves archived results untouched.
* `python lab.py generate` compares the whole-prompt, striped (when supported) and paged readers against natural greedy generation. The test records 20 input and output ID sequences, raw score fingerprints, memory and paired durations. It compares serial and parallel loading on supported processors and writes `strict-out/parallel.json`. To run the earlier comparison after building and probing, use `python strict/generate.py --legacy`.
* `python lab.py fusion`, `python lab.py bpe` and `python lab.py prefix` reproduce the four-thread follow-ups. Each tests fresh PyTorch scores against every reader in that run. The prefix experiment rebuilds the optimized archive and compares partial blocks against the single-position path.
* `python lab.py lossless` runs the lossless benchmark, including two archive checks and same-host comparisons. See `direct-out/direct.json`. The committed evidence stays unchanged.
* `python lab.py extended` reruns the longer training comparison with three initializations. A rebuilt short training control can differ numerically across hosts. The archived controls are identified by their hashes.

## Earlier experiments

* **Compressing the same model.** SmolLM2-135M went from 271.17 MB to 140.99 MB at 8 bits. It retained 96.39% agreement with the original top choice on the first sample. Its perplexity rose 0.64% and it lost one previously correct science answer. This version passed the first screening thresholds.
* **Designing a smaller model.** On 65,536 unseen next-byte predictions per seed, the 79,942-byte recurrent design outscored the 1,140,555-byte Transformer in each of three training runs. A 16,697-byte version fit below one sixty-sixth of the reference size but missed the quality threshold twice.
* **Reducing working memory.** On one AMD EPYC 7763 runner, the 8-bit file took 192.56 MiB peak RSS in the packed reader versus 574.75 MiB in the expanded FP32 reader. That test used the same weights, short stream and processor. Device performance can vary.

The byte models learn short-range patterns in English text. They do not estimate general reasoning or chat ability. None of these measurements establishes lossless 66× LLM compression.

## Optional low-bit experiments

Use the `orchestra` directory as the working directory. The small reader takes the original `.oq` file included in the first run's artifact or a copy saved as `SmolLM2-135M-8bit.oq`. The file contains the weights, tokenizer, config, license and attribution. Keep the archive intact. Linux x86-64, Python 3.12 and a C++17 compiler are the tested environment.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install numpy==2.3.5 tokenizers==0.22.1
g++ -O3 -ffast-math -march=native -std=c++17 -shared -fPIC kernel.cpp -o kernel.so
python runtime.py SmolLM2-135M-8bit.oq "The mountain path" --tokens 32
```

For the GitHub artifact, replace the filename with `uniform8.oq`. The same reader accepts the experimental mixed 6- and 7-bit packages from the [follow-up](https://github.com/74127418528426leo-del/Test/actions/runs/51998670706). Run with `--dense` for a portable NumPy comparison that expands all the weights. Use only trusted packages. The tested 8-bit file has SHA-256 `5bf4daacb46d7f89024bf08d9cd7ea5a53bfc5660bd6a631178266090a37c567`.

## Reproduce the experiments

A full run also needs the pinned PyTorch CPU, Transformers and data tools. The default precision scan evaluates 844 interventions, so use the existing receipts for fast checks. First runs fetch the pinned public model and datasets. No private data is needed.

```sh
python -m pip install --index-url https://download.pytorch.org/whl/cpu torch==2.9.1+cpu
python -m pip install -r requirements.txt
python lab.py test
python lab.py audit
python report/build.py
```

| Command | Work performed | Output |
|---|---|---|
| `python lab.py audit` | Recompute allocations, answer changes, paired intervals and decisions from saved measurements | Console |
| `python lab.py train` | Train paired Transformers, then test the two recurrent designs against retrained controls | `compact-out/`, `design-out/` |
| `python lab.py compress` | Profile, pack, reload and evaluate SmolLM2 variants | `out/` |
| `python lab.py protect` | Apply the archived sensitivity profile to new budgets, test on unused examples | `guard-out/` |
| `python lab.py rebuild` | Rebuild the first selected mixed file and the 8-bit control using the archived allocation | `replay/` |
| `python lab.py runtime` | Compile the CPU reader, rebuild files, then verify and time both readers | `runtime.json` |
| `python lab.py all` | Run training, compression, the follow-up and runtime checks sequentially | New local outputs |
| `python report/build.py` | Embed two small checkpoints and the archived evidence into an offline report | `Orchestra-Results.html` |

The offline report runs both byte predictors locally. To sample their raw text output in Python, see [examples](examples/). The pretrained model is a base next-token predictor. Do not expect instruction tuning.

GitHub Actions builds live in the repository's workflows directory. They respond to selected path changes on `orchestra-efficiency` and have manual triggers for use after adoption on the default branch. Jobs have read-only repository access. Running the suite does not publish a model, change the existing project workflows, or merge anything. Archived job downloads expire. The reports and two compact example files are committed separately so they remain available.

## Same-size comparison

The four matched encodings each occupied exactly **73,748,444 bytes**. The score from an average text metric alone would have selected a candidate that lost science answers.

| Encoding | Perplexity ↓ | Next-token accuracy | Agreement with original | ARC-Easy correct / 192 |
|---|---:|---:|---:|---:|
| Original | 36.60 | 35.99% | 100% | 129 |
| Uniform 4-bit | 64.73 | 29.11% | 57.50% | 116 |
| Mixed | 53.10 | 31.24% | 66.00% | 123 |
| Uniform with feedback | 55.74 | 31.34% | 62.27% | 108 |
| Mixed with feedback | 46.55 | 32.39% | 71.63% | 111 |
| Uniform 8-bit, 140.99 MB | 36.84 | 35.84% | 96.39% | 128 |

Each of 211 unique matrices was perturbed at 3, 4, 5 and 6 bits on a small training probe. Exact dynamic programming minimizes the *sum* of observed KL divergences under a byte ceiling. The result uses 79 matrices at 3 bits, 84 at 4, 19 at 5 and 29 at 6. A separate reconstruction arm estimates input covariances on 4,096 training tokens and propagates rounding error to the remaining columns. The tied embedding appears once, without second-order correction.

Four options compete on 1,536 validation predictions. The lowest validation KL wins the compression search. Held-out performance independently determines whether the result passes. The original test uses 64 WikiText-2 paragraphs of 128 predictions each and 192 four-choice ARC-Easy questions. Each continuation is scored by mean negative log probability per answer token. Treat this as a diagnostic sample rather than an official leaderboard score.

The screening limits were chosen for these experiments. The upper paired 95% interval bound on the relative perplexity increase must be at most 3%. The lower bounds on next-token and science accuracy changes must be at least −1 and −3 percentage points, respectively, with top-choice agreement at least 90%. Bootstrap resampling uses whole windows or questions. The intervals do not cover pretraining contamination, corpus changes or generalization to other tasks. They are exploratory across multiple comparisons. Safety, multilingual performance, long-context behavior, coding and general reasoning require further evaluation.

At 107.37 MB on a second sample, the adaptive plan matched 92.59% of the original top choices versus 87.28% for uniform six-bit compression. The adaptive model lost two correct answers and gained two. Its net score of 118/192 was the same as the original. The 124.18 MB adaptive plan matched 95.67% of choices and got 120/192. Neither low-bit plan retained every weight.

## Model creation

The [first trial](https://github.com/74127418528426leo-del/Test/actions/runs/51997042859) tied a Transformer block across four passes. Most degradation was already visible before packing. Its record remains in [compact.json](evidence/compact.json).

The next experiment compared a four-block Transformer with two one-layer LSTMs at the same training exposure of 1,228,800 byte targets per training trajectory, with 64 bytes of context. Each run used identical minibatches for the paired candidates. The last 180 steps branch into conventional training and quantization-aware training with a frozen copy of the model at step 1,020. This adds training work. Equal text exposure does not imply identical training compute.

Three initializations were tested. Each file budget used the best validation result within each seed before the new test split was read. Mean next-byte accuracy was 40.28% for the dense reference, 45.67% for the medium design and 40.17% for the smallest. The medium model used 6-bit embeddings, 4-bit input, 3-bit recurrence and a 5-bit prediction head. The small model used tied 3-bit embeddings and two 2-bit recurrent matrices. Each quality check requires the upper paired 95% interval bound on added bits per byte to stay at or below 0.03 and the lower bound on byte accuracy change at or above −1 percentage point.

The 14.27× and 68.31× ratios compare different architectures. Quantizing the corresponding FP16 recurrent models alone reduced them from 296,482 to 79,942 bytes and from 99,102 to 16,697 bytes. The same-model mean accuracies before quantization were 45.77% and 42.00%. The original 568,064-parameter Transformer varied considerably across seeds. Results from these small networks should not be projected onto billion-parameter models.

The [extended comparison](https://github.com/74127418528426leo-del/Test/actions/runs/52001253917) used 7,200 steps for both a 16,697-byte candidate and a 1,140,555-byte Transformer. On 65,536 new next-byte targets per seed, the compact design beat all three older short training controls. It lost to all three equally trained Transformers. Mean accuracy was 39.87% for the short control, 46.67% for the new compact model and 54.99% for the longer Transformer control. The 68.31× file ratio is between architectures on a byte prediction task.

## Runtime and reproducibility

The binary representation uses groups of 64 weights with a signed FP16 scale. The native reader expands scales to FP32 and holds low-bit codes in 4- or 8-bit lanes. Its C++ kernel dequantizes inside each dot product and the Python decoder uses cached keys and values. The scalar interface processes one stream at a time. The dense mode expands the same archive to FP32.

The CPU experiment uses one thread and the median of three 64-token passes, with a fixed input and separate processes for peak RSS. Both implementations agreed with PyTorch on every top choice for both original archives on this short stream. This checks reader consistency separately from comparison with the uncompressed reference.

A [second host](https://github.com/74127418528426leo-del/Test/actions/runs/51998483732) rebuilt the 8-bit file byte for byte. Its mixed-feedback binary differed. Numerical recalibration may vary across hosts. Check the recorded SHA-256 before attributing a result to an earlier package. The [direct retest](https://github.com/74127418528426leo-del/Test/actions/runs/51998907949) used the exact two original binaries. See [runtime.json](evidence/runtime.json) and [runtime-rebuilt.json](evidence/runtime-rebuilt.json).

## Sources and scope

* [SmolLM2-135M](https://huggingface.co/HuggingFaceTB/SmolLM2-135M) by Hugging Face, Apache 2.0. [License text](APACHE-2.0.txt). The model package marks quantization as a modification.
* [WikiText-2 raw](https://huggingface.co/datasets/Salesforce/wikitext) by the WikiText authors and Wikipedia contributors, CC BY-SA 3.0. [ARC-Easy](https://huggingface.co/datasets/allenai/ai2_arc) by AI2. Inputs are downloaded at fixed revisions and verified by checksum. The repository records scores, identifiers and choices without the full text.
* [LookAtMyQuant](https://lookatmyquant.com/compiler/) motivated whole-model sensitivity probes. [GPTQ](https://arxiv.org/abs/2210.17323) motivated error propagation. The code here independently implements an experimental subset. No guardrail-removal or direction-deletion code is present.

Future work should separate new exploratory data from reserved tests, expand language and reasoning checks, and measure energy on hardware with suitable counters. No general intelligence or energy savings claim follows from file size alone.
