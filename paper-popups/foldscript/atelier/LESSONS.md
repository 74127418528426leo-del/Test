# What failed, what changed, what to check next

This is the repair history behind the River of Life series and the reusable workshop. Earlier failures remain useful evidence. Observations about the physical behavior of unbuilt designs are hypotheses. The regression tests cover specific digital failures.

## Decisions that changed the design

| Failure or misleading impression | Correction to keep | How to catch a recurrence |
| --- | --- | --- |
| A frontal stack looked deep until viewed end-on. | Cut crossing profiles in both directions. Add real hinged faces, paired roof surfaces and articulated banks. Keep some air around the focal form. | Look at the edge, overhead, both diagonals and reverse in `Views.jpg`. A strong front picture alone is insufficient. |
| A beautiful rigid sculpture could sit in a fitted case. It did not fold with the book. | Derive each pose from the opening angle. Give every added object a support and an address in the paper net. Keep the fitted experiment separate. | Try 0°, a tiny opening, half-open, full and the return. Check extents, edge lengths and both endpoints in the reopened Blender scene. Never scale, hide or clip an offending piece. |
| The original emphasis on the center left the pages empty. | Distribute ten raised banks, 26 hinged pads and 12 butterfly links across both pages. One wing stands on a stem and its partner connects two rails. Gold and color run through the spread. | Check depth from both ends. Distinguish independent parts, integrated cut silhouettes and ink. The banks remain open paper surfaces. |
| A denser center can obscure the scene and worsen closing thickness. | Vary heights. Use a low foreground and step down at the edges. Redistribute overlaps and keep the greeting and binding clear. | Compare `closed_max_sampled_layers` and `closed_outer_margin_mm` against a reference, then inspect near closure. A part count is a poor predictor of thickness. |
| An old instruction sent every tab toward the preceding tick. | Use the actual score and receiver. Right link ends use mountain folds toward the lower numbers. Most left ends use valleys toward the higher numbers. At the end of a rib both ends can be mountains. | Read the generated exception list and check the printed arrow, color, rib and tick. The reference has six exceptions listed below. |
| Two ends of a raised connector can look aligned when measured from the wrong origin. | Measure each crease from its own strip's near end. DB1 goes 37 mm along DA, 27.9 mm along DB, both 19 mm up. The local readings differ by 9.1 mm. The centers are at common stations 65 and 71.9 mm, which gives the actual 6.9 mm offset. | Dry fit the actual DB1 pilot. Use the numbered table, with the top tab toward the inner bank. D and G have different print orientations. |
| Roof halves can be mistaken for one permanently bonded cap. | Hinge each half to two adjacent walls. Keep the ridge and corner folds free. The peaks meet in the open position and separate through the fold. | Try the enlarged tower pilot. If it catches, lift the tape and check a wall pair. Never glue the two tips or the two diagonal seams together. |
| Five fragile necks split under a 0.15 mm inward offset in the 189-piece trial. | Add support where a connected cut outline becomes separated on erosion. Preserve hinge land and station boundaries. | The five IDs were B02-05, B04-04, B06-03, B06-04 and B06-07. Audit all nets at 0.025 mm increments through 0.500 mm. This checks topology only. |
| Replacing swans with pines removed paper under two anchor tabs. | Reconstruct the full receiver patch from its station. Add support to the root, then check both faces and all surrounding lands. | The winter case exposed 8.0149 mm² missing from the shared profile at station 42 mm, height 12 mm for DA1 and GA1. Inspect `repairs.json` and the rebuilt panels. |
| A floating contour or narrow web could be printable but detached. | Ground elevated sections, add a genuine paper stem where possible, and inspect any outline simplified for the cut. | Compare the intended shape with front and reverse nets. Inspect repair locations. Very small disconnected flecks may be omitted. The graph checks addressed parts, not fine artistic fidelity. |
| Old assembly counts and references survived design changes. | Build the part index before exporting the viewer. Calculate sheet numbers, folds and exception lists from the actual model. Use the same names in the kit and guide. | Compare the sheet index, visible IDs and artwork. The Bloom reference has 50 integrated flower motifs, 237 separate inserts and 522 mountain/valley score paths. These are three different counts. |
| The render, guide and film could be drawn from different revisions. | Generate them together. Put the model key into the geometry record, viewer data, document metadata, scene and film tag. Check immediate exports and save file digests. | Run `verify` from a trusted source. For stronger evidence run a clean rebuild. Digests from the same author do not establish independence or prevent deliberate replacement of every file. |
| The earlier originality screen accepted many variations. | Separate color changes, new cut contours, new adjacency, new motion and a new operating principle. | [The historical audit](../mechanisms/OriginalityAudit.json) recorded 100 earlier passes and zero under the stricter standard. Use `compare.py` only for named geometric differences. A claim of mechanical invention needs its own controls, prior-art work and evidence. |

### Exact reference addresses

The six double-mountain cross-panels in In Bloom are B00-17, B01-17, B03-16, B11-06, B12-06 and B15-04. Recalculate this list for a new book. R00 and L00 are separate anchors. Attach each R01 through R17 to the corresponding tick on L00. Do not treat an R number as a pattern page.

| Configuration | Insert count | Peak sampled overlap | Paper alone at 0.08 mm |
| --- | ---: | ---: | ---: |
| Earlier folding trial | 189 | 57 | 4.56 mm |
| In Bloom | 237 | 49 | 3.92 mm |
| Sky Regatta | 275 | 55 | 4.40 mm |

These are idealized overlap estimates on a grid. They omit real fold radii, tape, covers, adhesive and trapped air. Extra material is needed for the binding. Never advertise a zero-thickness pose as the physical closed thickness.

## Workshop debugging

| Symptom | Action |
| --- | --- |
| `ROOF_SUPPORT`, gap or tall | Match the reported wall and grid interval. Move the plot away from a motif or correct its height. Confirm all roof edges still have a wall. |
| No paper, overlap, wrong tick or unreachable ID | Trace the named endpoints in `assembly.json`. Reconstruct the entire tab polygon on the correct receiver face. Restore stock or reposition the hinge. Recheck the other side. |
| Net splits at an offset | Widen the narrowest bridge or merge it into a grounded support. Keep printable strokes clear of scores. Reject a surviving outline if an essential tab has vanished. |
| `STACK` | The paper estimate alone exhausts the entered gap. Reconfigure overlaps, choose a genuinely different stock or measure a different binding. Do not delete the measured constraint to obtain a pass. |
| Part picker fails before print | Use the layout computed from the current model. The output index does not exist yet. Check the full menu, a real hit test and phone viewport. |
| Blender looks in the parent folder | Give Blender an absolute script and scene path, set its working directory and PWD, pack the images and reopen the result. |
| Under-book view shows a shadow | Remove only the virtual tabletop for that angle. Keep all leaves, edges and inserts. |
| Close-up fails film comparison | Compare like with like. Convert the full decoded image to RGB and use the same BOX reduction on both inputs. The first Regatta build at frame 528 measured 6.9296 mean channel error when resizing in YUV. The corrected RGB comparison measured 2.2227 on the same film. The rejection threshold stayed at 5. Decode all frames and compare all nine reference views. |
| Generated preview images invalidate the next build | Keep runtime JPGs out of the input inventory. Fingerprint the actual code, fonts, reference artwork, package versions and brief. Treat changed sources as a new job. |
| A prior job exists in the output folder | Choose a clean destination. Only use `--reuse` to recheck a matching local output. A recheck time cannot be quoted as generation time. |

## Paper trial

1. Keep the model key. Print `Trial.pdf` single-sided at 100% on US Letter. Check the 50 mm line and measure stock thickness. Make the enlarged split tower and the DB1 wing separately.
2. Record registration, both fold directions, adhesive, drying time, grain, placement deviations and whether each end can be reached. Remove temporary guides. Open and close slowly, then check again after curing. Stop on the first rub, buckle, pull or catch. Never force closure.
3. If both pilots work, read `Guide.pdf`. Pages 13–16 are single-sided skins. Test duplex registration on one sheet of `Patterns.pdf` using long-edge flipping. Cut internal openings before external silhouettes and score before separating the small parts. Review tool access for every opening.
4. Check one bay before adding neighbors. Measure the natural folded gap with the actual assembly. Allow for the boards when fitting the outer hinge. Record opening height, edge exposure, first binding angle, affected IDs, cycles, damage and observations in a separate copy of `trials.csv`.
5. Compare predicted and measured behavior. Repeat with a deliberately displaced attachment and an unchanged control. Change one cause at a time. Check again after every fixture has been removed. Preserve failed trials. A successful pilot only tests its module. A full independent rebuild requires a second builder and measurements.

### Extend this history

When a defect appears, retain the smallest reproducing brief, source commit, engine and environment versions, first bad pose, part IDs, measurements, visual evidence, suspected cause, exact repair, control and rerun. Add an automated regression before declaring the software issue closed. Keep user designs, photos and measurements private unless authorized. Use anonymized reproductions for public tests.
