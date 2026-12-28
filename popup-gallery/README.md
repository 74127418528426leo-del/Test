# Fold & Story

A responsive, static GitHub Pages gallery for the paper pop-up collection. Each edition has its own page with a preview, video, printable files and original making notes. Earlier editions remain available and are labeled in the collection.

## Rebuild the pages

Python 3 and Pandoc are required for the HTML build.

```bash
python3 build.py
python3 check.py
```

`catalog.json` records the source paths, Git blob SHAs and sizes of the media. The published `media/` files reuse those blobs from the pinned `pop-up-cards` commit. The source Markdown is kept under `source-docs/`. Update the catalog, source notes and media tree entries together when adding a kit.

The gallery lives in `popup-gallery/` on `main` so it can coexist with the existing Scripture City homepage. GitHub Pages serves the directory from the repository's published site. Videos use native playback controls and load on demand. The site has no external JavaScript dependencies.

## FoldScript Studio

The hero links to [FoldScript Studio](foldscript/index.html). It is an interactive design tool with its own source and verification on the [pop-up-cards branch](https://github.com/74127418528426leo-del/Test/tree/pop-up-cards/paper-popups/foldscript). Copy the entire generated `site/` directory there to `popup-gallery/foldscript/` here when releasing a new edition. The gallery build leaves it intact. The original featured Nativity kit remains linked from its preview.

[Motion Lab](foldscript/index.html#lab) opens the collection and [Create motion](foldscript/index.html#create) opens the generator. Keep unreviewed proposals separate from the issued collection.

## FoldScript V4 · Mechanical Research Laboratory

[Open the lab](foldscript-v4/index.html) to explore unverified mechanical studies independently of the V3 gallery. The single offline HTML file is built from the [V4 source and evidence](https://github.com/74127418528426leo-del/Test/tree/pop-up-cards/paper-popups/foldscript-v4). Copy the generated site/index.html to popup-gallery/foldscript-v4/index.html for a reviewed snapshot. New submissions stay in the research ledger until the next release.

## FoldScript V5 · The Orchard of Light

[Open the 3D book](foldscript-v5/index.html). The model, film, textures, practice sheet, guide and full pattern set share [one engineering release](https://github.com/74127418528426leo-del/Test/tree/pop-up-cards/paper-popups/foldscript-v5). Copy the checked site directory as a unit. Only release files belong in this gallery. The physical prototype remains unverified.
