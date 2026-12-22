# Mechanism notebook

## How to read this study

The source is Duncan Birmingham’s [Pop-Up Tutorial 40, Part One](https://www.youtube.com/watch?v=ygD5HWYFy44). The times below refer to that video. The presenter surveys books and points to other tutorials. Several mechanisms are shown from the side or in motion, but the video does not supply full cutting patterns or measurements. The patterns in this folder are new exercises derived from elementary hinge geometry. The tutorial numbers are the presenter’s references, not our pattern numbers.

The automatic captions confuse several names. Library collections identify Lothar Meggendorfer, Louis Giraud, Theodore Brown and Harold Lentz. The video’s judgments about inventorship are the presenter’s interpretation. The history of movable books extends well before the examples here.

## Time map

| Video time | What to inspect | Design lesson |
| --- | --- | --- |
| 00:35–01:40 | International Circus and The Doll’s House | Repeated parallelograms lift a sequence of scenes. Look end-on for the supporting pillars. |
| 01:40–02:35 | City Park and peepshow layers | A concertina can be arranged by hand. Unsupported layers can rock. Add a second support when rigidity matters. |
| 02:38–03:52 | Daily Express house and bed | An open-topped body can use a separate upright to lift a lid. A zigzag screen provides scenery behind it. |
| 03:53–05:19 | Ears and baby in a bath | A V-fold changes the direction of a feature. An extra flap can move with it, although more parts do not always improve the result. |
| 05:22–06:29 | Pagoda, bridge and rickshaw | Combine an open-topped body with repeated parallel folds. Vary the size and placement of secondary planes. |
| 06:30–07:39 | Flower fairy | A backward-leaning V and additional creases give a more complex shape. The presenter notes that the full mechanism is hard to see. |
| 07:40–08:29 | Sawing log | A V-fold moves the figure and a zigzag permits a sliding-looking action. Trace the moving part and its flexible connection separately. |
| 08:30–09:51 | Circus tent | A tab attached too near the spine restricts the opening. Inspect the actual glue location on both sides. |
| 10:00–11:31 | Dancers and background | A box raises one figure, a pointed V moves another, and linked parallelograms raise the background. Different motion can improve the scene. |
| 11:32–13:04 | Bass viol and drama | Two pillars can support a lid. An end wall can also carry a moving feature. Nested boxes and extra creases add form. |
| 13:05–13:55 | Pinocchio | A head attached separately at the spine rises through a folded pyramid. Leave a clear passage around the moving head. |
| 13:56–14:59 | House and fairy | An open-topped shape supports secondary planes lifted by a 45-degree fold. A split sheet with two feet can stabilize a tall figure. |
| 15:00–15:57 | Fish and Pinocchio | Arches frame smaller 3D additions. A pointed V can lean. Missing pieces in an old book limit what can be inferred. |
| 15:58–17:05 | Goldilocks house | Combine a symmetric parallel fold, a V for a figure, extra creases for the roof and another parallelogram. |
| 17:06–18:37 | City Park, Doll’s House and Circus set out | A concertina play set is distinct from a page-driven pop-up. Repeated units can support one another when arranged correctly. |

Times are approximate. The original book illustrations and the presenter’s complete tutorial patterns are not included. The video names tutorials 2, 3, 4, 5, 6, 7, 8, 14, 18, 20, 21, 23 and 34. A reference to a tutorial is not a complete demonstration of its construction.

## Mechanism selection

### V-folds and pointed silhouettes

A V-fold has two faces joined at a ridge and two feet on different leaves. A crease direction is a geometric constraint. A pointed outline can be cut into the moving face without changing the hinge geometry, provided the cut leaves the hinges and load paths intact. Use the right, acute and obtuse examples to compare how the ridge rises and leans. Keep the angle between the flat hinge rays distinct from the angle of the pads drawn on the base.

Our symmetric construction uses a common point O on the spine. Each base hinge ray has length 36 mm and makes angle α with the positive spine direction. The flat net has rays at ±γ from the ridge, and a 49 mm ridge. The tab runs from 4 to 33 mm along each ray and extends 6 mm outward. The base pads use α and the net tabs use γ. They are deliberately different angles. For these examples α ≤ γ ≤ 90 degrees.

At opening θ, the unit hinge rays are A = (cos α, sin α, 0) and B = (cos α, sin α cos θ, sin α sin θ). The unit ridge U must satisfy U·A = U·B = cos γ. In model.py we solve for a vector in the plane of A and B, then choose the perpendicular branch that rises as the card opens. At zero opening the rays coincide, so the code uses the limiting direction. A valid solution must have a nonnegative squared perpendicular component. This particular construction is symmetric. It does not cover every pointed or obtuse V-fold shown in the video.

### Parallel folds and a driven box

A parallel crease runs along the spine. A useful way to design a standing scene is to choose the front leaf as a fixed reference, put feet at measured distances from the spine, and connect equal-height points on adjacent walls. The distances between those points must remain constant at every opening angle. A separate driver from the rear leaf can set the shared wall tilt.

Our box uses two 44 mm walls, a 20 mm deck and a 44 mm driver. Both wall feet are on the front leaf at 12 and 32 mm from the spine. The driver foot is 12 mm from the spine on the rear leaf. At opening θ let s = sin(θ/2), c = cos(θ/2), n = −12s/44 and z = sqrt(1 − n²). The wall direction in the front-leaf cross section is (k,m) = (sn + cz, sz − cn). A top point at height h along the wall is (b + hk, hm). The driver joins the rear anchor to the front wall top. The deck stays parallel to the front leaf. At 180 degrees the top of the front wall sits directly above the spine, 42.3 mm high. At zero the walls lie along the front leaf.

A rigid end wall would prevent this tunnel from folding. If an end is needed, use a separate hinged end flap with its own compatible fold, or attach it by hand only after opening. Check both wall feet and the driver before adding decoration. The historical box with two pillars suggests supporting a broad lid at more than one point. Any extra support must agree with the existing movement.

### Roofs and unequal parallel creases

A roof uses two sloping panels meeting at a ridge. At each opening, the ridge is the intersection of circles centered on the two feet. The radii are the slope lengths. The symmetric example has base offsets 14 and 14 mm and slopes 40 and 40 mm. The asymmetric example uses offsets 12 and 18 mm and slopes 36 and 30 mm. Both satisfy the closed condition a + c = b + d. Choose a branch that rises and stays continuous as the pages move.

These are two-slope exercises with parallel ridge and foot creases. They illustrate unequal geometry. They are not a claim to reproduce the precise asymmetric fold of the historical pagoda. To use a roof on a building, keep its feet on the driven base, add printed windows to the slopes, and test clearance against nearby scenery.

### Zigzags, screens and motion

A zigzag alternates folds. It can be a hand-set screen, a flexible connection between moving pieces, or a driven component if its anchors constrain it. These are different uses. The four-panel strip on sheet 10 is hand-set. Score at 22 mm intervals and alternate the folds. A loose screen can sway; a second support can steady it but can also overconstrain it.

The saw scene shows why a moving feature needs travel. Mark the two extreme positions of the figure first. Leave room for the blade at both extremes. Use a flexible folded connector or a pivot with clearance, and attach only the intended ends. A rigidly glued blade cannot slide. Our workbook does not include a validated saw linkage. Test a paper mock-up before attempting a moving arm, mouth or instrument bow.

### Extra creases, arches and layered pieces

A crease can let a flat face turn a corner or make a roof ridge. First locate the crease on the uncut net. Fold the plain shape and mark the intended change of plane. Add a score only if the shape can still flatten without stretching. A new crease that crosses a glue pad changes the linkage. Try a scrap before changing a release pattern.

An arch is an opening in a supported face. Keep the rim continuous and leave the foot and link contacts solid. An open-bottom notch can be cut from an outside edge with scissors. A fully enclosed window needs a safe entry into waste or a knife and mat. The arch on sheet 10 is hand-set. To make a driven arch, cut the notch into an already driven wall and rerun its motion and contact checks.

Small 3D pieces can be folded onto a larger surface. Keep the footprint inside solid stock and leave the hinge free. Check the closing stack at several angles. On the fish scene, the pointed inner figure and surrounding arches provide depth. For a pyramid, sketch the triangle faces as a net, preserve a shared crease, and check the top and side views. A head attached at the spine needs its own path through the pyramid. The workbook does not supply a tested pyramid or a moving head.

### Concertina and peepshow

A concertina unfolds into a sequence of scenes. It may stand in a zigzag on a table without being driven by a book spine. Plan each frame’s width, the viewing direction and the overlap between frames. Alternate the hinges and leave room for the frames to stack. The historical peepshow uses supports between layers. Inspect it end-on to see whether a pillar is missing. If a layer rocks, widen or duplicate the support and check that it still folds.

## Applying the lessons to another card

1. Sketch the open scene and mark the empty spaces. Decide which details are printed, hand-set or driven.
2. Draw a side section in millimetres. Label the spine, every foot, every hinge and each moving face.
3. Give each moving face a path to the driving leaf. Check the full glue rectangles against solid paper. Record the fold-to-fold length, not just the strip’s total length.
4. Sweep the geometry from closed to open. Check length constraints, the chosen branch, the projected stack, neighboring parts and attachment points. Test a deliberately displaced tab.
5. Print an inexpensive sample at actual size. Open and close it slowly. Photograph the front, back and underside, and record paper weight, scale, glue and any interference.
6. Update the source pattern after a failure. Regenerate all dependent sheets and views. Keep the old release and the failure record.

## Sources

- [Pop-Up Tutorial 40, Part One](https://www.youtube.com/watch?v=ygD5HWYFy44) supplies the visual examples and tutorial numbering.
- [Robert C. Williams Museum of Papermaking, History of Paper Engineering](https://paper.gatech.edu/kinetic-joy/history-paper-engineering) provides historical context.
- [Bowdoin College Library, A Prelude](https://library.bowdoin.edu/arch/exhibits/popup/prelude.shtml) describes earlier movable-book traditions.
- [University of Virginia Library, Pop-Ups](https://explore.lib.virginia.edu/exhibits/show/popgoesthepage/walkthrough/popups1) gives context for Giraud and Brown.

The explanations, equations and practice patterns here are original study material. No video frames, captions or historical illustrations are included.

