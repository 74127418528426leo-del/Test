# How to turn an open-card photograph into a folding pattern

## What to preserve

Begin with the dominant silhouette and empty space. Estimate height relative to width using the pictured subject, excluding the table. Record what rises from the page, what crosses a gap, what appears behind the subject through holes and what lies flat. Sketch the open view before choosing a hinge. Avoid borrowing scenery from a previous release just because its mechanism works.

| Study | Evidence in the picture | Choice for the working pattern |
| --- | --- | --- |
| First Waltz | A very broad pink and red crown, small central opening, raised LOVE to the left, unframed black dancers on the right, blush ground with hearts and envelope | Keep this scene free of houses and bridges. Stagger four irregular curved crowns, offset their openings, preserve the gap below the pendant, and give the dancers a narrow rear leg. |
| Fair Wind | Three masts, cream scallops and jibs, dark stays, open air, two flags, black and white topsides above brown wood, blue chart under the hull | Separate sails from masts and keep real air between them. Use thread on one rigid plane. Preserve the 3 mm deck step. Print tiny fittings and ladder rungs. |
| Switchback | Warm rock faces over darker firs, golden trail with tiny hikers, brown cabin right of center, a cascade and a wooden bridge over water at left | Put painted distance on the rear peak. Move the cabin and cascade into the next row. Advance the hikers and two spruces. Drive the rail pair through the right pier. |

The reference tree suggests intersecting vertical ribs. Its interior cuts and slot locations are hidden. The working pattern uses parallel crowns and horizontal crosspieces. The ship uses cut paper sails with drawn highlights. The alpine base uses a flat painted stream instead of a recessed bed. These choices preserve scissor access and the same parallel-hinge motion across all three studies. No manufacturer's cutting geometry or hidden dimensions were available.

## Plan in millimetres

Every front and rear leaf is 254 × 184. Measure x from the left end of the spine and b from the spine toward the viewer. The height h starts at each panel's foot fold. A face-down panel covers points (x, b + h). The feet are 8 mm deep. All free spans equal the difference between the foot offsets. Gold A glues below the hinge, and blue B meets the next white back above it. Both tabs are 5 mm deep. K tops are 6 mm deep.

| Study | Crease offsets and standing parts, far to near | K offset / free arm | K reaches the back at | Largest folded reach |
| --- | --- | --- | --- | --- |
| First Waltz | 6 A and W, 22 B, 38 C, 54 D | 6 / 35 | 41–47 | 179 |
| Fair Wind | 3 R, 19 M, 33 S, 47 N | 3 / 18 | 21–27 | 176 |
| Switchback | 6 M, 33 F and C, 55 H and T, 78 B, 98 P | 6 / 44 | 50–56 | 159 |

For each model.json, the panel key identifies its guide letter. The box is [left, width, height]. The first ring gives the outside cut path, and remaining rings are interior windows. Each foot is an x interval. A leg specifies its driven panel and x interval. Links give [number, donor, receiver, left, right, hinge height, free span, surface]. Each thread gives [panel, x1, h1, x2, h2, line width]. Each relief leaf gives [x, h, rotation in degrees, color index]. These last two groups are optional.

| Study | Paths from the driving supports | Assemble in this order |
| --- | --- | --- |
| First Waltz | K to A, then A to B to C to D. A second K drives W directly. | D, C, B, A, W, then both K legs |
| Fair Wind | Both K legs drive R. R opens M, M opens S, and S opens N. | N, S, M, R, then both K legs |
| Switchback | Two K legs lift M. One chain runs through F, H, B and P. The other runs through C and T. | P, B, T, H, C, F, M, then both K legs |

The rear leg has equal front and rear foot offsets d and equal arms L. For interior angle θ, take s = sin(θ/2), c = cos(θ/2), e = (s,c), n = (−ds/L, √(1 − (ds/L)²)). A panel point has section position b e + h n. The driven joint d e + L n lies on the bisector. Two points at equal h remain separated by (b₂ − b₁) e. At closure the reach is b + h. Rotate the entire section to show the front page on the table. This idealization models no thickness, hinge stiffness, adhesive buildup or slack.

## Corrections to keep

- A circular crown gave the wrong outline. Two separate shoulder curves, a low notch and tapered sides restored the heart. The lettering needed to move left to stay legible through the front layers.
- A pendant can pass a connected-component test by accidentally touching the lower branches. Inspect its intended support and the air beneath it separately. The current test checks the stem and five clear locations around the drop.
- A bowsprit appeared connected at normal scale but broke away after a 0.5 mm outline inset. Extending the spar into the hull fixed it. Check the outer profile and all internal windows.
- Two waterfall joints extended into the cut edge. Final links 2 and 5 use x = 67–83 and 81–89 respectively. Copying the same x interval onto two different sloping edges is unsafe.
- Verify the front texture against the printed sheet. The spine is the top in the front-page PDF and the bottom on the back. The first preview inverted the front image. Look for the envelope in the foreground and the river meeting the correct side of the seam.
- Inspect the actual last decoded video frame. A container can report one more frame than decodes. The encoder now assigns consecutive timestamps after joining the stills and reverse pass.

## Next photograph

Preserve the image's subject count, handedness, gaps, scale and printed ground. Choose a camera that exposes the important overlaps. Print the details too small for the intended scissors. Give each structural layer a plausible drive and a named press point. Render the actual masks and inspect front, back, folded and half-open views. Save the visible tradeoffs, failure cases and reproducible tests. A reader must be able to identify the same pieces in the video, guide and cut sheets.

