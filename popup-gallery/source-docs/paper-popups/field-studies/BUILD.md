# Build and verification record

Work on the pop-up-cards branch in a fresh checkout. Run the original rehearsals described in [the workshop rebuild guide](../docs/REBUILD.md) and [Aurora](../alpenglow/DESIGN.md) before modifying the workshop. On the original revision b11134c, the Rosewater and Moonrise rehearsal matched 56 pages and the Aurora rehearsal matched 27.

## Requirements

Use Python 3.12, the versions in [requirements.txt](../requirements.txt) and the GEOS C shared library. This build used GEOS 3.13.1 on Linux. The generators read the existing font files under [fonts](../fonts), drawing helpers from [garden.py](../rosewater/garden.py), and mask checks from [check_cards.py](../tools/check_cards.py). Keep the packaged fonts and their OFL license texts together. The four JPEG art plates and the saved model views are sufficient for a clean PDF rehearsal. No network service or credentials are needed.

From this directory, run the following to compare every issued page against a fresh temporary rebuild.

```sh
python rehearse.py
```

This reconstructs the paper geometry, renders the artwork on transparency, compares all three model files and all 61 pages decoded at 72 dpi, checks scale and load paths, and deliberately breaks five inputs per design. The archived stills are inputs to this comparison. A geometric check alone cannot establish that the archived photograph of a model is current.

## Regenerate after an edit

Run in a fresh working copy. Install Blender 4.3.2 with Cycles, ImageMagick, FFmpeg and FFprobe for the views and video stage. The script writes all saved views and the H.264 movies. Run the stages in order after an artwork or geometry change.

```sh
python heart.py
python clipper.py
python summit.py
python verify.py --patterns
for name in heart clipper summit
do
  bash film.sh "$name"
done
python guide.py
python verify.py
python rehearse.py
```

The drawings share [workshop.py](workshop.py) and [contour.py](contour.py). [render.py](render.py) applies the generated plate textures to hinged geometry. The open view, detail, overview, K supports and partial opening are archived as JPEGs. Each simulated film opens from 2.4° to 180° over 81 frames, holds the open and detail views for two seconds each and returns over 81 frames. The small initial angle avoids coincident surfaces. The numerical sweep includes exactly 0°. Different render builds may change noise or encoded bytes.

Inspect every page at print size. Check the free space under the small heart, air around the rigging, continuity of the bow spar and the right-hand bridge landing. Compare the layer diagrams with the actual numbered pads. For print checks, use a ruler on the original full-size sheets, never the scaled inventory images.

## Recorded checks

| Kit | Uprights | Moving strips | Rear supports | Patterns + guide | Closed margin | Measured maximum numerical residual |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| First Waltz | 5 | 9 | 2 | 7 + 13 | 5 mm | 5.68 × 10⁻¹⁴ mm |
| Fair Wind | 4 | 9 | 2 | 8 + 12 | 8 mm | 2.84 × 10⁻¹⁴ mm |
| Switchback | 7 | 8 | 2 | 6 + 15 | 25 mm | 2.84 × 10⁻¹⁴ mm |

- All three model files and 61 decoded pages matched. Every 25.4 mm bar measured 72 PDF points. Front and rear pad rectangles occur at the model coordinates. The packing check allows at least 1.5 mm between component boxes.
- Both ends of each link, K contacts, foot attachment edges and thread anchors are sampled on the rendered alpha masks. The contact check allows 0.2 mm for raster rounding. A separate check looks at the small glue region on each optional leaf. The pendant test checks the stem and air beneath and beside it.
- Each panel remains connected after a 0.5 mm inward offset. This is a narrow-feature screen. It cannot measure grain strength or a maker's cutting precision.
- The solver checks reach, support lengths and link vectors at 181 angles per design. It also checks same-plane panel clearance, equal-height strips, intermediate rows and mounting order. It does not simulate every possible 3D collision, friction, thickness, loose leaves or glue squeeze-out.
- Each design rejected a short link, missing driving supports, a panel taller than the closed page, a tab over a void, and a duplicated part occupying the same sheet area.
- Each film has 242 decoded frames at 1080 × 720, 20 fps, 12.1 seconds. The source motion has no soundtrack.

## Physical trial still needed

Use an inexpensive rehearsal first. Record the measured scale bar, grain direction if known, stock weights, adhesive and drying interval. Photograph the flat layouts and both faces of a finished hinge. Pause on the first opening at 15°, 45°, 90°, 135° and 180°. Stop at the first catch. Inspect the paper under the feet, both ends of the sticking strip and the rear TOP join. Make one correction at a time. Test three slow cycles, first without optional decorations and again after adding them.

| Kit | Stock and measured scale | First catch, joint and angle | Change and retest | Front, side and rear evidence |
| --- | --- | --- | --- | --- |
| First Waltz | Pending | | | |
| Fair Wind | Pending | | | |
| Switchback | Pending | | | |

