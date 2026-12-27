# Can one lossless model meet the three 10× goals?

**No tested configuration met them together.** See the [follow-up with the 175.94 MB file and CPU arithmetic checks](EXACT.md). The rest of this page covers the earlier direct readers. Both new archives reproduce the three original SmolLM2-135M files byte for byte. The native CPU kernel can multiply from compressed data without holding a full expanded checkpoint. For identical arithmetic to the original implementation, use the default `reference` mode in [run.py](run.py).

[Run instructions](README.md) · [First benchmark](https://github.com/74127418528426leo-del/Test/actions/runs/52040716501) · [Follow-up benchmark](https://github.com/74127418528426leo-del/Test/actions/runs/52041051874)

## Performance on the follow-up runner

AMD EPYC 9V45, one CPU thread, batch size one. The table uses the [second run on one machine](evidence/direct.json). Each row reflects a single configuration. Its file includes all the information needed for exact recovery. The dense row is a native 32-bit control loaded from the fast archive.

| Reader | Archive on disk | Tokens/s | Speed vs PyTorch | Process peak | File cache snapshot |
|---|---:|---:|---:|---:|---:|
| PyTorch, original | 271.17 MB | 21.65 | 1.00× | 1,091.70 MiB | 256.60 MiB |
| Native dense control | 202.48 MB | 60.30 | 2.78× | 524.76 MiB | 193.11 MiB |
| Compact file, original BF16 in RAM | 178.58 MB | 97.57 | 4.51× | 268.33 MiB | 170.31 MiB |
| Fast file, directly packed | 202.48 MB | 91.78 | 4.24× | 203.90 MiB | 193.11 MiB |
| Compact file, converted to packed | 178.58 MB | 86.33 | 3.99× | 210.64 MiB | 170.31 MiB |
| Fast file, streamed | 202.48 MB | 53.15 | 2.45× | 10.75 MiB | 193.11 MiB |

The directly packed reader ran 1.52× as fast as native dense on the same CPU. Part of the 4.24× gain over PyTorch comes from changing the runtime. The first [EPYC 9V74 run](evidence/direct-first.json) measured 19.42 tokens/s for PyTorch, 62.36 for native dense, 98.28 for BF16, 90.73 for directly packed and 48.96 for streaming. Different runners can produce different ratios.

## How to interpret the numbers

* **File size.** A tenth of the original package is at most 27,116,581 bytes or 1.613 bits per weight, including metadata. The measured [per-tensor empirical entropy](evidence/entropy.json) of BF16 words was 10.543 bits per weight. This is a diagnostic for coding individual values. It does not rule out a future method using more structure. The compact package saves 34.14%. The fast package saves 25.33%. Restore files and the runtime executable are separate from the archive size. In reference mode allow disk space for the expanded checkpoint too.
* **Speed.** A pass makes 64 successive one-token calls with cached keys and values. The median of 12 durations covers four fixed prompts, each repeated three times, after an untimed warm-up. Timings exclude download, loading, tokenization, integrity checks and compilation. They measure throughput on a known token stream. Generation is checked separately. For the follow-up, a 10× pass requires 216.53 tokens/s.
* **Memory.** Reports show peak RSS of each model process including loading and runtime state. The native process starts with token IDs. Its Python launcher and tokenizer are outside its peak. PyTorch includes its framework and tokenizer. The cache column is a separate Linux file-page residency snapshot for the weights or archive, measured with mincore. It can overlap mapped memory. Streaming requested about 203 MB of data per token. The file was cached, so peak worker RSS alone overstates whole-system savings. No claim is made for cold storage, power consumption, other devices or long contexts.
* **Agreement.** All four native readers and the compact conversion produced the same 256 next-token choices and 64 greedy continuation tokens as PyTorch across English, Spanish, arithmetic and code inputs. The same positions were tested on both CPUs. The 12,582,912 raw scores matched the native dense control byte for byte. Against PyTorch the largest absolute difference was about 0.00024033. Only 488,359 raw scores were exactly equal. A near tie can flip on another prompt. Matching these choices does not establish universal prediction identity or correctness.
* **Recovery.** The [progressive archive experiment](evidence/exact.json) checked the recovered PyTorch model on a different sample, matching all 402,653,184 log probabilities at 8,192 positions and the 192 science answers, including 85 errors. The two new archives recover the same pinned model, configuration and tokenizer. The follow-up compared full recovered file digests, tested the public command line and confirmed that changing a byte prevented use. Reference mode preserves the source checkpoint and runs the original scoring implementation. Reproducibility still depends on the inference environment and settings.

The test suite checks that the saved measurements are internally consistent. A passing test suite is independent of the 10× decision. Run `python lab.py audit` and `python lab.py targets` from this folder. The latter deliberately returns a nonzero status while no configuration passes all requirements. [Experiment methods and further reading](EXPERIMENTS.md).

## Archive fingerprints

| File | Bytes | SHA-256 |
|---|---:|---|
| Compact | 178,582,740 | `3dbb65ee09b5eca362ed5cc86c9ef8937ce9cb470e8557b8d195609dd689b3c5` |
| Fast | 202,482,364 | `e0153a302f75ce9dc7ccc92d0d9bef9dda9220c46fbcd52794621f429ff9dd1f` |

Regenerate the entropy report with `python entropy.py recovered` after following the [recovery instructions](README.md). The small byte-level models are independent experiments and do not enter any of the above comparisons.
