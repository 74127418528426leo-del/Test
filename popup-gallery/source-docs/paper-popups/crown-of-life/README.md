# Crown of Life

A dimensioned, two-leaf pop-up sculpture inspired by Revelation 22:2 (KJV). Six gate districts rise from each side of the river. The Tree of Life folds across the spine, with twelve printed fruits and pierced leaves. Each district has six walls, a pierced terrace, a driving link and a four-panel pleat. Twenty-four skywalks join neighboring terraces.

![Rendered paper sculpture](output/Crown_of_Life_Hero.jpg)

## See and make it

- [360° opening and orbit video](output/Crown_of_Life_360.mp4) shows the opening followed by a full camera revolution around the open card.
- [Assembly guide](output/Crown_of_Life_Assembly_Guide.pdf) has six illustrated pages.
- [Print patterns](output/Crown_of_Life_Print_Patterns.pdf) contains 18 landscape US Letter sheets at 1:1 scale.
- [Reverse print](output/Crown_of_Life_Reverse_Print.pdf) provides optional mirrored reverse ink for short-edge duplex printing. Pair pages with the same number and test registration first. The first four reverse pages are intentionally blank.
- [Cut paths](output/Crown_of_Life_Cut_Paths.zip) contains 135 dimensioned SVG nets with separate CUT and SCORE groups.
- [Reverse view](output/Crown_of_Life_Reverse.jpg) shows the other side of the modeled sculpture.
- [Digital checks](output/Checks.json) records the tested constraints and their limits.

The finished base is 480 × 360 mm open and 480 × 180 mm closed. The print pattern uses four tiled base sheets. Print at 100%, check the 20 mm ruler and join the tiles with flexible tape. Red lines are cuts, blue dashed lines are scores and gold tabs take glue. The cut paths are sized in millimetres. The artwork is printed ink. The walls, openings, decks, skywalks, links, pleats and tree are physical pieces.

## Verse

> In the midst of the street of it, and on either side of the river, was there the tree of life, which bare twelve manner of fruits, and yielded her fruit every month: and the leaves of the tree were for the healing of the nations.

Revelation 22:2, King James Version. [Text reference](https://www.biblegateway.com/passage/?search=Revelation%2022%3A2&version=KJV)

## Build and verification

Read [BUILD.md](BUILD.md) before cutting. This is an ambitious cutting-machine or precision-knife project. The 2,868 internal openings are real cut paths. There are 133 structural pieces plus two base leaves. The mechanism has one opening input and many coupled folds. The video is a digital thin-paper model, not footage of a manufactured card.

Digital checks cover net bounds, hole containment and overlap, and hinge/link lengths over 361 angles. Full physical closure, paper strength, glue performance and manufacturing tolerances remain untested. Build one district first. No numerical claim of a 100-fold improvement over previous designs is made.

## Rebuild

Install Python 3, the packages in [requirements.txt](requirements.txt), a C++17 compiler named `g++`, and FFmpeg with libx264. Run `bash rebuild.sh` from this directory. The renderer and the print generator use the same net definitions in `parts.py`. The folding geometry is in `model.py`, and the rasterizer is in `raster.cpp`. `printkit.py` generates the print PDFs and SVGs, `guide.py` creates the maker’s guide, and `validate.py` checks the nets and hinge equations.

The original generated illumination is used as printed decoration. Playfair Display font files are included under the SIL Open Font License in `assets/OFL.txt`.

