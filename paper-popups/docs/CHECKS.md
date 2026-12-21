# Checks, mistakes and repairs

## Release record

These are results for the two supplied digital designs. No person has yet built and cycled a physical paper sample as part of this record.

| Check | Rosewater Lane | Moonrise Motor Club |
| --- | --- | --- |
| Cut sheets and guide pages | 8 and 21 | 6 and 21 |
| Standing pictures and rows | 8 in 3 rows | 6 in 5 rows |
| Numbered links in full model | 11 including 4 optional | 9 |
| Picture foot intervals | 10 | 10 |
| Rear legs | 2 | 2 |
| Evaluated opening angles | 0–180 degrees in 1-degree steps | 0–180 degrees in 1-degree steps |
| Largest numerical residual in this run | 2.84 × 10⁻¹⁴ mm | 2.84 × 10⁻¹⁴ mm |
| Maximum radial bound of standing panels | 161 mm | 163 mm |
| Remaining space to outer edge, ideal model | 23 mm | 21 mm |
| Decoded video | 1080 × 720, 293 frames, 14.65 s | 1080 × 720, 373 frames, 18.65 s |
| Paper thickness, friction, drying, durability | Untested | Untested |

The residual is a numerical consistency check, far smaller than any printer or scissor error. It cannot predict the precision of a paper build. The reach bound excludes freely positioned decorative leaf tips. The masks check solid areas inside the folds. They cannot promise that a user will cut or crease in exactly the right place.

## Evidence and limits of the tests

Run `python tools/rehearse.py` from the project directory. The command checks both published engineering tables against the model data. It then builds both kits in temporary storage. The released references matched the regenerated model arrays and all 56 pages at 72 dpi with the bundled fonts and pinned versions.

- **Linkage.** Each standing piece must have a path from a K-driven piece. Every free span must equal the difference between its two foot offsets. The section solver samples 181 angles and checks K symmetry, arm lengths, link vectors and folded reach. It assumes zero thickness and selects the opening branch of the linkage. A physical assembly may need help starting from flat.
- **Tab placement.** Rasterize the vector silhouettes with alpha. Test each A rectangle below the hinge and each B rectangle above the corresponding hinge. Use a 0.2 mm edge inset for raster rounding and check all remaining pixels. Sample each foot from the baseline to 1 mm up. Check the K zones at heights 45–52 and the pendant stem on L at heights 99–104. A passing contact test does not measure adhesive strength.
- **Neighbors.** Check the standing masks in each row for common opaque points on a 0.1 mm grid. This check is for coplanar panels. It does not simulate every dynamic contact, the stack of hidden tabs, extra leaves or squeezed-out glue.
- **Paper file.** Check dimensions, text blocks inside the page, expected page count and endpoints of the printed scale bars. Inspect the rendered pages for readability, part boundaries and intrusions into margins. A text-bound check alone cannot detect every overlap.
- **Practice.** Inspect printed A, B and K contact regions on the actual eighth sheet with a 0.25 mm inset. Allow for small white flower details. A mixture of actual white paper and white ink is ambiguous, so this complements the main alpha-based checks and visual inspection.
- **Reference images.** The guide JPEGs are the stored render inputs for the PDF comparison. The replay does not independently rerender the movies or prove that another Blender build is bit-identical. Use the extra rendering instructions after changing any part.

## Regression case. Why the first practice flower needed replacing

The original full-garden check passed. The small practice design was drawn directly in the sheet function, outside the main model. Its flower silhouette ended below part of the free tab. This was a separate failure which the full-garden check could not detect.

1. Link 1 has its first crease at h = 24 mm. With 26 mm between rows and a 26 mm span, the second crease is also at 24 mm on B. The tab extends to 31 mm.
2. The previous flower outline reached only about 27 mm at its highest point, less near the shoulders. A portion of the glue tab would have faced air or exposed base paper.
3. The correction raises the upper curve by 12 mm and extends the printed garden. The foot, K support, link, book and centerline stay unchanged. The guide's three practice diagrams now show the taller receiver.
4. The direct printed-area check rejected the previous sheet with a gap at B. It accepted the replacement. A comparison of the old and new PDFs found changes only on cut sheet 8 and guide pages 3–5. If a practice flower was cut from the earlier sheet, replace that one piece. The full garden does not need reprinting.

The original release remains available through the history at `8fe8d32`. Use the current pattern to build the practice card. To reproduce the failure without modifying current files, export just the old PDF to a temporary folder. Run from the `paper-popups` directory of the repository.

```sh
old=$(mktemp -d)
git show 8fe8d32:paper-popups/rosewater/Rosewater_Cut_Sheets.pdf > "$old/Rosewater_Cut_Sheets.pdf"
PYTHONPATH=tools python - "$old" <<'PY'
from pathlib import Path
import sys
from check_cards import practice
try:
    practice(Path(sys.argv[1]))
except ValueError as error:
    if str(error) != 'practice B tab has a gap':
        raise
    print('Confirmed the former gap.')
else:
    raise SystemExit('Expected the previous panel to fail.')
practice(Path('rosewater'))
PY
```

## Deliberate bad inputs

The shared test mutates a deep copy of the data. It checks for the intended failure message so an unrelated exception cannot count as a successful rejection. None of these mutations is saved.

| Deliberate error | Expected signal | Correct response |
| --- | --- | --- |
| Shorten link 1 by 1 mm | Span mismatch | Restore the fold distance. Keep tab allowances separate. |
| Increase the first panel height bound to 190 mm | Closed edge | Shorten the silhouette or replan the base. Do not reduce just the stated bound. |
| Remove the incoming connection to W or R | Orphan | Reconnect the dancers or right wheel. Check the driving path. |
| Put a tab in the pierced tree or over empty sky above the central roofs | Void or cutout | Relocate both ends to solid areas at the same height and rerender. |

## Common design mistakes

- A 90-degree staircase supports a drawing with a vertical back page. These cards require both pages on a table. Check the 180-degree end state before polishing a new scene.
- A raw rectangle can overlap a hole even if the hinge center looks valid. In the garden, the short end tabs near the deck and the four optional crown links require checking the complete two-ended footprints.
- A PDF assembled in points with measurements already converted to points can produce oversized labels. Set the scale once. Inspect all artwork outside its clipping paths. The text on a mirrored base needs a compensating transform.
- A foot may obscure a low A patch while face up. Open the foot briefly, attach A first, then refold when dry. Keep the paper between the two hinges free.
- A 32 mm span with two 6 mm ends needs a 44 mm cut rectangle. Cutting the total piece at 32 mm shortens the moving span by 12 mm.
- A model made from full rectangular images fills the pier openings and loses the outlines. Turn the backgrounds transparent during the texture pass. Keep the colored template pads only in the printing pass.
- A clean checkout has no generated texture directory. Both generators now create it. Check that both kits build from just source, fonts and guide stills. Avoid relying on a previous run's intermediate files.
- Design labels identify a piece within one kit. R is a rail in one design and a wheel in the other. Link 7 is a bridge deck in one and a hood in the other. Always name the design first.

## Physical trial to record when available

Build the inexpensive practice card first. Then run this protocol independently for the main garden and the car. Expand the flower crown only after the undecorated build works.

1. Note stock weight for each sheet, printer and actual length of the scale bar, adhesive type and drying time. Save an overhead picture of the trimmed parts.
2. Before glue, place the pieces flat. Confirm all feet match the printed widths. Check that each folded picture's top points toward the writing area. Keep both pages joined without overlap.
3. Record a close view of A and B on one link and of a K leg. Inspect the creases against a ruler. Look for a twisted span, accidental glue or a tab beyond the edge.
4. Let adhesive set. Make three slow opening and closing cycles. Pause near 15, 45, 90, 135 and 180 degrees. Stop at resistance. Record the first angle and the first moving part that sticks.
5. At full opening, photograph front, side and rear. The two leaves should rest flat. Both rails and both wheel faces should be separated. Check the pendant, deck, center cushion, two rear supports and corners of the outside base.
6. Close again. Check for exposed edges, a folded tip, a visible white stress line, a loose tab or a cover springing open. Correct only one variable at a time and repeat. Add the optional leaves in small groups and test each group.
7. Record the result for each design separately. If it catches, identify the part and the joint before applying more glue. Do not describe a simulated trial as a physical pass.

| Design and revision | Paper and measured bar | Joint and angle | Observation | Change | Repeat result | Evidence |
| --- | --- | --- | --- | --- | --- | --- |
| Rosewater practice | Pending | | | | | |
| Rosewater full garden | Pending | | | | | |
| Moonrise Motor Club | Pending | | | | | |

## Symptom to first repair

| Symptom | Inspect first | Repair while flat |
| --- | --- | --- |
| Nothing lifts | Both K legs, especially TOP | Align feet on the near edge of K pads, reopen the crease, reset the top by closing the book |
| Tree lifts but crown stays | Link 1 and optional 8–11 | Reattach a loose B behind the corresponding lobe or trunk |
| One rail bows | Both foot pairs and deck 7 | Align the creases across both piers, release and reset only the skewed end |
| Dancers stay flat | Link 6 behind the flower base | Check for a missed white B or glue across the hinge |
| The hood twists | Car strips 5, 6 and 7 | Confirm all three spans are 32 mm, keep the cushion lower |
| One extra wheel lies flat | Left 8 or right 9 | Align the matching 15 mm span and reconnect B on the white back |
| The covers cannot settle | Stray tape, heavy glue, leaves or folded tips | Release a catch gently, replace a torn strip, allow full drying before retesting |
