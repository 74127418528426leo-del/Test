# Where the bytes go

The [Conditional archive](CONDITIONAL.md) now uses 174,930,523 bytes. The [new low-bit search](evidence/lowbits.json) tests a second family of predictors. The comparisons below describe the earlier Refit experiment.

The standalone target is 27,116,581 bytes, including the original configuration and tokenizer. The reference weighs 271,165,812 bytes. The [refitted package](evidence/refit-profile.json) has 175,540,615 bytes. Reaching the target leaves 1.613 bits per weight for the entire file. The current cost is 10.440. The remaining gap is 148,424,034 bytes.

## A part that worked

The [tokenizer encoder](tokenizer_codec.py) checks that each new token is the concatenation of two existing tokens. The ordered pairs plus 252 initial vocabulary entries reconstruct all 49,152 entries. The encoder separates the low and high bytes of the left and right indices and compresses these streams with the remaining tokenizer metadata. It requires a byte-for-byte comparison after re-creating the original JSON.

| Component | Original | Previous adaptive | BPE |
|---|---:|---:|---:|
| Tokenizer, bytes | 2,104,556 | 435,844 | 153,656 |
| Complete package, bytes | 271,165,812 | 175,944,997 | 175,662,809 |

The tokenizer alone is 13.70× smaller than the original. The whole file is 1.54× smaller. Both packages contain the same encoded weights. Each has a standalone decoder in this project and requires no separate base model. Original model files and archive digests are recorded in the profiles.

## Optimizing each block’s encoded size

The [refitting pass](storage/refit.cpp) starts with the BPE archive. It tests neighboring scale and signed mean codes for each row or column, pricing both the observed weight symbols and side-table entries. It tries three passes, including a narrower second and third search. For each trial it measures the actual serialized size, including the parameter tables and every escape. Only a strictly smaller packet with byte-identical recovery is eligible. The inference decoder is unchanged. The probability model is free to make a bad prediction because it saves all the information needed to undo it.

[All 258 matrix packets got smaller](evidence/refit.json). The 61 normalization packets remained intact. The pass removed 122,194 more bytes, about 0.07% of the BPE file. Including the original tokenizer and model configuration, the final package is 35.26% smaller than the original. It needs a further 84.55% reduction from its current size to reach the target.

## Can repeated sequences get us there?

[Exact scan](evidence/coverage.json) · [Implementation](storage/coverage.cpp) · [Brute-force cross-check](test_coverage.py)

We examined 268,993,431 length-four windows. Traverse each matrix in row-major and column-major order, only within its boundaries. Use one traversal per vector. Compare the 64-bit words exactly, allowing reversal, a simultaneous sign-bit flip of all four entries, or both. We group equal keys across tensors. Hashes partition the work and never decide equality.

We found 69,722 repeated keys covering 150,455 windows. The union covers 555,735 distinct weights, or 0.413% of the model. Every copied run of length at least four in these traversals would be covered by these windows, including overlaps. We grant all covered words, locations, upper twelve bits of every weight and probability tables to the decoder for free.

Consider the remaining 133,959,273 low nibbles. Restrict each literal to a fixed per-context binary prefix code or the log loss of a fixed per-context independent probability table. The context uses the current word’s twelve upper bits, its immediate left and upper neighbor’s low nibble (zero at edges), and the projection family. Embeddings and normalization share a family. The other seven families correspond to the attention and feed-forward matrices. Contexts do not change during a trial.

In each context, let a symbol appear f times out of n. The empirical frequencies minimize the total log loss over all such tables. The prefix-code inequality gives the same lower bound on total prefix length. Replacing each log term by its integer floor makes a conservative calculation with no floating-point roundoff.

$$
\text{bits} \ge \sum_{c,s:f_{cs}>0} f_{cs}\left\lfloor\log_2(n_c/f_{cs})\right\rfloor
=460{,}263{,}182.
$$

That is **at least 57,532,898 bytes** under those assumptions. The corresponding empirical log loss is about 66.35 MB and the minimum prefix cost is 532,782,310 bits. Even a few bits of arithmetic coder termination slack cannot bridge the gap. This result is restricted to the stated coding costs, copy operations and mandatory symbols. More expressive transformations, learned predictors, mixtures, additional context, shorter copies, adaptive tables or other structural descriptions are outside this bound. It does not prove a universal limit for this checkpoint.

## Can we store smaller factors?

[Rank certificates](evidence/rank.json) · [Exact determinant routine](storage/minor.cpp) · [Small reference checks](test_structure.py)

Each finite BF16 value multiplied by 2 to the power 133 is an integer. We evaluated one maximum-order square minor of each scaled matrix modulo the prime 65,521. All 211 determinants were nonzero modulo the prime. Each corresponding integer determinant is therefore nonzero and every matrix has full rank over the reals. Directly representing a matrix of height h and width w by two dense real factors without any corrections requires an inner dimension of at least min(h,w). Here the total factor entry count is at least 186,789,888, versus 134,479,872 original matrix entries. Entry count alone gives no bit-length bound. Structured factors, rounding and corrections can change the problem.

[Factor experiment](evidence/factors.json) · [Measurement code](storage/factors.py)

We also tested approximate factors while paying for every bit needed to restore the original. Each matrix uses leading singular directions, signed 8-bit factors, a 32-bit fixed-point scale per direction and a rank field. We compare raw and compressed factors, then encode either XOR corrections or signed differences in an ordered BF16 representation with the previous entropy codec. Inverse reconstruction uses only the saved factors and corrections. Every correction stream is decoded and the exact original words are compared.

| Candidate | Factor bytes | Smaller corrections per matrix, summed | Estimated package bytes | Matrices beating adaptive |
|---|---:|---:|---:|---:|
| Rank 1 | 296,583 | 202,126,868 | 202,914,775 | 0 of 211 |
| Rank 4 | 1,221,857 | 197,050,487 | 198,763,668 | 0 of 211 |
| Factors budgeted near 10% | 23,574,304 | 188,430,393 | 212,496,021 | 0 of 211 |

All 1,266 matrix round trips passed. Projected totals include the adaptive package’s unchanged files and vectors, format and length fields, and actual encoded correction lengths. These are payload accounting experiments, without a new archive format. The budgeted rank uses floor(hw / (5(h+w+4))) with minimum one. The BPE improvement would save the same 282,188 bytes from each projection. These trials rule out the tested choices only.

## From the file to arithmetic

The file is smaller than the packed working layout. During inference each packed block represents all BF16 bits, including outliers. The whole-prompt calculation expands the current matrix to FP32 by appending sixteen zero bits per BF16 word. This is exactly the source model’s FP32 conversion on these finite weights. The vector reader uses integer transposes on four-lane CPUs and reverses a column rotation on supported 16-lane CPUs.

An exhaustive [layout test](test_layouts.cpp) checks every FP32 bit in every reconstructed matrix and embedding tile against the original decoded word. Locally both layouts produced 134,479,872 of 134,479,872 exact entries across the 258 matrix packets, on a machine supporting AVX-512. The 35,136 separate normalization entries are part of the independent file identity check. Equality of weight conversion alone cannot certify all future attention or generation calculations.

## Reproduce

Run in the orchestra directory with the CPU dependencies from the [README](README.md), compiled native libraries and the extracted source files in `recovered`. Use a machine with several GB of free RAM. Increasing partitions reduces the scan’s peak working memory. Results for the factor experiment may vary slightly with numerical libraries.

```sh
python storage/measure.py recovered --partitions 4 > my-coverage.json
python storage/rank.py recovered > my-rank.json
OPENBLAS_NUM_THREADS=2 python storage/factors.py recovered SmolLM2-135M-adaptive.orc > my-factors.json
python storage_audit.py
python run.py SmolLM2-135M-refit.orc --verify-only
g++ -O3 -ffp-contract=off -fopenmp -std=c++17 -march=native test_layouts.cpp -o test_layouts
OMP_NUM_THREADS=4 ./test_layouts SmolLM2-135M-refit.orc
```

The storage audit checks the committed counts, identities and arithmetic. The last three commands check the candidate archive and its two working layouts on a supported CPU. The first three regenerate the measurements from the weights. Those are different checks.
