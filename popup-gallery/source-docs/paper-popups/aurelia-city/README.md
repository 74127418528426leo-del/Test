# Aurelia · City of Two Shores

A large, two-leaf paper city designed to rise as its base opens. The open footprint is 1,680 × 1,420 mm. Both leaves carry 135 plots. The city includes stepped towers, twin towers, spires, museums, stations, markets, planted parks, sports grounds, elevated rail and a harbor.

[Watch the opening simulation](output/Aurelia_Opening.mp4) · [View the city](output/Aurelia_City.png) · [Inspect the detail](output/Aurelia_Detail.png) · [Download the interactive viewer](output/Aurelia_Viewer.html) · [Read the illustrated guide](output/Aurelia_Guide.pdf)

![Aurelia city, fully open](output/Aurelia_City.png)

## Start with the trial

Print [10_Pilot.pdf](output/10_Pilot.pdf) on US Letter at 100% actual size. Measure the 25.4 mm bar. Use [guide pages 2–4](output/Aurelia_Guide.pdf#page=2) to build the small two-leaf mechanism before committing to the city. The full set has 886 cut pages, plus three pilot pages and the ten-page guide. All cutting pages are single-sided. Walls are portrait and the other sets are landscape. Use a cutting mat and a sharp craft knife for tiny parts and the wheel openings.

## Cut sets

| File | Contents |
| --- | --- |
| [01_Base](output/01_Base.pdf) | 70 tiles for the two backed leaves |
| [02_Walls](output/02_Walls.pdf) | 720 wall faces, including roots and rail sections |
| [03_Roofs](output/03_Roofs.pdf) | 4,214 roofs and decks |
| [04_Links](output/04_Links.pdf) | 330 strips linking adjacent structures |
| [05_End_panels](output/05_End_panels.pdf) | 4,942 removable panels fitted at 180° |
| [06_Drives](output/06_Drives.pdf) | 30 drive arms |
| [07_Bridges](output/07_Bridges.pdf) | Five hand-fitted bridges |
| [08_Bays_1_1](output/08_Bays_1_1.pdf), [1_2](output/08_Bays_1_2.pdf), [1_3](output/08_Bays_1_3.pdf) | Leaf 1 balconies |
| [08_Bays_2_1](output/08_Bays_2_1.pdf), [2_2](output/08_Bays_2_2.pdf), [2_3](output/08_Bays_2_3.pdf) | Leaf 2 balconies |
| [09_Fairgrounds](output/09_Fairgrounds.pdf) | Four hand-fitted fixed wheels |
| [Assembly_index.csv](output/Assembly_index.csv) and [Bay_index.csv](output/Bay_index.csv) | Exact placement and IDs |

Download the HTML file and open it in a modern browser with WebGL 2 and gzip decompression support.

The linked walls, roofs, strips and balconies move with the ideal hinge mechanism. Fit the end panels, bridges and wheels by hand after opening to 180°. Remove them before closing. Wheels are fixed. The guide explains the tabs and the location coordinates.

## Count and limits

The count is 163,189 separate structural paper pieces. It includes 50,974 balcony groups of three pieces each, 720 walls, 4,214 roofs, 330 links, 4,942 end panels, 30 drives, 15 bridge pieces and 16 wheel pieces. Printed windows, roads, glue, tape and backing are excluded. The previous [Azure Meridian](../azure-liner/README.md) counted 13,915 structural pieces. The ratio of these counts is about 11.7. The repeated balcony pieces account for most of the difference. This ratio measures cut pieces, not independent motions or visual complexity.

[Checks.json](Checks.json) records digital tests for contact rectangles, drive lengths, bounds, unique bay IDs and page rasterization. The viewer shaders and JavaScript syntax were checked locally. A full physical build has not been performed. Real thickness, glue, friction, strength and reliable closure remain unverified. The video and images are digital simulations.

## Rebuild

Install Python 3 with Pillow, ReportLab, PyMuPDF and NumPy, plus Blender 4.3 and FFmpeg. Node is used for the viewer syntax check. On Linux the optional shader test needs EGL and GLES 3. Run from this directory.

```sh
python -m pip install -r requirements.txt
python design.py
python art.py
python bayart.py
python printkit.py
python pilot.py
python index.py
blender -b -t 10 --python-exit-code 1 -P render.py -- 24 1800 1350 hero north top detail half uncapped
blender -b -t 10 --python-exit-code 1 -P render.py -- 6 1050 788 movie
python guide.py
python viewer_data.py
python check_viewer.py
python movie.py
python bundle.py
cp frames/hero.png output/Aurelia_City.png
cp frames/detail.png output/Aurelia_Detail.png
python validate.py
```

The model, artwork, print generator and renderer share coordinates in `design.py`, `fair.py` and `surfaces.py`. Generated art and the scene data are included. The bundled fonts have their SIL Open Font License files in `fonts/`. Large intermediate render frames are excluded from the repository and can be regenerated.

