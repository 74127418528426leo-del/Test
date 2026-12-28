# FoldScript V5 · The Orchard of Light

[Open the interactive book](https://74127418528426leo-del.github.io/Test/popup-gallery/foldscript-v5/) · [Watch 25 seconds](https://74127418528426leo-del.github.io/Test/popup-gallery/foldscript-v5/Orchard.mp4) · [Guide](site/Orchard-Guide.pdf) · [Practice](site/Orchard-Practice.pdf) · [Full patterns](site/Orchard-Patterns.pdf)

![One tree and a city on two banks](site/orchard.jpg)

**Research assembly. Zero physical builds recorded.** The Orchard is a new composition of nested, paired paper folds. It has one input, 76 cut strips and 152 moving faces. Repetition, extra layers and printed detail earn no invention credit. Nothing has to be installed after opening in the model.

The two banks and the tree interpret Revelation 22:2. The ten gates split into twenty towers. The trunk drives a second crown, then three leaf sprays. The central spray lifts a fruit medallion. The stepped roofs and botanical silhouettes are cut. Windows, masonry, veins, stars, water and verse fragments are printed. The earlier [Crown of Life](../crown-of-life-driven-tree/) remains intact. Its wing swivels and driver gave us a useful ambition for complexity. V5 explores another way to create depth with fewer loose connections.

## What changed

The [V4 closure audit](results/legacy.csv) replays all eleven executable studies in the archive against an uninterrupted lid. The twelfth record was a hypothesis. In the Coupler Arc Rocker, the moving pin projects 14.864 mm above the outside face at zero. Filling the cutout gives five immediate contacts and 148 affected poses out of 757. Covering the mechanism with a drawing would leave that geometry unresolved. Every V4 model hits the intact cover somewhere in the sampled cycle. The archive is still available for research.

This design starts with two intact 480 × 166 mm leaves. A 4 mm space accommodates nested layers. Each exterior is 0.45 mm thick. Fixed opaque stops close the three free edges. The barrel is screened as a 4 mm diameter cylinder. The front and rear covers are parallel at true 0°. The internal strips retain small slopes, up to 2.17°. The closed book is 4.90 mm thick by design. It is not a zero-thickness sheet.

| Nominal model | Computed result |
| --- | ---: |
| Book input | 0° to 180° and back |
| Root pairs / maximum depth | 11 / 4 |
| Rigid plates including covers, stops and shims | 180 |
| Pairs with overlapping axial ranges per pose | 1,444 |
| Distinct forward samples / reverse reconstructions | 765 / 721 |
| Interpenetrations at sampled poses | 0 |
| Minimum closed inset from the leaf perimeter | 8.505 mm |
| Minimum barrel clearance | 0.500 mm |
| Peak ridge height above the base during opening | 139.231 mm |
| Gold fruit ridge height at 180° | 137.783 mm approximately |
| Minimum vertical range across all ridges | 39.450 mm |

[Full numerical results](results/replay.json) · [Cut sheet positions](results/layout.json) · [Bench plan](BENCH.md) · [Rules for Luna](LUNA.md)

## Geometry and limits

[orchard.json](orchard.json) is the issued design. All distances are mm. X runs along the spine. In a YZ section the hinge is at (0, gap / 2). The base inner plane is Z = 0. The first 2.5 mm from the axis are left clear. Each strip contains two legs of equal length L. The first and second feet sit at q on the two leaves or on the two outer surfaces of a named parent. The root shims and the thickness of each parent offset those axes. The parent order is explicit. Every strip has an exterior contour and solid attachment lands.

For feet A and B, the tip is their midpoint plus the outward perpendicular to B − A scaled to length √(L² − |B − A|² / 4). The [solver](src/model.js) disallows unreachable or coincident feet. The [screen](src/gate.js) checks a second construction using the book bisector, both leg lengths, branch separation, motion increments, closure and the spindle. It tests solid uncut rectangular envelopes containing every contour, with no exemptions for neighbors or attached plates. Touching faces are allowed. The positive overlap tolerance is 0.0000001 mm. The cylinder, shims and cover geometry cannot be hidden by a drawing instruction. The inverse calculation uses the same foot coordinates. It checks algebraic consistency and cannot establish passive reopening.

Samples include every quarter degree, 36 off-grid poses and eight extra near-endpoint poses. Eight more sweeps combine 0.18 or 0.22 mm moving thickness, 3.90 or 4.10 mm gap and 0.42 or 0.48 mm shims. In each run all parts of a type vary together. Independent placement errors, hinge wrap, tape overlap, bearing details, elastic bending, fatigue, gravity, friction, print drift and contact between samples remain unresolved. These screens provide no proof of continuous collision freedom or physical reliability. The practice kit tests only the first two stages of district A.

## Reproduce the checks

Use Node 20 or newer from this folder on the pop-up-cards branch. The sibling V4 engine and archive are required. The gate has no npm dependencies.

```sh
node --test tests/*.test.js
node lab.js audit
node lab.js check orchard.json
node src/legacy.cjs ../foldscript-v4 --csv
```

The last command returns 2 when old studies fail the intact-cover requirement. The routine audit compares the observed failures against the recorded baseline. A changed baseline fails the audit. A study review can use `node lab.js study /absolute/path/to/draft.json`. A numerical pass only admits further research.

## Rebuild a release in a scratch copy

Use Node 24 with sharp 0.35.6, Python 3 with ReportLab 4.4.10 and PyMuPDF 1.26.6, FFmpeg with libx264 and ffprobe. The existing sibling fonts directory supplies DM Sans. Use `bash tools/rebuild.sh` in an isolated copy. It regenerates the design from [the Orchard authoring recipe](tools/design.js), updates the receipts, and produces the entire site. Do not regenerate issued evidence as a way of resolving test failures. The authoring recipe, art and page layout are specific to this release. Experimental JSON does not automatically acquire the Orchard's kit or test status.

[Print generation](tools/print.py) and [artwork](tools/art.py) create the print sheets and two lossless texture atlases together. Each rear assignment uses the matching face orientation. [The guide](tools/guide.py) uses solver coordinates and the packing list. The browser and [film](tools/film.js) use [the same renderer](src/render.js). It draws both faces and edges in a depth buffer at every pose. The optional section diagram enlarges line widths. It is explicitly a sectional drawing. The film shows the closed book, opening, a full orbit and closing to zero. The checker rasterizes all 19 pages and decodes 600 video frames. Compression and font rendering can vary by host.

## Trust boundary

The V5 workflow reads the code and tests at a pinned release. A normal change is limited to one new canonical study JSON. The verifier never executes submitted code, accepts a certificate or changes the public site. A separate owner-reviewed maintenance release is needed for changes to the grammar, engine or archive. The V4 verifier remains intact. The workflow is a check, not a GitHub permission boundary. Repository rules and independent review are needed to prevent direct pushes or require passing checks.

The 100-invention campaign is paused. The current family covers equal-arm nested folds with parallel axes. It cannot represent a spatial swivel, cam or slider. Submit a kinematic hypothesis separately for review when a different joint is needed. No originality or physical certification is issued by this code.
