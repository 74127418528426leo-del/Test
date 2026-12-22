# Azure Meridian · Build and verification

## Environment

Python 3.12 or newer, the packages in requirements.txt and the GEOS C shared library are used for the print geometry. Blender 4.3.2 with Cycles renders the moving surfaces. FFmpeg with drawtext and libx264 encodes the film. The optional shader check needs EGL and GLES 3. The bundled font licenses are in fonts/.

## Regenerate

Run these commands from a scratch copy of this folder. The render stage creates many large PNGs under frames/. Keep the released files until the rebuild passes.

```sh
python -m pip install -r requirements.txt
python design.py
python scene_data.py
python artwork.py
python capart.py
python printkit.py
python pilot.py
python guide.py
python viewer_data.py
blender -b -t 8 --python-exit-code 1 -P render.py -- 36 1800 1125 hero bow stern top
blender -b -t 8 --python-exit-code 1 -P render.py -- 12 1200 750 movie
python movie.py
ffmpeg -y -hide_banner -loglevel error -i frames/hero.png -q:v 2 output/Preview.jpg
python bundle.py
python validate.py
python audit.py
python check_viewer.py --image
```

The optional last command compiles and links the viewer shaders on surfaceless EGL and renders the packed 3D buffers. Its image is written to /tmp/azure-viewer-check.png. Browser interaction still depends on WebGL 2 support. The generated HTML contains its textures and geometry and can run offline.

## Source and outputs

| Source | Role |
| --- | --- |
| design.py, caps.py | Millimetre geometry, folds, drives and developed end panels |
| scene_data.py | Shared wall faces and part data in scene.json |
| artwork.py, capart.py | Original printed textures |
| printkit.py, pilot.py, guide.py, bundle.py | Cutting sheets, trial, instructions, index and combined PDF |
| render.py, movie.py | Cycles simulation and video encoding |
| viewer_data.py, viewer_template.html | Offline 3D viewer |
| validate.py, audit.py, check_viewer.py | Geometry, page, video and shader checks |

## Coordinates

The x axis runs from bow to stern. The b axis runs away from the spine on each leaf. The h axis measures distance up a wall from its foot. The front leaf remains fixed. The rear leaf rotates through theta. Wall motion in the transverse section is

```text
s = sin(theta / 2)
c = cos(theta / 2)
ny = -(2 / 28) s
nz = sqrt(1 - ny^2)
k = s ny + c nz
m = s nz - c ny
y = b + h k
z = h m
```

A rear point at b moves to (b cos(theta), b sin(theta)). The drive at b = 2 joins that point to the root wall at h = 28. Its length stays 28 mm. Deck links and gallery spans connect points at equal h. The connection graph runs from the driven root wall through the adjacent wall lanes to each gallery rail. The end panels are outside this motion and are fitted at 180°.

## Verification

Checks.json records the page render digest, page counts, video metadata, angle count and deliberate faults. validate.py checks tab coverage, tile coverage, wall connectivity, part IDs, the 181-angle motion and cap lengths. audit.py rasterizes every separate PDF page at 36 dpi, checks text bounds and tests several damaged inputs. The video was also decoded with FFmpeg. The viewer shaders were compiled and linked on EGL and its packed buffers were rendered offscreen.

The earlier seven kits contain 36 upright panels, 55 moving strips and 12 rear supports in the first six kits, plus 1,133 parts in the Meridian kit. The baseline is revision e7dc92a21b2795c281a5338399fd7b9d0f177c92 of the pop-up-cards branch. The 12,480 gallery parts alone exceed ten times that total. Repetition and segmentation contribute to the new count. The assembly has one opening input.

The simulation does not measure glue strength, paper thickness, friction, or the behavior of stacked tabs. No physical prototype has been assembled or tested. Use Pilot.pdf first and stop if the paper binds.


