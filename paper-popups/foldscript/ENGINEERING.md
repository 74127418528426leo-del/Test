# From paper coordinates to a moving book

## Coupled hinge extension

The [Motion Lab reference](mechanisms/README.md) covers ridge and plume geometry, contact conventions, sampled collisions and motion comparison. The wall-chain rules below describe the earlier scene mode.

## Shared geometry

The [parser and compiler](src/compiler.js) accept data only. No program text is evaluated. A validated program produces a list of flat part polygons in [geometry.js](src/geometry.js). Each face carries a rigid map from the paper coordinates to a 3D point for any requested angle. Shared edges within a part become creases. The remaining perimeter segments become cuts.

The [print layout](src/print.js) translates whole parts with their tabs and labels. No print scaling is used. The same face polygons clip the [artwork](src/art.js) in the SVG sheets and provide alpha masks for the [viewer and film](src/render.js). Print-only marks include the registration dots, scores, tab labels and glue destinations. The simulation hides those annotations. Near coincident glued surfaces, a small depth ordering bias keeps the paper backs from flickering. The model dimensions do not change. At complete closure, only the exterior covers are visible.

## Kinematics

Choose x along the spine from left to right, y toward the reader, z up. Let θ be the interior angle. Let s and c denote sin(θ/2) and cos(θ/2). The front leaf follows F = (0,1,0) and the rotating rear follows R = (0,cos θ,sin θ).

For a rear drive of free length r at offset b, put q = b/r and v = √(1 − q²s²). The wall direction N and drive direction D are

```text
N = (0, cv − qs², sv + qsc)
D = (0, cv + qs², sv − qsc)
```

Both are unit vectors. The drive tip bR + rD coincides with bF + rN at every opening. A panel at offset d and height h has section point dF + hN. A strip between two such points at equal height is exactly the foot gap times F. At closure, every panel point falls at d+h. Closure is a singular stacked configuration. The solver selects the raising branch. A paper hinge can need a fingertip to start.

For a symmetric V, take X along the requested spine direction, E = (0,c,s) along the book bisector and α, γ from the program. Solve for a ridge U with the same dot product cos γ against both unit hinge rays cos α X + sin α F and cos α X + sin α R.

```text
λ = atan2(sin α c, cos α) + acos(cos γ / hypot(cos α, sin α c))
U = cos λ X + sin λ E
```

The sign selects an inward fold at closure. The two flat triangles have their rays at ±γ from the ridge. Each rectangular tab begins 4 mm along a ray and stops 2 mm before its end. The pad positions come from mapping those same tab corners onto the two leaves at 180°. The model compares the complete transformed tabs to those pads through the sweep.

## Collision and connectivity limits

- Positive opening separates the parallel walls because their offsets differ and the z component of N is positive. Adjacent-only links stay between those two planes. Drives remain on the rear side. The solver checks those inequalities throughout the sweep and rejects overlapping strip intervals in a bay, ambiguous root drives, skipped walls and disconnected rows.
- Because each top outline is a piecewise linear function of x, checking the two ends of a tab and every intervening vertex tests the complete rectangle. The compiler reserves 0.5 mm above it and 1 mm at each lateral edge. Feet attach to unbroken baselines. The same tab side is checked against the printed or blank receiving face in the regression tests.
- V-folds occupy separate conservative x intervals. The largest inward ridge reach is ridge × cos γ / cos α. The other extremes are bounded by the base ray and tab corners. Neighboring zones require 1 mm. The two moving triangles occupy opposite half-spaces of the bisector at positive openings and meet on the ridge. Programs that might work with interleaving parts can be rejected by this conservative test.
- The checks include length and angle preservation, crease endpoint coincidence, pad corner coincidence, both leaf half-spaces and the closed outer edge. Intended folded overlaps and glued contacts are allowed. The collision argument relies on this restricted topology. It does not cover flexible sheets, arbitrary mesh intersections, material thickness, force or friction.

## Moonlit Harbor dimensions

The open book measures 248 × 178 mm. The front and rear leaves share one sheet. The three attached panel feet extend 6 mm toward the reader. Each wall spans x = 34–214 mm. Each crease and press position below is measured from the trimmed book, in mm.

| Part | Foot or anchor | Height or free span | x interval | Contact |
| --- | --- | --- | --- | --- |
| A | 9 | 74 | 34–214 | Sky |
| B | 29 | 55 | 34–214 | Coast |
| C | 48 | 34 | 34–214 | Sails |
| K, J | 9 rear | 32 | 78–94, 154–170 | A back, h = 32–38 |
| L, M | A → B | 20 | 54–68, 180–194 | h = 17–22 |
| N, P | B → C | 19 | 76–90, 158–172 | h = 11–15 |
| V, W | 4 and 244 on spine | 30 ray, 44 ridge | Separate side zones | α = 23°, γ = 62°, 5 mm tabs |

For link L, turn the a end up onto the striped middle, print touching print. Its blank face sticks to the front of A at heights 17–22. The long strip runs toward the picture top. With both panels face down this puts the other hinge at 9 + 17 + 20 = 46 mm, equal to 29 + 17 on B. Glue only the blank back of b to the blank back of B at 46–51 mm. The pressure center is 48.5 mm. This orientation differs from older workshop designs. Follow the current strip labels.

## Design assistant

[designer.js](src/designer.js) trains a small multinomial Naive Bayes classifier with Laplace smoothing on the included bilingual phrases. Tokens outside the vocabulary are ignored. If no words are recognized, the previous theme is retained. The remaining brief controls use explicit color, row, wing, height and depth rules. The solver ranks 27 wall heights × 5 gaps × 5 drive rises by open-height error, desired gap and drive preference. It tries candidates in order, rejects invalid contacts and runs the complete sweep on the selected design. It reports the actual height even if the requested target is outside the available envelope. This is a bounded design tool. It cannot invent an arbitrary mechanism from prose.

## Evidence and release procedure

The two older workshop references were rebuilt from branch revision 1affef5 before adding this folder. All 56 guide and pattern pages matched at 72 dpi. Both model files matched. The original kits were left intact.

- [Checks.json](Checks.json) contains a fresh quarter-degree sweep for each of the five programs. The interactive default uses one-degree increments. Closing traverses the same analytic solution in reverse.
- [Core tests](tests/fold.test.js) examine paths, mask bounds, edge lengths, printed gluing sides, page placements, new outlines, multilingual briefs and deliberately broken geometry. Fault injections include a displaced hinge and a moved pad corner.
- [Release checks](tests/check_release.py) read the finished vector PDFs through PyMuPDF, compare actual colored cut and crease endpoints to the compiled nets, verify dimensions and every calibration bar, then rasterize 116 pages across the original and Motion Lab releases. The two paper sizes together contain 2,746 cut edges and 390 score segments. Passing an output folder to the script saves those page images for visual review. The film check decodes all 384 Harbor frames and 1,344 Motion Lab frames at 1280 × 720.
- The film uses the live renderer, two-times supersampling and a zero-to-180-to-zero cycle. Its extra six seconds hold full opening for a camera orbit. A prebuilt movie shows just its own sample. Recompile a custom movie or record a new cycle when the design changes.

## Physical evidence still needed

Build the practice pattern first. Print its first page on inexpensive paper. Measure the test bar and photograph the dry fit. Inspect each rear drive and link from both sides, wait for the adhesive to set and cycle slowly three times. Pause at 15°, 45°, 90°, 135° and 180°. Record the stock, caliper, adhesive, actual bar length, first bind angle and affected joint. Check the closed edges and whether the book rests flat when open. Change one variable, retain the failed program and repeat. Record the full harbor separately.

| Design | Physical observation | Repair and repeat |
| --- | --- | --- |
| First light | Pending | Pending |
| Moonlit Harbor | Pending | Pending |
