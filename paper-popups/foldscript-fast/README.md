# FoldScript Fast

One command screens a moving binding, tests manufacturing errors, searches for opposed wing motion and tunes several Orchard attachment points. The research tools live beside V5. The issued book, V5 acceptance rules, earlier engines and public gallery stay unchanged.

[Start here for Luna](LUNA.md) · [Results of the combined run](results/sprint.json) · [Binding failures](results/stress.json) · [Orchard finalist](results/grid.json) · [Bench requirements](../foldscript-v5/BENCH.md)

## Run

In a checkout of the pop-up-cards branch, use Node 20 or newer. No install, account, GPU, service or network is needed to run the solver.

```sh
cd paper-popups/foldscript-fast
node --test tests/*.test.cjs
node sprint.cjs
```

The second command writes a new private temporary folder and prints a brief summary, including the path to the detailed files. Inspect the first contact in `stress.json`, all selected candidates in `candidates.json`, and the selected attachment positions in `city.json`. The manifest includes hashes. Preserve evidence before the temporary folder is cleaned up. No command submits, publishes or certifies a design.

If only one file can be retrieved, [fast.cjs](fast.cjs) is self-contained for the experimental binding. Run `node fast.cjs check`, `node fast.cjs stress` or `node fast.cjs search 10000 3`. The Orchard tools need the original V5 gate, model and card files. They check all three source digests before loading them.

## Measured performance

Measured locally on Linux x86-64, AMD EPYC 9V74, Node 24.24.0 and Python 3.12.16 with NumPy 2.3.5. Ratios describe the named workloads on this machine. They do not predict model inference speed, token charges or the time required to build a finished physical card.

| Workload | Before | After | Ratio | Comparison |
| --- | ---: | ---: | ---: | --- |
| Binding replay, 2,162 poses | 31.712 s | 0.102 s | 312.0× | [Median of three cold processes each](results/parity.json) |
| Orchard, 625 combinations | 58.028 s | 0.529 s | 109.6× | [One full run versus slowest of three factored runs](results/grid-speed.json) |
| Orchard, 37 edits to one strip | 3.953 s | 0.529 s | 7.47× | [Median of three batches](results/orchard-speed.json) |
| Combined search and stress run | No prior equivalent | 3.287 s | — | [Three cold runs including writing results](results/sprint-time.json) |

The binding benchmark includes process launch, geometry, collision evaluation and the summary. The original Python program writes a JSON file and prints a log. The Node program prints its summary to stdout. Extraction, additional parity tests and physical work are excluded. The fastest Python run divided by the slowest Node run was 289.5×. A separate comparison checked 31,741 numeric values, hit lists, pair IDs and the same 721 intentionally colliding positions. The largest absolute numerical difference across reported quantities was below 2.3 × 10⁻¹³. These results use the unmodified study scripts as reference. See [the comparator](bench/parity.py) for exact input digests.

Both Orchard benchmarks time nominal screening. The 625-case comparison also checks four ridge heights on every survivor. The comparison includes building the groups and their results. It excludes loading modules, writing files, choosing a winner and rechecking that winner with all material cases. The combined run includes final checks. Changing many points in one coupled region offers little opportunity for reuse.

## What the study revealed

The original study used a two-link moving cover and two slotted rockers. The wing on C descends while B is still rising. The model still has a 0.50 mm side gap and a 4.30 mm break in the spine edging. A continuous wall hits the linkage starting at 11°. The nominal 4.90 mm stack fits its cover footprints. The design remains blocked.

- The original dimensional check found ten stop interferences among twenty separate ±0.05 mm changes. The full-solid extension found **18 of 20** with collisions. All 18 already had contact at zero. The remaining two still shift the cover footprint. These deterministic scenarios are sensitivity checks. They give no probability of manufacturing failure.
- In the [closure cross-check](results/controls.json), the original Python solid routines with perturbed coordinates and fixed manufactured lengths agreed on all 132 contact pairs across those 20 closed poses. Both calculations use the same contact exemptions. No human bench test has been performed.
- The experiment [drew 10,000 settings](results/search.json) for the pin position, transfer lever and two pivots. The 37-angle screen retained 389. Three separated motion traces reached dense replay and material-error checks. They failed 16, 18 and 16 of 20 dimensional cases respectively. None improved the baseline minimum of opposed wing excursions. Selection is heuristic. Many coarse survivors never received a dense check. The search gives no global optimum or invention credit.
- In the [625-case Orchard run](results/grid.json) 125 choices caused Y to touch W at zero. Of the remaining 500 the selected attachment set gave a 0.318 mm RMS height error for four example targets. A complete unpartitioned V5 screen and eight stock cases ran for the selected design. It is a dimensional study. Its new marks are absent from the issued patterns, and the original exterior spindle remains.

## Does the proposed stop adjustment fix closure?

Run `node calibrate.cjs` for the [calibration controls](results/calibration.json). Every comparison uses all 2,162 positions. In the 20 single-error cases the original 18 sets of collisions fall to 14 after exactly fitting the two front stops to the calculated closed height. This leaves other parts at risk.

Consider the 16 misplaced-pivot cases separately. Cutting a matching link fixes modeled collisions, but every case misses at least one target endpoint. The worst discrepancy is 0.231 mm. The second control adjusts another pivot coordinate and the link length jointly. It equates squared link length at both required cover origins, (0, 4) and (−0.2, 0). A misplaced rear Y coordinate changes the target base Y. The other three error types change the target rear Y. This recovers all 16 nominal endpoints and sweeps in the model. It would require a second placement correction of up to 0.0834 mm and exact link sizing.

Adding ±0.01 mm residual length error to those 16 corrected cases gives 32 more sweeps. **Twenty have failed samples and all 32 miss the ideal endpoints.** A deviation larger than the 10⁻⁷ mm numerical test is an endpoint mismatch here. This threshold does not represent a human cutting tolerance. The experiment shows why the next design needs to tolerate play. Edge openings, pivot retention, adhesive, real loading and tear-out remain unresolved. These hypothetical corrections are unsuitable as fabrication instructions.

## Why the calculations are faster

The binding solver builds its 53 solids once. It precomputes the 176 potentially interfering pairs from fixed axial locations and the reference joint exclusions. Every pose updates the moving frames. Disjoint bounding boxes are rejected before projecting the remaining pairs onto the four rectangle axes or checking circles. No output curves are fitted. The program solves the loop fresh on all 721 forward, 721 reverse and 720 intermediate poses. Replay checks the same state equations in both directions. Real friction, buckling and wrong-branch deployment require physical investigation.

The V5 grid varies only the station q along a parent's surface. A moving part's X extent stays fixed. Merge every touching or overlapping X interval, including the parent and all its children. Each resulting group uses the original V5 solver with both covers, stops, shims and spindle constraints. No pair of parts in distinct groups can make contact in the modeled motion. Controls in the same group are evaluated together. With four controls in different groups, five choices each, seven untouched groups and eleven groups overall, 27 local evaluations account for the whole 625-way grid. Any changed geometry requires repartitioning. No cached answers persist across invocations.

[grid.json](grid.json) is an editable example for scratch copies. Select the desired book angle, part IDs, possible attachment stations in mm and desired ridge heights in mm. `node grid.cjs recipe.json` ranks the exact nominal survivors by RMS height error. It tries the first three in order until one survives the full-card and eight material checks. `node orchard.cjs Y 16 25 0.25` tunes one part. Both commands accept a final optional path to a V5 design file. Only the V5 study workflow can evaluate a V5 research submission.

## Reproduce and challenge

```sh
node bench/grid.cjs
node bench/orchard.cjs
node bench/sprint.cjs
python3 -I bench/parity.py /private/path/FoldScript_Enclosed_Binding_Evidence.zip
python3 bench/stress_check.py /private/path/FoldScript_Enclosed_Binding_Evidence.zip
```

The last two commands require Python, NumPy and the maker's original research archive. They extract six fixed, hash-checked files into a new temporary directory. The archive stays private. The other commands need only Node. Performance is recorded separately from correctness and can vary on shared runners.

This is an experimental accelerator for two specific families. It cannot certify a new joint, guarantee motion between samples, model every fastener or determine originality. Keep the bulk invention campaign paused. Follow [the V5 research rules](../foldscript-v5/LUNA.md) and obtain independent physical evidence before any reliability claim.
