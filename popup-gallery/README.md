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
