# FoldScript V4 · Mechanical Research Laboratory

[Open the studio](https://74127418528426leo-del.github.io/Test/popup-gallery/foldscript-v4/) · [Start an investigation](LUNA.md) · [Evidence](evidence/) · [Build and measure](BENCH.md) · [Production V3](../foldscript/)

**What can a single turning cover actually drive?** V4 is a separate research workspace for testing that question. Each executable study describes the constraints, opening input, proposed effect and a changed control. The solver supplies the spatial viewer, numerical report, animation, comparison data and bench gauges. No production dependencies or V3 approval paths are used.

Try [Shared-Slider Return Petals](https://74127418528426leo-del.github.io/Test/popup-gallery/foldscript-v4/?study=shared-slider). Drag the cover slider past 102°. The orange panel starts descending while the blue one keeps rising. Switch to **Control** to see what happens when the two arms of the first loop have equal length. Select **Outline cover** to inspect the driver behind the leaf.

## Opening notebook

| Study | Primary prediction in the model | Positions with overlap | Unreachable changes | Interpretation |
| --- | --- | ---: | ---: | --- |
| [01 · Shared-Slider Return Petals](experiments/shared-slider.json) | Peak 60.07° at 102.03° of opening, then 37.92° at full open | 757 / 757 | 8 / 16 | Luna's ideal movement reproduced. The flat start is ambiguous. The slider shaft intersects the fixed leaf. |
| [02 · Raised-Spine Petals](experiments/raised-spine.json) | Peak 60.07° at 87.51°, then 34.61° | 199 / 757 | 0 / 16 | A 4 mm hinge height and 0.7 mm pivot height remove the nominal dead centre. The driver crosses the cover starting at 132.75°. |
| [03 · Channel Bridge](experiments/channel-bridge.json) | Same motion as 02 | 0 / 757 | 0 / 16 | An 8 × 22 mm relief cut frees the driver lane. Moving the lower stop from 6 to 5 mm increases its minimum margin to 1.17 mm. Related engineering revision. |
| [04 · Return Shuttle](experiments/return-shuttle.json) | A second slide reaches 28.83 mm at 98.73°, then travels back 14.56 mm | 757 / 757 | 5 / 12 | A different arrangement with two slides. The material conflicts remain open. |
| [05 · Dwell cam](hypotheses/dwell-cam.json) | Proposed pause followed by lift | — | — | Missing one-sided contact law. Zero simulations. |

A row counts each sampled book angle once even when multiple pairs overlap. Variations change one named dimension by ±0.1 mm, with a 2° reachability sweep. No paper prototype, independently verified invention or completed card is claimed. A study can be worth keeping because it fails.

### Reproduction of the first motion

The opening angle θ drives the carriage along the fixed leaf. For the original coplanar setup, its coordinate is

```text
u = 19 cos θ + sqrt(26² − (19 sin θ)²)
d = u − h
cos φ = (d² + a² − b²) / (2 a d)
```

Here h is the fixed pivot position, a the petal arm and b the tie. The first petal uses (3, 22.5, 19.5) mm. Its turning point satisfies d² = a² − b². At 102.0286° the analytic extremum agrees with a separate vector-intersection implementation. The control uses (3, 21, 21) mm. The second petal uses (1, 21.5, 22.5) mm. The [721-row reference](fixtures/luna.csv) is the numerical sweep from the owner's FoldScript Research package dated 2026-12-28. Its values include the carriage, both petals and the first control. The regression test checks every data cell with a tolerance of 5.1 × 10⁻¹¹ in the stated units. The original sweep supplies ideal coordinates only. The stock, shaft and lane assumptions are V4 modeling choices.

## Run locally

Use Node.js 20 or newer and Git. There is no install step. Run from `paper-popups/foldscript-v4` on branch `pop-up-cards`.

```sh
node --test tests/*.test.js
node lab.js audit
node lab.js check experiments/channel-bridge.json
node lab.js run experiments/channel-bridge.json /tmp/foldscript-channel-bridge
node lab.js sheet experiments/channel-bridge.json > /tmp/blank-channel-bridge.json
```

Choose a new, nonexistent external directory for each run. It receives a numerical report, both trajectories in a CSV and printable SVG sheets in Letter and A4. The CSV has one sample every 0.25°. The reverse replay and additional contact angles are summarized in the report. A blank worksheet references the exact study SHA-256. Empty worksheets have no evidential status.

Open [site/index.html](site/index.html) locally or use the hosted link. Select **New study**, choose dimensions or edit JSON and run. Local drafts remain in that tab until downloaded. The web editor runs models only. It cannot append evidence to GitHub or decide originality. The CLI checks hypotheses and physical data. A maintainer can run `npm run build` to embed an audited snapshot and the sibling DM Sans fonts, including their license, in a single HTML file. A published snapshot does not update on every submission. Any newer model can be imported from its JSON file.

## Language

A `foldlab/1` document contains millimetres and degrees. The spine is the x-axis. All links move in a (y,z) cross-section extruded along x. The base runs from y = 0 to depth with its inside surface at z = 0. A closed cover points along +y. It rotates to −y as the book opens to 180°. Its hinge height is `book.spine`. Fixed pivots sit at `book.deck`. An optional cover notch is `book.window = [xCentre, width, reachFromHinge]`. Use [0, 0, 0] for a solid cover.

Use [Channel Bridge](experiments/channel-bridge.json) as the complete input example and [engine.js](src/engine.js) for exact validation limits. A study has a distinct ID, title, testable hypothesis and up to 20 ordered point definitions. Each parameter is a named length. Every referenced point must already exist. Choose the assembly branch explicitly. The only driving input is book angle.

| Operation | Fields after id and op | Construction |
| --- | --- | --- |
| `page` | at | A point on the rotating cover, at a named radius from the spine |
| `anchor` | at | A stationary hinge at a named distance along the base |
| `slide` | from, length, branch, track, lane, width | A prismatic joint. Intersect the circle centred at the input point with a prescribed line. Track is [y₀, z₀, dy, dz, minimum, maximum] with unit direction. Branch ±1 selects the signed root. |
| `pin` | a, b, length, tie, branch, lanes, widths | Intersect circles around a and b. The sign selects a side of the directed centre line. The two links occupy independent x bands. |
| `point` | a, b, fraction, offset | Take a point in the rigid frame of an existing link. Move from a along b−a by the given fraction and offset along the left unit normal in mm. This can drive a new downstream stage. A physical offset bracket still needs to be engineered. |

Each `output` measures a signed link angle or a slide coordinate. `prediction` specifies a zero-based channel, a peak or trough, an interior window no wider than 45° and a minimum subsequent return. At least one unit of approach is required. `control` replaces active dimensions while keeping the graph fixed. Model support requires the predicted event in the design, its absence in the control and at least one unit of separation. This is a model comparison. An experiment may be recorded with negative results.

For a missing physical law use `hypothesis/1` with a concrete experiment, nearest known mechanism, falsifier, risks and prior-art status. There is no executable expression field. Unsupported contact, compliance or friction laws require a separately reviewed solver extension. See [Luna's protocol](LUNA.md) and [the physical trial format](BENCH.md).

## How to interpret the checks

- Each design and control runs at 721 quarter-degree positions forward and backward, plus 36 distinct positions at 2.625° + 5°k for k = 0…35. The reverse pass recomputes the prescribed branch. It cannot detect real friction, hysteresis or passive branch selection. The solver checks rigid lengths, discontinuities, tangent intersections and travel stops. Event refinement is local to the best dense sample. Angles between samples can hide failures.
- Paper occupies rectangular bands with the stated thickness. Where x bands overlap, a separating-axis test checks the two cross-sections. Each pivot is screened with a square around its 1 mm shaft, excluding incident bars and the leaf it is attached to. Link ends are trimmed by the smaller of `jointRelief` and 20% of length at each end for this check. These omissions need inspection. The visually drawn bars retain their full length.
- The guide gap is a nominal space for **one paper layer**. The rail drawing marks the intended path. The carriage body, bearings, pin mounts, guide walls, spine supports and adhesives are absent from the contact calculation. Friction margin is (absolute axial projection − μ × absolute transverse projection) / link length. It estimates a binding risk for a simplified force direction. It cannot predict required torque, deflection, fatigue or paper strength.
- Evidence stores a conservative graph fingerprint, sampled motion fingerprints and the closest earlier trace per output. The latter compares 181 angular samples after subtracting the starting position and dividing by range, taking the lower RMS error over both signs. It can compare curves across different units only as shapes. A zero means the sampled normalized curves agree. The graph comparison intentionally groups some different arrangements. A large distance or new fingerprint never establishes a breakthrough.
- The ledger rejects identical sampled material arrangements despite renamed points, swapped outputs or replacement controls. It rejects reused hypothesis text after normalization. Tiny parameter changes can still be recorded for engineering work. They gain no invention status. No automated test can establish global novelty or authenticate a photograph.

## Integrity and review

Each accepted source has a separately computed [receipt](evidence/) containing its input hash, previous receipt hash, classification and replay result. The writer appends one pair. `node lab.js audit` regenerates every receipt. Compare the head with an independently saved head or a trusted Git commit to detect a lost suffix. A self-contained hash chain alone cannot prove its own history.

[GitHub review](../../.github/workflows/foldscript-v4.yml) uses a pinned release to inspect raw Git data. [The verifier](tools/verify-change.js) requires a single direct commit adding exactly one source and its corresponding evidence file. It rechecks earlier V4 additions, disallows other edits, and replays the ledger from a temporary directory. Data from a proposal never supplies code. A green run establishes reproducibility against the pinned code. It grants no physical, originality or production status. The workflow detects problems after a push. Requiring checks before merge and preventing changes to workflow files depend on repository permissions and branch rules.

There is no automatic route into V3. A maintainer must review any solver release, independently inspect the original evidence, validate physical assemblies and separately authorize any change to production.
