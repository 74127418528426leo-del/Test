# Engineering and assembly notes

## Coordinates

All dimensions are millimetres. The spine is x = -127 to 127. On the front leaf, y runs from 0 to 120 toward the reader. On the rear leaf, local distance from the spine rotates with opening angle θ. At 0 degrees the leaves overlap. At 180 degrees the rear leaf extends toward negative y. Height z is measured above the front leaf. The two printed leaves are taped together along the spine.

## Parts and connections

| Part | Flat dimensions or hinge span | Connection |
| --- | --- | --- |
| V1 and V2 mountains | 54 mm rays, 60 mm ridge, 32° base rays and 55° net rays | Gold tabs on both leaves, roots at x = -122 and 68 |
| Three firs | 16 mm rays, 26/28/26 mm ridges, 20° base rays and 40° net rays | Gold tabs on both leaves, roots at x = -49, -30, -11 |
| B outer bridge | 70 mm wide, 46 mm walls, 26 mm deck | Feet at y = 28 and 54 on front leaf |
| K driver | 46 mm free span and two 6 mm feet | Rear leaf at 28 mm from spine to top of B front wall |
| b inner bridge | 46 mm wide, 20 mm walls, 14 mm deck | Feet at y = 34 and 48 on front leaf |
| L inner link | 6 mm free span and two 4 mm feet | Solid left piers of B and b at height 20 mm along the walls |
| A reed concertina | Four 10 mm panels and two 4 mm feet | Front leaf at y = 8 to B front wall at height 20 mm |
| R verse shelter | 36 and 30 mm slopes, two 6 mm feet | Front foot at y = 12, rear foot 18 mm from spine |
| S, G, T boat | 42 mm slider, two guides and a folding boat foot | Guides on front leaf; S slides freely beneath them |
| C and D drive | 8 mm crank and 30 mm rod between holes | Three loose paper fasteners beneath the front leaf |
| P and W | Four-sided 20 mm cairn and three flower panels | Cairn is removable. Flowers are raised and lowered by hand |

The guide gives the order of assembly. The foot labels are printed on the base pads. The V roots are the points where the two tab hinges meet. Do not cut dashed lines. Cut enclosed arch windows before trimming the wall outlines. Use a cutting mat and an appropriate tool for small holes.

## Motion

The outer walls share a unit direction (k, m) in the y-z section. For s = sin(θ/2), c = cos(θ/2), n = -28s/46 and z = sqrt(1 - n²), use k = sn + cz and m = sz - cn. A point h along a wall from its foot b is (b + hk, hm). The driver is 46 mm at every angle. The inner link connects equal-height points 6 mm apart. The deck carries the rear wall.

The reed strip connects (8, 0) to (28 + 20k, 20m). Its four equal panels alternate around the chord. If chord length is d, the offset is sqrt(100 - (d/4)²). The selected branch rises above the chord. The two roof slopes meet at the circle intersection with radii 36 and 30 mm. The symmetric V construction solves for a ridge direction that makes the same angle with both tab rays.

The boat drive uses a crank radius of 8 mm and a rod of 30 mm. With φ measured from the slot direction, the slider coordinate is y = 64 + 8 cos φ + sqrt(30² - 8² sin² φ). The nominal range from 80° to 20° is 94.336 to 101.393 mm, or 7.056 mm of travel. The slot has a little clearance for the fastener. Stop before forcing the ends. A small shaft around 2 mm fits the 2.3 mm holes. Adjust the holes for the actual fasteners.

## Verification and limits

Run python3 check.py after rebuilding. It checks face isometry at 361 opening angles, the driver and inner link lengths, the reed reach, and 301 crank positions. It also opens and rasterizes every PDF page. The check record includes a deliberately stretched face as a negative test.

These checks do not prove physical closure or freedom from collisions. The model assumes zero-thickness hinges. Glue, liner thickness, paper grain and fastener heads may change the result. The cut sheets include optional liners for exposed bridge and V-fold backs. The roof underside can be colored by hand. First test with thin paper and allow space at the taped spine. Lower the flowers, fold the boat flat and remove the cairn before closing. The fasteners need clearance below the front leaf.

