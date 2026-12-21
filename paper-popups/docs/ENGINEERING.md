# From a drawing to a folding paper mechanism

Use the tables as measurements for checking the patterns. A maker prints the actual shapes and aligns the pads. They do not have to plot the coordinates by hand. The [Rosewater guide](../rosewater/Rosewater_Guide.pdf) and [Moonrise guide](../riviera/Moonrise_Guide.pdf) show the work from the maker's side of the table.

## 1. Decide which details will move

Sketch the open silhouette at actual size first. Turn the composition sideways. If a proposed detail has no thickness or separation in this view, decide whether to print it or give it a real hinge. Then draw the same layers lying on the front page. Make the motion possible before investing time in the illustration.

**Rosewater.** The heart tree has two separate pierced crowns, a small suspended heart and optional folded leaf accents. The cottage and porch sit on separate planes. Two rails stand 28 mm apart. A wide plank strip forms the deck and drives the front rail. The people are a joined silhouette, and the little scrolls, blossoms, window frames and most tiny hearts are printed.

**Moonrise.** The car has a separate near side and far side. Instead of three hidden braces, use the luggage rack, seat surface and vented hood themselves as the braces. Lower the middle one to suggest an open interior. The extra circular wheel faces move out 15 mm in front of the near side. The village and the bay have their own hinges. The headlights, spokes, chrome, seats on the far profile, mountains and sailboats are printed. The wheels do not spin independently.

The basic unit on each card is a picture on a folded foot. The rear support pulls one picture up as the book opens. A strip between two pictures, with both folds at the same height, keeps them parallel. Several strips on a single piece must all agree on the separation. A mistake of even a millimetre can put a twist into the paper.

## 2. Keep four coordinate systems distinct

1. **The cut sheet.** Landscape US Letter is 279.4 × 215.9 mm. Draw in millimetres from the bottom left. ReportLab uses points. Apply 72 / 25.4 once at the beginning of each page. A 25.4 mm bar must be exactly 72 PDF points long.
2. **The open book.** Each leaf is 254 × 184 mm. The spine is the 254 mm edge. The front page lies closest to the viewer, and the back page lies beyond the spine. The open book is 254 × 368 mm. The spine is distance zero on both leaves. On the front, positive distance runs toward the viewer. On the rear it runs away. Measure x rightward from the left edge, with the artwork facing you.
3. **The upright picture.** A point is (x,h). h starts at the foot crease and increases toward the top of the picture. Its attached 8 mm foot occupies h from −8 to 0 before folding. Use the same absolute x on each panel, even if that panel has been translated elsewhere on a cut sheet.
4. **The flat assembly.** A picture with foot offset b falls face down toward the viewer. Its point (x,h) lands at (x,b+h) on the front leaf. The folded foot covers b through b+8. Turn it about a horizontal line. A flip from left to right would swap the headlights and miss the glue targets.

The file `model.json` in each kit contains five entries in order. They are a texture bounding-box dictionary, foot intervals, base offsets, numbered links and rear legs. A box is [left, bottom, width, height]. It can include transparent air. A link is [id, donor, receiver, x0, x1, hinge height, free span]. Moonrise also stores an artwork key at the end. Read the file from the design folder. Letters have different meanings in the two designs.

## 3. Build the small heart first

Print only Rosewater sheet 8. The practice book is a single 104 × 176 mm rectangle. Fold the two halves together at 88 mm. The centered pads on the front have creases 12 and 38 mm from the spine. K sits 12 mm across the spine. The printed base origin on the cut sheet is (12,20), so the crease is at sheet y = 108.

1. Cut out the whole base, heart A, flowers B, K and link 1. Keep both colored ends of the link and all three feet. Count five pieces. Keep these parts separate from the main kit.
2. Bring the prints together at the blue spine. Press the fold. Open the book flat, FRONT nearest you. Fold each picture foot onto its own picture. Fold K's FOOT onto the brown side. Flex the small dashed lines both ways and unfold the loose strip.
3. Put flowers B face down, flower tops toward you. Set the folded foot on the B patch. Glue only its blank back. The crease is on the pad edge closest to the spine. Check for a white picture back.
4. Set the heart face up. Glue the printed gold 1 A directly onto gold 1 on A. Match the upper edge of the patch to the A crease. The free strip points toward the top of the heart, white side facing you. Let the joint set.
5. The 18 mm wide link has a 26 mm free center and 7 mm tabs. Its first fold is 24 mm above the heart foot. The second is 24+26 = 50 mm above that foot when flat. Its free end occupies 50 through 57. After mounting A, this becomes 62 through 69 mm from the spine, exactly 24 through 31 mm above the foot of B.
6. Test A in position. Hold its folded foot over A and confirm the entire free end is behind B. Apply glue to the blank foot back and blank 1 B back only. Lower the heart and press the foot first, then the end, about 65.5 mm from the spine. Allow to set flat.
7. Put K on the back page pointing away. Glue just its folded FOOT back. Wait. Coat the white back of TOP and close the rear page over the front page. Press about 60 mm from the spine at the center. Let dry fully. Reopen by lifting the rear page slowly.
8. If the heart stands alone, inspect the back of B. An early practice version had too little flower panel above 24 mm. Use the current sheet. The corrected outline leaves stock all the way through 31 mm. If the heart stays down, inspect K first.

## 4. Main cards. Set out the base and prepare the folds

1. Print single-sided. A light paper trial avoids wasting card. For a finished trial, a starting choice is 160–200 gsm for the base, 120–160 gsm for large pictures, and 100–120 gsm for the links, within printer limits. Heavier stock increases bulk and resistance. These ranges are suggestions awaiting physical trials.
2. Choose actual size, landscape, US Letter. Disable automatic fit and borderless enlargement. Check each available one-inch bar. On Rosewater use sheets 1, 2 and 8 for the bars. Ensure the other pages share those print settings. All six Moonrise sheets carry a bar.
3. Cut only around the outside of the two base rectangles. Place sheet 1 nearest you with sheet 2 beyond it. Align the long spine edges without overlap. Use the stream or the paired K pads to check orientation. Hold the ends temporarily. Flip the pair together. Tape the entire seam on the blank side. Trim tape flush. Remove temporary tape. Fold prints together and reopen.
4. Before separating pictures, pencil each letter on its blank back. Start with large cuts and turn the paper into the scissors. Each rectangular patterned foot is integral. A dashed blue rule is a fold. The numbered patches stay attached. Keep small parts from one kit together.
5. Rosewater's heart openings use a temporary fold through x = 59 on the standing picture. Match the two halves of the white opening. Cut from its lower tip along a lobe to the notch and flatten. The outside lobes are intentionally asymmetric. Open the underside of the bridge from its lower edge. Pinch the diamond band through the widest points and snip a V at each white triangle, or leave these printed. Enter the dancers' inner space down the marked red path. Leave the grassy base intact.
6. Moonrise has no enclosed cutouts. Cut the seatbacks and windshield from the surrounding waste. Cut the low roofline between buildings, leaving the walkway below. Leave all four printed wheels attached. The two extra faces are separate pieces with feet.
7. Crease at the blue rules with a ruler and the back of a spoon. Never run a cutting blade along the fold. Flex each strip end in both directions once. Flatten the strips. Bend each picture foot onto the printed surface, patterned side touching the picture. Unfold a foot temporarily if it covers a low A patch.
8. Work face up to attach the A ends. Hold a strip with gold A below and blue B above. Coat the printed face of gold A. Turn the strip over side to side so B still points up. Cover the matching numbered patch exactly, with the crease at its upper edge. The long white back of the strip is visible. Keep the middle and B dry. Refold any foot you opened. Let the A joints dry before stacking.
9. When placing a picture on the base, test it first without glue. Lower it toward you face down. The folded feet go underneath. Start each crease on the edge of its matching base pad nearest the spine. The B tabs should meet the white backs of pictures already mounted. Lift it, glue only the blank backs of the folded feet and the blank backs of the B tabs. Match both feet first, then press each B without sliding the picture. A removable clean scrap can hold a loose B off the next surface until aligned. Remove it before pressing.
10. Build from the row nearest the viewer toward the spine. This is the reverse of the order in which the motion is driven. Leave the stack flat until both rear legs are attached. Keep all moving middles free of glue.

## 5. Rosewater Lane. Exact placement

All dimensions below are millimetres. Intervals are measured from the left edge of the trimmed base. b is the foot crease distance from the spine. Uncut panel heights in the model are conservative texture box heights.

| Row | Piece | b | Foot x intervals | Height bound |
| --- | --- | ---: | --- | ---: |
| Near | F, daisies | 66 | 9–73 | 31 |
| Near | B, front bridge | 66 | 78–96 and 158–176 | 49 |
| Near | W, dancers | 66 | 181–245 | 78 |
| Middle | L, front crown | 38 | 40–74 | 123 |
| Middle | R, rear bridge | 38 | 78–96 and 158–176 | 49 |
| Middle | P, porch | 38 | 181–245 | 68 |
| Rear | T, tall tree | 12 | 28–96 | 129 |
| Rear | H, house | 12 | 157–242 | 100 |

For each strip, width = x1 − x0. Cut length includes both tabs. The last column is the distance from the spine to the center of B when the card lies flat. Press at the midpoint of the stated x interval.

| Link | A to B | x0–x1 | h | Free span | Each tab | Cut width × length | Press from spine |
| --- | --- | --- | ---: | ---: | ---: | --- | ---: |
| 1 | T to L | 50–68 | 24 | 26 | 7 | 18 × 40 | 65.5 |
| 2 | T to R | 80–94 | 18 | 26 | 7 | 14 × 40 | 59.5 |
| 3 | H to R | 160–174 | 18 | 26 | 7 | 14 × 40 | 59.5 |
| 4 | H to P | 196–228 | 25 | 26 | 7 | 32 × 40 | 66.5 |
| 5 | L to F | 45–65 | 10 | 28 | 5 | 20 × 38 | 78.5 |
| 6 | P to W | 199–227 | 10 | 28 | 5 | 28 × 38 | 78.5 |
| 7 | R to B | 78–176 | 26 | 28 | 5 | 98 × 38 | 94.5 |
| 8 | T to L | 13–23 | 86 | 26 | 7 | 10 × 40 | 127.5 |
| 9 | T to L | 24–34 | 105 | 26 | 7 | 10 × 40 | 146.5 |
| 10 | T to L | 84–94 | 105 | 26 | 7 | 10 × 40 | 146.5 |
| 11 | T to L | 95–105 | 86 | 26 | 7 | 10 × 40 | 127.5 |

**Assembly order.** Glue the top 5 mm of the pendant stem behind L with its printed face toward the viewer. The modeled stem is centered on x = 59 and contacts heights 99–104. The heart hangs free in the opening. Attach the feet of F, B and W first. Add L and strip 5, R and the full deck 7, then P and strip 6. Check that both rail pairs straddle the same arch. Mount H with 3 and 4. Mount T with 1 and 2 and any of 8–11 prepared from sheet 7. Finally use K at x = 49–69 for T and 198–218 for H. Test the motion before adding extra folded leaf hearts. Glue only one half of each, a few at a time, away from J and the moving joints.

**Why the deck is 98 mm wide.** It spans both 18 mm piers and the 62 mm opening. The rear A region is h = 21–26 and the front B region is h = 26–31. The top of the underside curve is at 19.5 and the low tips of the optional diamonds at 32.1. There is little room for moving a crease. A wider tab could reach a hole.

## 6. Moonrise Motor Club. Exact placement

| Row | Piece | b | Foot x intervals | Height bound |
| --- | --- | ---: | --- | ---: |
| 1 | L, loose left wheel | 102 | 46–70 | 42 |
| 1 | R, loose right wheel | 102 | 184–208 | 42 |
| 2 | D, near side with mirror | 87 | 45–71 and 183–209 | 54 |
| 3 | C, far side with seats | 55 | 45–71 and 183–209 | 73 |
| 4 | V, village | 34 | 20–81 and 173–234 | 122 |
| 5 | S, sky and bay | 12 | 20–81 and 173–234 | 151 |

| Link | A to B | x0–x1 | h | Free span | Each tab | Cut width × length | Press from spine |
| --- | --- | --- | ---: | ---: | ---: | --- | ---: |
| 1 | S to V | 28–60 | 42 | 22 | 6 | 32 × 34 | 79 |
| 2 | S to V | 194–226 | 42 | 22 | 6 | 32 × 34 | 79 |
| 3 | V to C | 45–71 | 24 | 21 | 6 | 26 × 33 | 82 |
| 4 | V to C | 183–209 | 24 | 21 | 6 | 26 × 33 | 82 |
| 5 | C to D | 40–88 | 39 | 32 | 6 | 48 × 44 | 129 |
| 6 | C to D | 92–148 | 25 | 32 | 6 | 56 × 44 | 115 |
| 7 | C to D | 152–211 | 39 | 32 | 6 | 59 × 44 | 129 |
| 8 | D to L | 48–68 | 20 | 15 | 6 | 20 × 27 | 125 |
| 9 | D to R | 186–206 | 20 | 15 | 6 | 20 × 27 | 125 |

**Assembly order.** On flat, face-up pictures attach the nine gold ends. Park the rear legs separately. Set the folded feet of L and R on their pads with the wheel backs visible. Add D and press 8 and 9 on the loose wheels. Add C and press the rack, cushion and hood on D. All three moving spans are 32 mm. The cushion hinge is 14 mm lower than the flanking red hinges. Place V over C with 3 and 4. Place S over V with 1 and 2. Set the two K legs at x = 39–59 and 195–215. The K joint centers are at x = 49 and 205. Do not use the garden K positions.

**Worked example.** Strip 7 is the hood on this card. Its cut rectangle is 59 mm wide and 44 mm long. Mark folds at 6 and 38 mm from the A end. The 32 mm center exactly matches 87 − 55. The printed face at h = 33–39 on C holds A. The blank side at h = 39–45 on D receives B. The press point lies at x = 181.5 and at 87 + 39 + 3 = 129 mm from the spine. The illustrated guide measures from C instead, so it shows 129 − 55 = 74 mm. A maker can use either reference with the same result.

## 7. Make the two rear joints last

A K leg is 20 × 60 mm. It has an 8 mm foot, 45 mm between the creases and a 7 mm top. The two K feet are on the rear leaf at 12–20 mm from the spine. With both pages fully open, the stacked pictures are white backs up on the front leaf. K lies flat on the rear leaf with the printed strip toward the page and its blank back up.

1. Fold FOOT onto the color side and glue only its white back. Put the crease at the edge of the K pad nearest the spine. Point the leg away from the spine with TOP at its far end. Repeat at the other K pad. Let both feet dry.
2. With no glue on TOP, bring the rear page down over the stack. Match all outer edges. Reopen without pulling on the pictures. The two TOP rectangles must touch solid paper on the back of the lowest-offset panels. Their target extends from 12 + 45 to 12 + 52, or 57–64 mm from the spine.
3. Glue the white backs of the two TOP ends only. Close in one smooth movement. Hold the pages aligned and press each end through the cover at about 60.5 mm from the fold. Wait for the adhesive to set fully, following its label.
4. Keep the front leaf on the table. Slowly raise the back leaf through a small angle. Pause again around 90 degrees. Watch for both legs and every layer rising in sequence. Continue to 180 only if free. The pictures lean slightly rearward when fully open. Close by raising the back leaf toward you. Never flatten a resistant joint by force.

## 8. Derive the motion before animating

Treat the pages and panels as zero-thickness sheets on parallel hinges along x. Work first in the two-dimensional cross section perpendicular to the spine. Let θ be the interior book angle. Use radians in the trigonometric functions. Define s = sin(θ / 2) and c = cos(θ / 2).

- Front base direction e = (s, c). Rear base direction f = (−s, c).
- Front support foot at 12 e. Rear support foot at 12 f. Each arm reaches 45 mm from its crease to the common joint. Reflection symmetry places the joint on the bisector.
- Choose the upward solution. The unit vector along the picture is n = (−12s / 45, √(1 − (12s / 45)²)). The point on panel k at height h is P(k,h) = b[k] e + h n. x stays fixed.
- P(first,45) has first coordinate zero and is 45 mm from either driving foot. Each secondary strip joins equal heights. P(receiver,h) − P(donor,h) = (b[receiver] − b[donor]) e. Thus its free span stays constant throughout opening.
- At 0 degrees, e and n point together. The folded position is b+h. At 180 degrees, n is approximately (−0.26667, 0.96379). The K joint is about 43.37 mm above the page. The pictures lean about 15.47 degrees away from the viewer.
- The renderer rotates the whole construction to put the front leaf on the table. For section coordinates (y,z), the scene uses ((x−127)/100, −(s y+c z)/100, (s z−c y)/100). Changing the camera does not drive the parts.

The bound b+H follows from adding the lengths of two unit-vector multiples. The largest panel bound is 161 mm for Rosewater L and 163 mm for Moonrise S. Against 184 mm of page this leaves 23 and 21 mm respectively. This protects the edge in the ideal folded model. It does not prove that a thick stack closes without friction. Small offsets in the renderer keep paper surfaces visually separate. They are not crease allowances.

## 9. Derive a new scene safely

1. Start with a copy of the nearest mechanism. Write down the requested moving features before changing a silhouette. Give every independent standing picture at least one foot and a directed path from a driven panel.
2. Record b, x intervals, height, hole boundaries, link widths and both end depths. Keep the spine and K geometry unchanged for the first revision. A different K distance or length requires changing both base pages, legs, standing faces, solver, proof calculations, maps and instructions.
3. For each A pad require a solid rectangle across its full width from h−t to h. For B require solid stock from h to h+t, including where the strip extends beyond the donor in the flat view. Test a rendered hole mask. A center point inside the drawing says nothing about the corners.
4. If the design needs a wider deck, expand both rails first and test clearance against their neighbors at the same offset. If it needs a deeper hood, move the receiver and every row it carries, then recalculate all affected strips, feet and press locations. Check that each b+H remains less than the front page depth.
5. Put the demanding detail in artwork, shallow outside contours and a few broad spanning surfaces. Keep separate hair strands, spokes and individual flower centers printed. Label all extra parts before cutting. Never ask for a craft knife to make a scissors-only design possible.
6. Update the patterns, fold marks, moving model, proof tables, guide, snapshots, checks and video together. Check both easy and full versions. A decoration glued on at the end can jam a mechanism which worked without it.
7. Keep a record of defects with the observed failure and a test that would fail on the old version. Ask only for missing physical evidence that a digital model cannot supply. See [the physical test protocol](CHECKS.md).
