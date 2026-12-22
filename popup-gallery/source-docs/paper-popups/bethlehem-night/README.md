# The Birth in Bethlehem

A folded-paper Nativity inspired by Luke 2:11. The Holy Family, shepherds, manger, Bethlehem backdrop and verse rise as the two leaves open. A folded star, two columns and two scroll ends project from the scenic panels.

![Digital model of the open card](output/Bethlehem_Hero.jpg)

## Make the card

1. Read the [illustrated assembly guide](output/Bethlehem_Assembly_Guide.pdf).
2. Print the [six pattern sheets](output/Bethlehem_Print_Patterns.pdf) on US Letter landscape at 100% actual size. Check the 20 mm ruler. Sheet 7 is an optional outer cover.
3. Score the blue dashed lines, cut the red outlines and keep the gold tabs. Assemble with flexible tape and paper glue.
4. Open slowly after the joints dry. The open card measures 260 × 340 mm.

[Watch the opening, full 360° orbit and closing](output/Bethlehem_360.mp4). Additional views show the [reverse](output/Bethlehem_Reverse.jpg) and [partly open card](output/Bethlehem_Opening.jpg).

## Scripture and imagery

> For unto you is born this day in the city of David a Saviour, which is Christ the Lord.

Luke 2:11, King James Version. [Verse and context](https://www.biblegateway.com/passage/?search=Luke%202%3A7-16&version=KJV)

The angel announces the birth to shepherds in Luke 2. The star recalls the separate account in [Matthew 2:2](https://www.biblegateway.com/passage/?search=Matthew%202%3A2&version=KJV). Mary holds the child in the foreground artwork. The empty manger sits beside the family. The lantern, architecture and colors are artistic choices. The gold verse rises with the scene to suggest an announcement being revealed.

## What moves

Five scenic panels are driven by eight straight links. Each panel has hinged feet. Each link connects the panel to the opposite leaf with two 5 mm tabs. The star, columns and scroll ends are shallow folded reliefs attached to their parent panels. The scene has one opening input. The pictures are original generated artwork printed on real cut silhouettes. The reliefs and links are separate paper parts.

## Build and check the source

See [BUILD.md](BUILD.md) for dimensions, equations and limitations. Install Python dependencies from `requirements.txt`, plus a C++17 compiler and FFmpeg. Then run

```bash
python3 -m pip install -r requirements.txt
bash rebuild.sh
```

The renderer uses the same nets as the PDFs. [Checks.json](output/Checks.json) records the digital checks. No physical prototype has been assembled or tested. Paper thickness, friction, glue and hinge tolerances remain to be tested.

## Files

- `parts.py` defines artwork, cut outlines, score lines and glue tabs.
- `model.py` defines the hinge geometry and moving mesh.
- `printkit.py` and `guide.py` produce the print sheets and guide.
- `render.py` and `raster.cpp` render the model and the orbit.
- `validate.py` checks ideal linkage lengths, sampled crossings, glue contacts and PDF pages.
- `assets/` contains the original generated artwork and the Playfair Display fonts. The font license is in `assets/OFL.txt`.

