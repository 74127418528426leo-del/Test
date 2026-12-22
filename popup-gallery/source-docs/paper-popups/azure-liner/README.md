# Azure Meridian · Folding ocean liner

A full-scale, two-leaf paper ship with a shaped hull, 16 balcony levels on each side, a bridge, two funnels and a printed sea. The [preview](output/Preview.jpg) and [18.9-second simulation](output/Azure_Liner.mp4) use the same surfaces as the cutting plan.

[Interactive 3D viewer](output/Viewer.html) · [Three-sheet trial](output/Pilot.pdf) · [Illustrated guide](output/Guide.pdf) · [Full print edition](output/Azure_Liner.pdf) · [Placement index](output/Parts.csv)

GitHub displays HTML as source. Download the raw Viewer.html and open it locally in a browser with WebGL 2. Drag to orbit, pinch or scroll to zoom and move the opening slider. The end-panel switch is available at 180°.

![Digital render of the fully open liner](output/Preview.jpg)

## Start with the trial

Print Pilot.pdf on landscape US Letter, single-sided, at 100% or Actual Size. Measure the 25.4 mm bar. The three sheets contain two base leaves, two walls, two deck links, one drive and one folding bay. Follow the trial notes and pages 3–4 of Guide.pdf. Let the glue dry and lift the rear leaf slowly. The bay should fold with the walls.

The full build measures 1,800 × 1,060 mm when open. The wall height is about 410 mm. The work needs a large flat surface, flexible tape, a cutting mat, a ruler, a suitable craft knife and thin cardstock. Expect small tabs and extensive repetitive assembly. Test the paper and hinges before printing the entire kit.

## Print files

| File | Letter sheets | Use |
| --- | ---: | --- |
| [Guide](output/Guide.pdf) | 7 | Assembly order, diagrams and checks |
| [Base](output/Base.pdf) | 64 | Two leaves, each 8 columns × 4 rows |
| [Walls](output/Walls.pdf) | 189 | Wall tiles, joined on their blank backs |
| [Decks](output/Decks.pdf) | 99 | Spanning panels and glue tabs |
| [Galleries](output/Galleries.pdf) | 64 | 4,160 sets of floor, rail and canopy |
| [Boats](output/Boats.pdf) | 3 | 24 orange lifeboat-panel sets |
| [Caps](output/Caps.pdf) | 6 | Removable end panels |
| [Drives](output/Drives.pdf) | 1 | 12 four-bar drive strips |

The [bookmarked full edition](output/Azure_Liner.pdf) combines the guide and 426 cutting sheets into 433 pages. Pilot.pdf is separate. Use Parts.csv for exact locations. Open the ID column as text to preserve leading zeros.

## Assembly

1. Check the ruler on each sheet. Trim and butt-join base tiles, then hinge the two leaves at the spine. Front b increases toward you. Rear b increases away from you.
2. Join wall tiles by their IDs and coordinates. Tape only the blank backs. Fold feet toward +b and glue them to the gold pads. On lanes below b = 102, glue the printed foot face down. On the other lanes, glue the blank face down.
3. Fit deck panels between neighboring walls with both tabs down. Connect the 12 drive strips from the rear leaf to the root wall at b = 2, h = 28. Keep each hinge free and test slowly.
4. Match each F, R and C set. Fold F tabs down at the wall and up inside the rail. Fold C tabs up at the wall and down inside the rail. Mirror the projection on the opposite side. Use Parts.csv for each wall, height and x coordinate.
5. Open to 180° and tape the E panels along their wall edges from the back. Fit them by hand. Remove all E panels before closing. Stop if a joint catches.

The guide explains the tab faces and placements. Printed windows, portholes, water and lifeboat markings are artwork. The hull ends, decks, walls, bay floors, rails and canopies are separate paper surfaces.

## Complexity and limits

The 13,915 cut structural pieces comprise 479 wall tiles, 552 deck panels, 320 removable end panels, 12 drives, 12,480 balcony pieces and 72 lifeboat-panel pieces. Base tiles, tape and glue are excluded. The 12,480 balcony pieces alone are 10.10 times the 1,236 structural pieces in the seven prior kits combined. This measures separately cut pieces. The 4,160 bays repeat a three-piece design and share one opening motion.

The 320 end panels are installed by hand after opening and removed before closing. The moving model assumes ideal hinges and zero-thickness motion. The video is a digital simulation. No full-size physical build or closure test has been performed. Paper thickness, adhesive, friction and strength remain unverified.

## Rebuild and verify

See [BUILD.md](BUILD.md), [Checks.json](Checks.json) and the source in this folder. Keep the released output files together. Run the tests after changing any geometry or artwork. The bundled fonts include their license files.


