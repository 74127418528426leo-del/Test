# Meridian · Engineering and verification

This release adds a separate kit to the paper-popups workshop. The prior six models come from revision `68e0beeb1290f6471c28942abb2b6f522fdbc52c` on `pop-up-cards`. Baseline rehearsals matched 56 pages for the first pair, 27 for Aurora and 61 for the three studies.

## What to preserve

- [city.py](city.py) defines the 22 staggered rows, aperture polygons, integral feet and the directed graph. All units are millimeters. A positive x runs from the left end of the spine to the right. Positive b runs from the spine toward the viewer on the water leaf. Height h starts at an upright’s foot crease.
- [model.json](model.json) records 430 uprights, 685 links and 18 rear legs. Each outer contour is followed by its interior cuts. Foot intervals use local x. Link and support intervals use global x. The 96 internal holes and the open-bottom bridge cutouts are real gaps in the face artwork.
- [art.py](art.py) draws procedural vector faces. Both [printkit.py](printkit.py) and the render atlas use those paths. The print edition adds fold lines, feet, glue labels and waste crosses. The renders simplify the construction marks and use solid colors for small tabs. The paper backs are plain.
- [layout.json](layout.json) stores the printable boxes as page, left, bottom, width, height and rotation flag. A rotated piece turns counterclockwise by 90 degrees. The box includes the full cut part. Read [Parts.csv](Parts.csv) as text to preserve leading zeros. In the guide’s row maps X is the strip center. In the CSV the left-edge and center columns are separate.
- [guide.py](guide.py) draws the joint diagrams and placement maps and builds the indexed 107-page edition in `out/Meridian.pdf`. The guide and individually printable files in this folder contain the same pages.

## Why it folds in the ideal model

The two leaves are 1,008 × 364. The front and rear drive feet are both 6 from the spine, with a 28 mm free arm and a 5 mm top tab. Uprights begin at b = 6 + 14i for row indices i = 0 to 21. The model uses a single included angle θ. Set s = sin(θ/2), c = cos(θ/2), e = (s,c), n = (−6s/28, √(1 − (6s/28)²)). In section a front point is b e + h n. A rear drive foot is (−6s, 6c). The upper hinge on row A is 6 e + 28 n, giving a constant 28 mm leg length. Rotate the section as a whole to hold the front leaf still.

A link at height h connects equal elevations. Its free length equals the difference between its two b values. One 4 mm tab glues below h on the donor face. The second glues above h on the recipient back. With the assembly flat the B press center is at b of the receiving panel plus h plus 2. For link 591 this is 258 + 12 + 2 = 272. The strip runs from x = 424 to 438. Its mate on the other side of the ship is 592 at x = 570 to 584. Both skip rows N through R. There are 671 spans of 14, 12 spans of 28 and 2 spans of 84.

There is one drive input. Multiple bearers constrain and support broad faces. The count compares separately cut structural paper pieces. Removing duplicate panel pairs from the count yields 430 + 654 + 18 = 1,102, still above ten times 103. Repeated window motifs, clock hands, rigging, paper tabs, pilot sheets, decorations and base tiles are excluded.

## Make a clean copy

Use the entire workshop tree and its existing licensed fonts. Requirements are in [requirements.txt](../requirements.txt). The PDF build also uses the GEOS C shared library, the [drawing helpers](../rosewater/garden.py) and the [polygon helpers](../field-studies/contour.py). Use Python 3.12, Node.js for the optional inspector checks, Blender 4.3 with Cycles CPU, ImageMagick and FFmpeg. Run commands here from the meridian directory.

To check an issued copy without overwriting any files, run the following in the checkout.

```sh
python rehearse.py
node check-viewer.cjs
```

The rehearsal creates a temporary directory, regenerates from the vector sources and supplied render stills and compares rasterized pages at 90 dpi. It checks the separate sheets, combined edition, model, layout, CSV and HTML. For a full rebuild, run this sequence in a scratch copy. The two rendering commands are only needed to replace the supplied stills and film.

```sh
python art.py
python printkit.py
python verify.py
bash views.sh
bash film.sh
python guide.py
python viewer.py
python verify.py
node check-viewer.cjs
python rehearse.py
```

The first verification supplies the guide with the geometry record. The second includes the finished guide. The full-resolution H.264 master is `out/Meridian.mp4` at 1,200 × 720. [Fold.mp4](Fold.mp4) is the 960 × 576 copy for GitHub. The video begins 2° open to separate coincident surfaces. It uses 101 generated poses, seven two-second still views and the reverse poses. Both encodes decoded through the final frame, 482 frames at 20 frames per second, 24.1 seconds.

## Results and limits

[Checks.json](Checks.json) contains the measurements. All 430 uprights form a single component even before counting the base. Every upright has a directed path from a driven row A panel. The 575 feet fit on their leaf. The closed reach bound is 348, leaving 16 mm. The span and upright length checks sampled 181 angles from 0° to 180°. The worst floating-point residual was below 0.00000001 mm. This number measures mathematical consistency only.

All 1,388 tab rectangles passed polygon coverage checks, including a 0.3 mm surrounding margin. A second check sampled 1,502,304 pixel centers in these rectangles in the 4 px/mm atlas. No link crosses an intervening panel envelope. The cut layout has a minimum 2.6 mm gutter between independent parts. The check rejects nine broken inputs covering bad lengths, holes, lost supports, incorrect offsets, overhang, duplicate numbering, overlapping bearers, a foot in a bridge arch and an unconnected flagship.

A fresh rehearsal matched all 107 pages. The standalone viewer uses a smaller 2 px/mm copy of the same art. The Node test exercises all 1,133 assembly selections and 22 row totals and checks the fold framing at 390 × 455, 844 × 300 and 1,340 × 620. These are computational checks. Browser touch and graphics-driver behavior have not been verified on a device.

The closed stack reached 13 moving layers on a 1 mm sample grid at x = 329.5, b = 132.5. This sampling result excludes base thickness and glue and can miss narrow peaks. There is no physical test record. Weight, humidity, hinge friction, long-strip buckling and the accumulated error of many glued joints may limit the build. Verify the two-sheet pilot and then test a stack of the intended stock before attempting the full city. Do not force a tight closure.

## Corrections for future builds

1. Reserve Z for drives and keep a dash in sheet identifiers. Naming rear legs K01 through K18 conflicted with row K. Test global uniqueness across all families.
2. Place text on one side of a tile joint. On a narrow middle bridge pier use the two labeled outer feet for alignment.
3. Check all four leaf corners during motion. An early camera cut off a corner near the start. The released movie uses wider framing during the lift.
4. Verify the underlying endpoints, independently of the artwork. A thin link can land in a window even when a graph is fully connected.
5. Keep the physical trial separate from the mathematical report. Record any first build with stock thickness, adhesive, closed thickness, first snag and a picture of the underside.

