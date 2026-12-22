# Pioneers of Pop-Up — mechanism study

A practical study of the mechanisms discussed in [Pop-Up Tutorial 40, Part One](https://www.youtube.com/watch?v=ygD5HWYFy44). It turns observations into original, dimensioned practice patterns and an interactive folding model.

## Start making

1. Open [Practice_Sheets.pdf](Practice_Sheets.pdf) and [Guide.md](Guide.md).
2. Print pages 2 and 5 for the right-angle V-fold, or pages 6 and 7 for the driven box. Use US Letter landscape at 100% and measure the 25.4 mm bar.
3. Download and open [Lab.html](Lab.html) in a browser. Drag to rotate and move the opening slider.
4. Read [Mechanisms.md](Mechanisms.md) for the video time map and [Extensions.md](Extensions.md) for further design exercises. See [Checks.md](Checks.md) for tests and limitations.

The workbook includes four V-fold variants, a driven box tunnel, an open-top alternative, two roof folds, and two hand-set additions. These are original practice constructions, not facsimiles of the historical books. The accordion and arch on sheet 10 are hand-set pieces.

## Rebuild

Python 3 and ReportLab are required for the PDF. Node.js is required only for the cross-language check.

```sh
python3 -m pip install -r requirements.txt
python3 workbook.py
python3 build_viewer.py
python3 check_pdf.py
python3 check.py
node --version
python3 check_viewer.py
node check_ui.cjs
```

[model.py](model.py) defines the ideal geometry. [workbook.py](workbook.py) draws the cutting sheets. [viewer.js](viewer.js) implements the same geometry for the browser. The tests compare 1,267 browser poses with Python and check the ideal hinge lengths. The PDF is a print-ready release. Physical assembly and closure have not been tested.

## Attribution

The study uses the public video as a teaching reference and independent geometric constructions for the patterns. The supplied video, subtitles and historical artwork are not redistributed here. See the source notes in [Mechanisms.md](Mechanisms.md).

