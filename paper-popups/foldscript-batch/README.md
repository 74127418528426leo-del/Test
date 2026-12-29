# FoldScript Batch

[Instructions for Luna](LUNA.md) · [Editable example](plan.json) · [Timing record](results/benchmark.json) · [Failed and recovered choices](results/recovery.json) · [Binding audit](results/bearing.json)

Search many height targets in one session. Keep the chosen data separate from the workshop's [issued Orchard](../foldscript-v5/README.md). This research tool changes attachment stations in V5. It also tests the experimental two-link binding in [Fast](../foldscript-fast/README.md). The two models have different hinges.

**Start in `paper-popups/foldscript-batch` with Node 20 or later.** No package install or network service is needed. The sibling Fast and V5 directories supply the trusted numerical code.

```sh
node run.cjs
node run.cjs screen
node run.cjs audit
```

The default run considers 11 strips in the Orchard. The first target requests a high centre with two lower groups of ridges. The first choice was within 0.33 mm RMS of the requested heights in the reference run. Its whole-card screen included 765 forward and supplemental positions, 721 reverse reconstructions and eight additional material configurations. The printed Orchard does not match these changed attachments.

### Work with a draft

| Command | Result |
| --- | --- |
| `node run.cjs probe card.json [earlier.json ...]` | Check the source, closed stack, stock corners, family, closest signed hinge turns and strongest simultaneous rise and fall along one driven chain. |
| `node run.cjs rank plan.json [card.json]` | Rank all target sets using nominal and corner checks. No whole-card selection. |
| `node run.cjs batch plan.json [card.json]` | Rank all targets and independently recheck the first target on the complete card. Write candidate data only after that screen passes. |
| `node run.cjs fresh plan.json [card.json]` | Repeat batch without either precomputed table. |
| `node run.cjs binding settings.json` | Reject an impossible endpoint or send the settings to the full Fast evaluation. |
| `node run.cjs screen` | Compute 1,056 binding endpoint decisions, replaying every inconclusive case. Skipped contacts are null. |
| `node run.cjs audit` | Replay all 1,056 binding cases, each with 2,162 poses. Use this for contact counts. |

A new temporary directory contains `summary.json`, `details.json`, `manifest.json` and, when appropriate, `candidate.json`. The manifest ties results to exact input bytes and code hashes. Save the directory with the original input files before leaving an ephemeral machine. A digest identifies bytes. It cannot attest to fabrication, independence or approval. Check the action and failure fields even if the command succeeds.

The default card is Orchard. A different draft must use V5's data-only schema. Keep the recipe in a separate file. List heights in millimetres for **all angles of the first strip**, then all angles of each remaining strip. In this example the first brief asks for 85 and 92 mm on AL3 and 112 and 138 mm on Y at 90° and 180° respectively.

```json
{
  "angles": [90, 180],
  "controls": [
    {"id": "AL3", "stations": [14, 16, 18]},
    {"id": "Y", "stations": [18, 19, 20, 22]}
  ],
  "targets": [[85, 92, 112, 138], [82, 91, 111, 139]]
}
```

Use 1–20 distinct strips, 1–37 increasing angles and 1–4,096 target rows. Input limits are 2 MB per plan and 100 kB per V5 design. Keep each batch below 2,001 local configurations. If coupled ranking exceeds a million search nodes, the tool stops without returning an approximate answer. A blocked batch exits with code 2. Malformed input stops with code 1.

### How the work is reduced

1. An attachment change moves a strip and every descendant. Their axial extents stay constant under the V5 equations. Merge overlapping or touching moving subtrees. Retain all applicable fixed ancestors, pads, covers, stops and spine checks in each group. Disjoint children may still share the same moving parent. Changing the parent couples the children again.
2. Check each local station combination on the original V5 gate. Check all eight stock corners for every nominal survivor in material mode. Reuse only the pinned Orchard table for matching geometry, groups, stations and angles. Every other request falls back to direct solves. Four nominal choices in the table fail, leaving 62 × 8 = 496 material checks. The default 362,797,056 Cartesian choices are a product count. There are 37,324,800 combinations left after material filtering. Neither number counts simulated complete cards.
3. A single height on each independent strip admits direct minimization of squared error. For several angles or coupled controls, optimistic per-coordinate minima bound the unvisited groups. The exact search retains input order for ties, including floating-point ties. Errors are accumulated in the same order as Fast. No curve interpolation or target animation is used.
4. Re-run the complete winning geometry on V5 including every material corner. Any mismatch stops the material-aware path. For historical comparisons the nominal API also reproduces Fast's three-finalist policy. Never use this ranking to approve a physical build.

### Measurements

Local CPU, Node 24.24.0. [The benchmark](benchmark.cjs) offers Fast the entire factored grid once per process, hoists the rejection filter and scores 256 distinct briefs with its original sort. A second baseline packs the same coordinates in a flat numeric array and scans them once per brief. All methods returned the same 256 top choices, heights and RMS errors. There were 254 distinct winners. [The parity check](compare.cjs) also compares all 46,656 nominal acceptance decisions, including 7,776 rejections and all 38,880 surviving station vectors.

| Median of three trials | Fast sort | Packed scan | Batch |
| --- | ---: | ---: | ---: |
| Ranking 256 briefs after setup | 21,269.76 ms | 45.36 ms | 0.115 ms |
| New process, setup, 256 rankings and one complete review | 27.894 s | 2.350 s | 1.396 s |

Warm ranking here was about 185,000× faster than Fast's sort and 394× faster than the packed scan. Each timing of the shortest loop averages 64 batches for timer resolution. The cold workload took about 20× less time than Fast, or 1.68× less than the packed scan. A fresh local index without the published table took 1.984 s in that workload. These are CPU measurements for a fixed job. They exclude checkout, table publication, model inference, rendering, printing and physical work. Results vary by machine.

The timed workload deliberately uses nominal ranking for all methods. Its single reviewed winner **fails** at 0° with 0.22 mm paper, a 3.9 mm gap and a 0.48 mm mount. The separate material-aware run changed 145 of 256 choices. Its first replacement passed the eight whole-card corners. Only that replacement received full confirmation in this comparison. These are parameter changes with zero invention credit.

### Bearing sensitivity

The closed and open rear bearing targets in section are (b, 4−k) and (−0.2−b, k). The adjustable base bearing is the nearer intersection of two circles of the measured radius. Keep the manufactured length fixed under every placement error. If each translation component may deviate by at most e, each link's radius can differ by at most √2 e. A larger residual, including a numerical guard, proves that endpoint impossible. All inconclusive inputs still require the original solver.

The endpoint screen took a median 166 ms against 4,592 ms for the dense audit, about 27.6×. It rejected 1,024 cases by that necessary condition and replayed 32 fits. A separate full audit found 128, 128, 153 and 224 collision cases among 256 placements at each of 0.001, 0.005, 0.010 and 0.020 mm per axis. These are deterministic stress cases. The 10⁻⁷ mm coordinate test is a numerical constraint. The true manufacturing tolerance remains unknown. Nominal fits retain a 0.50 mm side opening and 4.30 mm spine break.

### Repeat the checks

```sh
node --test tests/*.test.cjs
node compare.cjs
node compare.cjs bearing
node benchmark.cjs
```

The tests regenerate both tables from source, exercise interleaved controls, wrong data, ties, complete rejection, contact retention and the original 625-choice grid. The benchmark takes several minutes. For the [reference source](https://github.com/74127418528426leo-del/Test/commit/ab7a100e971754e4132ecca17978b6f595544709), the small numeric checkout needs the files named in [sources.cjs](sources.cjs) at their original sibling paths. The [CI workflow](../../.github/workflows/foldscript-batch.yml) verifies Git trees before running.

A proposed study still needs [V5 review](../foldscript-v5/LUNA.md), independent reconstruction, matching artwork, print and footage checks and [physical evidence](../foldscript-v5/BENCH.md). The study probe compares only the Orchard, synthetic control and explicitly supplied prior data. It measures the largest sampled opposing vertical movement along an ancestor path on a 0.25° grid. The metric cannot verify authorship, perception, continuous safety or a new primitive. The public gallery and original mechanisms stay unchanged.
