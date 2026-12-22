# Engineering and verification

## Dimensions and orientation

All dimensions are in millimetres. Each leaf is 260 × 170. The spine is the shared 260 mm edge. The front leaf is fixed in the model. The rear leaf rotates from 0° closed to 180° open. X runs left to right in the finished open card. Distances from the spine are measured outward on each leaf.

| Panel | Leaf | Width | Height | Foot distance b | Link height d | Link x from center |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| B Bethlehem | Rear | 236 | 115 | 28 | 95 | −116, 116 |
| H Holy Family | Front | 130 | 85 | 40 | 40 | −26, 26 |
| S Shepherds | Front | 46 | 60 | 55 | 33 | −94 |
| M Manger | Front | 46 | 33 | 69 | 18 | 94 |
| V Verse | Front | 220 | 24 | 112 | 10 | −68, 68 |

The printed gold feet extend 6 mm outward from each panel hinge. The B links approach the front of the backdrop at its outside edges. The other links approach the backs of their panels. Each link is 4 mm wide with a 5 mm glue tab at each end. Place the upper tab at height d and extend it upward by 5 mm.

The star has a 20° fold on each side of its center ridge. The columns and scroll ends use the same angle. Glue their outer tabs flat to the parent panel. The star center is 125.1 mm from B’s left edge and 20.4 mm from its top. The column centerlines are at 14 and 222 mm from B’s left edge, with tops 16 mm down. The scroll end centerlines are at 6 and 214 mm from V’s left edge, with tops 2 mm down.

## Link geometry

Let e be the radial direction of a panel’s leaf and n its inward normal. The other leaf points in direction cos(θ)e + sin(θ)n. Let b be the distance from the spine to the panel foot and d the distance from the foot to the upper link hinge. The opposite leaf anchor lies a from the spine.

```text
a = d b / (d + 2b)
L = d + b − a
A = b − a cos θ
D = a sin θ
C = (b − a) − (b a / d)(1 − cos θ)
α = acos(C / hypot(A,D)) − atan2(D,A)
W = cos α e + sin α n
```

The upper hinge is b e + d W. The lower hinge is a times the other leaf direction. Their distance is L. At full opening the panel is perpendicular to its leaf. At closure the ideal panel lies along its leaf. The program evaluates this relation at every rendered frame.

## Checks and limits

Run `python3 validate.py` after regenerating the PDFs. It checks link lengths at 721 angles, sampled panel and link crossings, solid stock under all upper glue tabs, net bounds, and a deliberately shortened link. When PyMuPDF is installed, it rasterizes all 13 PDF pages and checks their sizes. The crossing test samples the silhouettes and treats paper as zero-thickness rigid surfaces. It does not certify every possible contact or physical closure.

The video is a digital simulation with an orthographic camera orbit. The model shows a 0.28 mm paper edge for rendering, while hinge motion uses ideal zero-thickness surfaces. Real stacked layers can require a wider spine or flexible hinge tape. Test on inexpensive stock first. No physical test has been performed.

## Artwork and fonts

The four PNG artworks were generated for this design. The family silhouette was traced over the artwork. The shepherd and manger outlines were derived from their transparency masks and simplified for cutting. The scenic images include printed details, while the panels, links and folded reliefs supply physical depth.

Playfair Display is distributed under the SIL Open Font License. See `assets/OFL.txt`.

