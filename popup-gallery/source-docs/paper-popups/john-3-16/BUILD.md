# Build notes

## Dimensions and mechanism

The joined base measures 254 × 368 mm when flat. Each leaf is 254 × 184 mm. Coordinates in `model.json` are millimetres. The x axis follows the spine from left to right. The b axis measures distance from the spine on a leaf. Panel height h starts at its foot line.

The front leaf carries A at b=8, B at b=24, C at b=40, D at b=56 and E/F at b=72. Each panel has two 8 mm feet. Links 1–6 connect adjacent layers at the heights listed in the guide. Each link has a 5 mm tab at each end. Two 60 mm K arms connect the rear leaf to A. The geometry is an ideal, zero-thickness linkage. The rendered paper has thickness for illustration and does not solve contact or collisions.

## Requirements

Python 3, Pillow, NumPy, fontTools, ReportLab, PyMuPDF, and the GEOS C library are used for generation. Blender 4.3 with Cycles renders the model. FFmpeg encodes the simulation. The included fonts carry their own OFL licenses.

## Rebuild from this directory

```sh
python3 design.py
python3 lettering.py
python3 artwork.py
python3 printkit.py
python3 verify.py
blender -b -t 12 --python-exit-code 1 -P render.py -- 64 1600 1120 hero
cp renders/hero.png output/Preview.png
python3 guide.py
blender -b -t 12 --python-exit-code 1 -P render.py -- 12 960 672 movie
sh film.sh
```

`guide.py` splits the combined local `output/Cut.pdf` into the four distributed print files. The four PDFs preserve the original 11 sheet numbers. `film.sh` encodes 37 rendered positions from 15° to 150° and their reverse. The video uses light noise reduction. The zero-angle position is omitted because the ideal surfaces overlap there. Rendering is CPU intensive. Rebuild the artwork before rendering and avoid running the renderer while the PNG files are being written.

## Review

The design was revised after the first render showed a solid heart and an overly flat view of the rear leaf. The open wreath and a 150° view make the individual layers easier to see. A digital render can still conceal binding or visible glue. Verify the scale bar, dry-fit the paper and test the fold slowly. Reduce the lift of the petals if they catch. No physical assembly has been tested.

The map source is included as `natural-earth-land.geojson`. The globe artwork projects the visible hemisphere and clips it to the horizon. `qa_pdf.py` checks the 11 print sheets and creates a contact sheet for visual review.

