# FoldScript Pulse

[Start a Luna session](LUNA.md) · [Measured timings](results/benchmark.json) · [Binding results](results/hinge.json) · [Automated checks](../../.github/workflows/foldscript-pulse.yml)

Pulse adds two tools to [FoldScript Batch](../foldscript-batch/README.md). It can report the geometry and material limits of an entire shortlist in one pass. It also compares experimental unequal-arm motion against simpler equal-arm folds and tests manufacturing errors. Existing releases, artwork and approval rules remain in their own directories.

## Run locally

Use Node 20 or later. Keep the original sibling directories for Batch, Fast and V5. No third-party packages are required. Start in `paper-popups/foldscript-pulse`.

```sh
node run.cjs
node run.cjs hinge
```

| Command | What happens |
| --- | --- |
| `node run.cjs screen [plan.json [card.json]]` | Return nine composed reports per eligible target. No direct full-card credit. |
| `node run.cjs review [plan.json [card.json]]` | Default. Compose reports, then re-evaluate the first choice with the original V5 solver, nominally and at all eight material corners. |
| `node run.cjs fresh [plan.json [card.json]]` | Regenerate component results and confirm the first choice on the full book. Compare the output candidate with review. |
| `node run.cjs hinge` | Probe 64 fixed-length corrections and deliberately failing full-height rails and spine. Refine a detected transition between consecutive samples. |
| `node run.cjs relay card.json experiment.json` | Compare every submitted change to an ordinary control grid. Test closure faults on all strips. Give the first submitted proposal a full two-direction numerical review, including eight stock cases. |
| `node run.cjs triage card.json experiment.json` | Check simultaneous errors at 0° on the first proposal. Count nominal and eight stock cases separately. Use this inexpensive screen before motion studies. |
| `node run.cjs stack card.json experiment.json` | Apply those same combined errors through the sampled opening and closing sequence. Keep all stock failures. |
| `node run.cjs pair card.json experiment.json` | Test the first proposal with shared ±0.05 mm changes and six mismatches. This is a sensitivity experiment, not a fabrication tolerance. |

A single JSON line points to a new private scratch directory containing the exact input bytes, script and dependency hashes, summary, detailed results and any eligible candidate. Save it before leaving a temporary environment. A blocked V5 plan exits with code 2. An input error exits with code 1. A successfully executed experiment can still contain serious mechanical failures. Diagnostic modes never emit a candidate.

### Plans and design choices

The default is the [Batch example](../foldscript-batch/plan.json). A plan has increasing `angles`, a list of `controls` with `id` and `stations`, and up to 4,096 `targets`. Give the heights at every requested angle for the first strip, then all heights for the next strip. Units are degrees and millimetres. Use 1–37 angles, 1–20 distinct controlled strips and at most 2,000 coupled local configurations. The first brief is the only one selected for full re-evaluation. To change it, reorder the briefs.

```json
{"angles":[90,180],"controls":[{"id":"AL3","stations":[15,16,17]},{"id":"Y","stations":[18,19,20]}],"targets":[[85,92,112,138],[82,91,111,139]]}
```

The example requests a custom grid, so it recomputes the relevant checks. The cached table applies only to the original Orchard and its exact default control and angle grid. Changing a target is inexpensive. Changing geometry, material, station options, strip order or angles requires a fresh table. When coupled controls are interleaved the original Batch optimizer provides the ranking. Do not reorder columns unless you reorder every target to match.

## How a report is composed

For V5 geometry every plate has a constant interval along the binding. Batch joins moving subtrees whose intervals touch or overlap and retains all unmodified ancestors, covers, pads and rims needed by each component. Moving an ancestor makes its entire subtree dependent. A contact across two disjoint changing intervals is geometrically excluded in this grammar.

Pulse stores the extrema of each local screen, including the failures. A successful result covers all 765 nominal forward and supplemental positions and 721 reverse reconstructions for that component. Minimum clearance, edge inset, span, altitude and travel use minima. Maximum residual, jump, tilt and height use maxima. Layout counts and possible contact pairs are derived from the complete geometry. Material cases remain separate. This composition applies only with the pinned model and its fixed X intervals. A swinging arm leaving its X interval or a different collision rule would invalidate the factorization.

All 66 nominal entries and 496 stock entries of [the table](reports.json) are regenerated in the tests. A composed report is a prediction derived from local solves. Multiple failing groups produce a list of local witnesses. Their order does not establish the first whole-card failure. A direct review always invokes the original solver on the unpartitioned selected card. A disagreement stops the run.

## Experimental unequal arms

Supply a V5 reference card plus a separate data-only experiment file. An example for the Orchard follows. It deliberately reproduces a known equal-arm geometry as a negative control.

```json
{
  "grid":{"driver":"A","ids":["A","AL1","AL2","AL3"],"stations":[26,27,28],"lengths":[45,46,47]},
  "changes":[{"id":"A","parts":{"A":{"q":[27,27],"L":[46,46],"sign":-1}}}]
}
```

A change supplies the attachment distances and two manufactured lengths of each edited strip. Omitted strips retain their original dimensions. Each sign selects one circle intersection and stays fixed. Each side's lands and outlines are validated. The selected proposal is the first entry in `changes`. Only its nominal and material sweeps and closest eligible control receive full review. A grid may use at most 10,000 station/length pairs and 80,000 observed strip combinations. Up to 256 changes are accepted. Choose observed IDs before inspecting the score. Include the actual driver and its visible followers.

For every valid equal-arm control, the comparison engine records Y and Z for each observed tip on 37 book angles. A running sum of squared distances can only increase. A candidate is skipped only once the prefix bound cannot improve the best distance. Grid order breaks ties. The first proposal is compared with up to 20 nearest controls until one passes the full nominal and eight-corner screen. The grid changes one ordinary driver and keeps its descendants fixed. A weak match to that limited grid does not establish originality.

The experimental solver uses complete rectangular plate envelopes. It retains all covers, rims and root shims. Cutaways can cause false alarms. It never treats a passing proxy as a physical clearance guarantee. The V5 equal-arm gate is still authoritative for its own grammar. The new solver neither changes that grammar nor certifies a new primitive.

## Error studies

`relay` challenges each attachment or arm on each side independently by ±0.001, ±0.01 and ±0.05 mm at closure. `pair` instead adds ±0.05 mm to both corresponding distances, then adds 0 or a signed 0.001, 0.005 or 0.01 mm mismatch to side 1. Each test freezes the changed geometry before evaluating motion. It changes one pair at a time. Runs stop each failed sweep at the first detected problem and preserve the witness. An independent-error survival count at 0° and an all-corner motion count have different meanings.

### When small errors accumulate

Use `triage` first. It tests every attachment and both arm lengths together at closure. For each distance, side 0 receives ±0.05 mm. Side 1 receives the same shift plus a signed mismatch. The four studies use mismatches of 0, 0.001, 0.005 and 0.01 mm. Dimensions stay fixed for the whole test. A failure records the actual row, part names if available, stock, angle and cause. A passing result at 0° leaves the entire motion untested.

Run `stack` for a motion study with the same inputs. Each row tests nominal stock and eight material extremes. Each individual test stops on its first detected problem. The detailed results give the number of poses actually reached and all failed conditions. A stock index of 0 indicates the nominal dimensions. For up to seven strips, a separate count covers every possible combination of common shift signs at nominal closure with zero mismatch. That count has no material or motion credit.

Both commands use a deterministic two-level design. Read the strip order in `details.json`. Each attachment and length occupies a pair of columns in that order. For zero-based field i, the common sign uses column 2i+1 and the residual uses 2i+2. A sign is negative if an odd number of bits are set in the bitwise AND of the row and its column. Each pair of active columns visits all four sign combinations equally often. With seven strips there are 32 distinct patterns per magnitude. For larger mechanisms the number of rows increases. These rows can miss higher-order interactions. They do not predict yield or establish cutting tolerances. If a strip envelope fails, inspect the actual cut contours before concluding there is a physical collision.

The moving binding uses Fast's separate two-link model. Filling the side rails or spine still collides. Bisection narrows a sampled contact bracket. It cannot exclude an earlier transient between samples or measure a real gap. A fixed-length fit presumes ideal measurements and locking. Tape, imposed bending, material grain, friction, wear, locking slip and actual assembly are untested.

## Verify the measurements

```sh
node --test tests/*.test.cjs
node benchmark.cjs
```

[The benchmark](benchmark.cjs) compares 24 distinct Orchard choices from the pinned Batch release with Pulse. It checks all fields and the serialized digest of 216 nominal and stock reports across three rounds. It measures the table load, materialized reports, optional single direct recheck and fresh table construction separately. Both paths operate in memory. The Batch baseline uses its existing material-aware index and calls its complete confirmation on every requested report. Ranking alone is already inexpensive in Batch. Pulse helps when the researcher needs engineering measurements across the shortlist.

| Local reference run on Node 24.24.0 | Median time |
| --- | ---: |
| Batch with 24 complete confirmations | 32.939 s |
| Compose 216 reports with the published table, including load | 7.835 ms |
| Compose those reports and fully recheck the first design | 1.292 s |

The local run measured about 4,204× for the report stage and 25.5× with the single direct check. Building the table afresh took 8.39 s in a separate run. Direct checks and composition are different kinds of evidence even when all numeric results agree.

A comparison that requires 24 separate direct confirmations must still pay for them. Startup, file output, checkout, inference, media production and physical work are outside the timed scope. Speed varies by hardware. The timing record supplies the raw data. Do not multiply these gains by older comparisons against different solvers.

No public tests establish a private draft's success. A real design needs [V5 research review](../foldscript-v5/LUNA.md), matching patterns and motion, physical measurements, two independently assembled copies and 25 documented cycles each before the project's reliability review.
