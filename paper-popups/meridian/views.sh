#!/bin/bash
set -euo pipefail
function render_paper_views {
    blender -b -t 8 --python-exit-code 1 -P render.py -- "$@" >"tmp/$4.log" 2>&1
}
render_paper_views 32 2400 1440 hero
convert out/hero.png -quality 94 Preview.jpg
render_paper_views 19 1600 960 all clock port rear first near sky side canal
for shot in all clock port rear first near sky side canal; do
  convert "out/$shot.png" -quality 91 "proofs/$shot.jpg"
done
render_paper_views 5 1200 720 movie
