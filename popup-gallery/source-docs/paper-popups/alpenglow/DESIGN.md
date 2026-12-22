# Aurora Alpine GT construction notes

## Source and precedent

This design uses the tested ideal linkage from [Moonrise](../riviera/README.md). The artwork, roof and station outlines, road, graphic surfaces and guides are new. The offsets and contact areas were kept to reduce risk. Read [the parent engineering notes](../docs/ENGINEERING.md) for the full section equations and the method for paper assembly.

All lengths are millimetres. The front leaf is 254 × 184. Measure x from its left edge and b from the spine toward the viewer. Height h starts at the foot crease of a standing picture. Each foot extends 8 mm below that crease. When a picture is laid face down, its top points toward the viewer and its left edge stays left.

| Part | b | Foot x intervals | Height bound |
| --- | ---: | --- | ---: |
| S, sky | 12 | 20–81 and 173–234 | 151 |
| V, station | 34 | 20–81 and 173–234 | 122 |
| C, far body | 55 | 45–71 and 183–209 | 73 |
| D, near body | 87 | 45–71 and 183–209 | 54 |
| L, left wheel | 102 | 46–70 | 42 |
| R, right wheel | 102 | 184–208 | 42 |

Each link has a 6 mm A tab and a 6 mm B tab. A covers the colored patch on its donor with print touching print. B attaches by its blank side to the receiver's blank back. The middle is never glued. The table gives the crease height on both pieces and the distance of the B tab center from the spine when flat.

| Link | Donor to receiver | x | h | Free span | Cut width × length | Press from spine |
| --- | --- | --- | ---: | ---: | --- | ---: |
| 1 | S to V | 28–60 | 42 | 22 | 32 × 34 | 79 |
| 2 | S to V | 194–226 | 42 | 22 | 32 × 34 | 79 |
| 3 | V to C | 45–71 | 24 | 21 | 26 × 33 | 82 |
| 4 | V to C | 183–209 | 24 | 21 | 26 × 33 | 82 |
| 5 | C to D | 40–88 | 39 | 32 | 48 × 44 | 129 |
| 6 | C to D | 92–148 | 25 | 32 | 56 × 44 | 115 |
| 7 | C to D | 152–211 | 39 | 32 | 59 × 44 | 129 |
| 8 | D to L | 48–68 | 20 | 15 | 20 × 27 | 125 |
| 9 | D to R | 186–206 | 20 | 15 | 20 × 27 | 125 |

The center deck is 14 mm lower than its flanking hinges. Links 5 and 7 make the two outer decks. The separate wheel faces sit 15 mm ahead of D. Their spokes are printed and their centers stay fixed. The two K legs have 8 mm feet, 45 mm free arms and 7 mm tops. Place their feet at x 39–59 and 195–215, 12 mm behind the spine. Close the book to attach the tops behind S. Press at 60.5 mm from the spine.

## Why it opens

For book angle theta, set s = sin(theta/2), c = cos(theta/2), front direction e = (s,c) and rear direction f = (-s,c). In the section perpendicular to the spine, the picture direction is n = (-12s/45, sqrt(1-(12s/45)^2)). A point is P(b,h) = b e + h n. The K joint P(12,45) lies 45 mm from either foot. Equal-height link endpoints differ by (b_receiver-b_donor)e, keeping the free span constant. At 180 degrees the pictures lean slightly backward. At zero the ideal sheets lie flat. The largest b + height is 163 mm, leaving 21 mm to the edge of the front leaf. Paper thickness and glue are outside this calculation.

## Example and failure checks

For link 7 the first fold is 6 mm from the cut edge and the second is 38 mm from that edge. The A tab occupies h 33–39 on C. The B tab lands on h 39–45 on D. Its center is at x 181.5 and b 87 + 39 + 3 = 129. Press 74 mm from the C crease. Cutting a 32 mm rectangle would remove both glue tabs.

Run `python alpenglow/verify.py` from the project root after generating the textures. The script checks the actual alpha masks at the tab edges, the foot areas, reach, connected motion and 181 angles. It rejects a short link, missing wheel link, misplaced tab and oversized panel. It also checks page dimensions, text bounds and scale bars. The proof is geometric. Printing scale, hinge friction, glue strength and repeated physical closure remain untested.

## Rebuild

From `paper-popups` install the pinned requirements and run the following in a working copy. Keep `fonts`, `rosewater/garden.py` and `tools/check_cards.py` in place.

```sh
python -m pip install -r requirements.txt
(cd alpenglow && python alpenglow.py && python guide.py && python verify.py)
python alpenglow/rehearse.py
```

The rehearsal rebuilds in temporary storage and compares all 27 PDF pages at 72 dpi and the JSON model. The guide uses the archived JPEGs in `book/`. To replace those images, render the matching texture plates first. Run from `alpenglow` in a fresh working copy.

```sh
mkdir -p out book
blender -b -t 8 --python-exit-code 1 -P render.py -- 22 1500 1000 hero full dashboard wheel leg side first bay
for s in hero full dashboard wheel leg side first bay; do
  convert "out/$s.png" -quality 87 "book/$s.jpg"
done
cp book/hero.jpg Aurora_Preview.jpg
python guide.py
blender -b -t 8 --python-exit-code 1 -P render.py -- 5 1080 720 movie
python timeline.py
```

The render needs Blender with Cycles. The movie also needs ImageMagick and FFmpeg with libx264. The renderer uses the print artwork with transparent outer contours. Sampling and encoder versions can change the image bytes. The video demonstrates the simulated fold and includes detail views. Check that the print outlines, wheel faces, three crosspieces and two rear supports agree with the guide.

## Physical trial

Print at actual size and measure all six scale bars. Try copy paper first. Check the A ends before mounting. During the dry stack, hold the two feet on their creases and make sure each B end is fully on the next white back. Press the feet first and the B ends second. Let each layer dry. Close the K tops by folding the book, then wait for the glue to set. Open gently through 15, 45, 90, 135 and 180 degrees, stopping at the first catch. Record the paper weight, glue, angle and joint. Check three slow cycles and photograph the front, side and rear. These physical tests remain pending.

