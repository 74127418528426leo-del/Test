# Verification record

## Digital checks

Run `python3 check.py` to regenerate Checks.json. The script evaluates four symmetric V-fold variants, two roofs and a driven box at 181 opening angles from 0 to 180 degrees. It checks the V face lengths and angles, roof slope lengths, box wall/deck/driver lengths, and a few base bounds. A deliberately displaced 3 mm driver must fail the length constraint. The numerical tolerance is 0.0000001 for the ideal equations.

Run `python3 check_viewer.py` with Node.js installed. It compares the browser coordinates with the Python model at all 1,267 poses. The largest observed coordinate difference was approximately 1.5 × 10⁻¹⁴ mm. This checks agreement of two implementations and does not establish real-world accuracy.

The 11-page PDF is US Letter landscape. The pages were rasterized and visually inspected for layout. Each has a 25.4 mm scale bar. Sheet 11 adds an open deck window to the box strip. Its rail strength is untested. The patterns use cut outlines, fold lines and glue pads at actual size.

## Limits

No physical card was assembled. The model assumes zero-thickness, frictionless hinges and does not certify collision-free closure. At the closed limit several faces occupy the same plane. Paper thickness, adhesive, grain direction and imperfect scores change the stack. The drawing viewer depth-sorts faces approximately.

The hand-set arch and accordion are not driven mechanisms. The video’s moving saw, nested boxes, pyramid and small 3D embellishments have study notes here, but no validated cut templates in this release.

## Physical trial record

Record the date, paper weight, measured scale bar, glue, opening angle, fault and repair. Photograph both sides before and after a slow opening. Note whether the base lies flat and whether the card closes without pressure. Repeat after the glue has dried fully. Keep the original digital checks separate from physical observations.

## Interface smoke test

Run `node check_ui.cjs` to exercise 35 mode and angle combinations, label toggling and the drag handlers with a mock canvas. This checks JavaScript event execution. A real browser rendering session was not verified.

