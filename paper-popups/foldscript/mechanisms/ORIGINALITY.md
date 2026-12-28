# What counts as an original movement

[Create a motion](https://74127418528426leo-del.github.io/Test/popup-gallery/foldscript/#create) · [Inspect the 100-card audit](https://74127418528426leo-del.github.io/Test/popup-gallery/foldscript/#audit) · [Luna operating instructions](START_HERE.md)

**Originality v3 applies to every proposal from 0104 onward.** One unusual part can no longer qualify an entire card. The main event has to involve at least two distinct carried movements, physically linked to the same root, visible together and arranged in a way absent from the earlier designs. Most of the carried paper must participate. At least one of the two paths must take a hinge route that has never appeared in this archive.

## What the evidence supports

| Claim | Evidence required |
| --- | --- |
| Historical proposal | Preserved source and original linked receipt. The earlier rules remain attached to the historical record. |
| Motion candidate | All v3 checks below, using the full archive. This is the highest automatic grade. |
| Reviewed proposal | A separate account of the mechanism, visual sequence, closest comparisons, print layouts and weaknesses. The reviewed handoff checks the source binding and specific visible moments. |
| Successful paper prototype | A physical build from the exact file. Record stock, thickness, scale, glue, failures, measurements, continuous opening and closing, and at least three slow cycles. |
| New mechanical principle | A separate engineering investigation with prior-art references, a new or materially different kinematic constraint, a derivation of how the fold drives it, a testable prediction, an independent reproduction and physical evidence. Explain why an existing arrangement cannot do the same job. |
| World first | This repository cannot establish that claim. Distinguish a scoped prior-art search from a proof of priority. |

The present solver uses ridges and plumes on moving creases. A new combination can be beautiful and useful. A high score cannot turn a combination into a newly invented joint. If the request specifically calls for a breakthrough, report the number actually demonstrated, even when it is zero.

## How we decide

All tests are mandatory. Thresholds are engineering screening choices for this archive. No score is a probability of originality, a measurement of beauty or a safety margin for real paper.

| Test | Required evidence |
| --- | --- |
| Real construction | The same program drives animation, paper surfaces, glue targets and both print formats. Check 721 positions at 0.25° increments. Preserve the original collision, alignment, margin, height, print layout and perimeter tests. |
| New hinge tree | A structure absent from the complete archive after removing part IDs, order, repeated identical branches and a global leaf swap. A new palette, caption, dimension, timing or spine location cannot buy this result. |
| Individual motion | Each credited passenger travels at least **12 mm** relative to the book bisector. It has distance **≥ 0.180** to every earlier track of its type, including root ridges. Measure 37 positions at 5° steps and separately test 36 intervening positions from 2.5° through 177.5°. Require the minimum on both grids. |
| Strong linked pair | Both witness paths must score **≥ 0.200 on each grid**. One must reach **0.220** on the primary grid. A pair just above 0.180 no longer qualifies. |
| Sustained separation | For every comparison, distance must reach **0.100** at **18 of the 36** non-closed positions or more. Both the direct and reflected sequences must satisfy this. A final-frame surprise alone fails. |
| Real contribution | Each credited part has at least **360 mm²** of moving face area and **3%** of all moving paper. Count the cut polygons of slopes and feathers. Exclude glue tabs and the book. |
| Independent trajectories | Award one credit per mirrored route at most. Every two credited paths differ by **≥ 0.055** RMS in normalized tip travel. Paths of the same type also need **≥ 0.130** combined distance from one another. This measures distinct trajectories within a single driven card. |
| New linked pair | Two credited parts on the same root must have a previously unseen relationship. Compare both ordered hinge routes, terminal types and depth of their shared ancestry, allowing exchange of the pair and global reflection. Two old designs placed side by side fail. |
| Whole composition | Credit at least **two thirds** of all passengers, **two thirds** of all carried face area, and **30%** of the entire moving face area, including root carriers in that last denominator. Each root must contribute. Repeated copies stay in the denominators. |
| Weighted distance | Compute the carried-area-weighted mean of each passenger's nearest distance, counting at most 0.250 per passenger. Require **≥ 0.170**. An extreme outlier has limited influence. |
| Visibility | Compute **91 orthographic projections**. Each credited part must be exposed at **four or more opening angles** across **two or more cameras**. The new linked pair must be exposed simultaneously at **three or more angles** across **two or more cameras**. In at least three shared angles across two cameras, both paths must also differ by 0.100 from every comparable earlier track under both reflections. Include a moment between 45° and 135°. |
| Editorial integrity | Use a distinct title and caption after normalization. Require at least 12 letters and three distinct descriptive words. Compare letter sequences and word sets after normalizing case, accents, numbers, punctuation and common fillers. Reject near-copies, repeated text with suffixes, invisible controls, common mixed-script disguises and obvious unsupported claims. This heuristic can miss paraphrases or flag genuine similarities. These checks earn no mechanical credit. Review the wording separately for meaning. |

### What the numbers measure

For each part, the [trajectory code](../src/kinematics.js) records the change in its tip and its bearing in a frame that rotates with the card's bisector. Tip displacement is divided by closed reach. The squared distance at an angle is the sum of squared normalized displacement differences plus half the sum of squared bearing differences. Take the root mean square across non-closed positions. Use the closer of the two consistent leaf orientations. Each passenger is compared against every earlier track of its own type, so taking parts from different cards still encounters those earlier tracks.

The [selection code](../src/originality.js) examines all compatible subsets of the maximum eleven passengers. A single subset must satisfy every requirement. The earlier 13-position, 6 mm, 0.105 test still runs as a preliminary filter on new submissions. The new checks use unrounded values. The separate intervening-angle sweep uses freshly solved geometry at each angle. For speed, the implementation omits this second comparison when the first one has already failed. Rounding in the report is for display.

The [visibility screen](../src/visibility.js) uses the clipped paper outlines, projected at one sample per square millimetre. Depth determines which piece is in front. Book leaves and tabs can obstruct a part. Only opaque moving material contributes. Exposure requires at least 60 mm² and 5% of the part's actual face area in one view. Views cover front, back, left, right, above, below and oblique. Angles run from 0° to 180° by 15°. The closed book covers the moving parts. The 91 projections measure visibility, not artistic merit. The contact sheet uses the same directions, with textures.

### Look for a reason to reject it

1. Hide the artwork mentally. Describe the cause of the reveal using the two actual hinges. If only the illustration changed, reject it.
2. Compare with the closest older part for each path, using matched angles. Explain the visible improvement and one cost, such as extra thickness or harder access to a tab.
3. Watch the front and the silhouette. Check that the moving pieces can be followed at normal speed, that the middle has an intentional reveal, and that the fully open form reads as a coherent sculpture. Reject clutter and hidden main movements.
4. Reverse the sequence. Inspect both print formats, glue access, edge entry for scissors, thin webs and layered closing. A simulation cannot establish paper friction, springback, thickness or fatigue.
5. Record the strongest remaining objection. Withhold a design whose central effect fails. Work outside the archive on the next idea.

## What happened to the 100 earlier proposals

The [reproducible audit](OriginalityAudit.json) covers **0004–0103**, replayed in order. Each entry was compared only to the seven reference cards and proposals already present at its arrival. It excludes itself and later submissions.

| Measurement | Result |
| --- | ---: |
| Original standard | 100 / 100 |
| Repeated a caption elsewhere in the batch | 100 / 100 |
| Only one carried part cleared the old test | 82 / 100 |
| Old distance from 0.105 up to, but excluding, 0.120 | 23 / 100 |
| New primitive types in the batch | 0 |
| Documented physical prototypes in the batch | 0 |
| New structural tree alone | 74 / 100 |
| Individual paths clearing distance, duration and travel | 16 / 313 |
| Cards with at least two such paths before visibility and route checks | 1 / 100 |
| Cards with two independently credited paths | 0 / 100 |
| All v3 mechanical requirements, ignoring captions | **0 / 100** |
| Positions and projections computed | 72,100 and 9,100 |

[Amber Crown](proposals/0007-amber-crown-f8a4a3ed59528af2.fold) is the instructive near miss. C and D both had high individual scores. Both were inverted ridges on different roots. C was visible at only three sampled angles. There was no new jointly visible pair on one root. The original source remains available for study.

Run from `paper-popups/foldscript` with Node 20 or newer.

```sh
node mechanisms/luna.js claims
node mechanisms/luna.js verify
node mechanisms/retrospective.js > /tmp/foldscript-retrospective.json
npm test
```

The [release snapshot](ReleaseChecks.json) identifies the frozen prefix. The test suite recomputes the historical results and checks them against the snapshot. The [writer](luna.js) verifies the earlier 103 proposals and seven reference files against a pinned chain digest. A renamed or removed historical tail fails even if the short filename receipts were rewritten. A revalidated post-baseline entry must pass v3. The [handoff](handoff.js) also checks that exactly one new file was added, requires a bound review and supplies the expected Git blob. The [independent Git check](verify-commit.js) reads review evidence from the commit, recomputes the motion from the exact blobs and rejects changed history or a modified validator. Packaging refuses new records without a verified chain. A post-push check cannot prevent a direct write on an unprotected branch. A receipt or review does not establish a person's identity, honesty or physical testing.

## If the goal is a breakthrough

Use the [research protocol](RESEARCH.md). A proof of novelty in the archive is narrower than proof of a new mechanical principle. The automatic result stays at **motion candidate**, even if every numeric test passes.
