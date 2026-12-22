# Engineering and assembly notes

## Coordinates

The spine is the x axis. Each leaf has its own b axis pointing away from the spine. Height h is measured normal to that leaf. The two leaves are 710 mm deep. Each of 15 columns is 112 mm wide. Each leaf has nine plot rows, two elevated rail rows and 15 root piers. The cut sheets use US Letter at 100% scale.

The wall faces lie at b = lo and hi. Their feet fold toward increasing b. Roofs span the two faces, and links join the exposed walls at h = 6. Each root connects to a drive on the opposite leaf. There are 30 drives, one per column per leaf. The strip is 28 mm between folds.

## Motion

For opening angle theta, let s = sin(theta/2), c = cos(theta/2), ny = -(2/28)s and nz = sqrt(1 - ny²). The wall displacement is k = s ny + c nz and its height scale is m = s nz - c ny. A point on leaf 1 is (x, b + hk, hm). Reflect that point across the opening bisector for leaf 2, using (y cos(theta) + z sin(theta), y sin(theta) - z cos(theta)) for the last two coordinates. The drive joins the opposite leaf at b = 2, h = 0 to the root at b = 2, h = 28. Its length is 28 mm throughout the ideal motion.

The quantity b - h/14 is nonnegative for all structural wall envelopes. The roots meet at their upper edge at full opening. The clearance check uses this ideal separation and does not include stock thickness. At closure, panels overlap in the zero-thickness model and physical stacking requires space.

## Connection order

1. Print and measure the scale bar. Make the pilot and allow it to dry.
2. Assemble both backing leaves from their indexed tiles and tape the spine.
3. Cut wall faces, score the feet, and dry-fit each a/b pair. Glue feet onto the base marks.
4. Fold roof tabs down, except the rail underside tabs marked up in the index. Join the wall pairs.
5. Fit links between adjacent structures at h = 6. Fit the drives from the opposite leaf to the root at h = 28. Test one column before building the rest.
6. Fold F and C shelves. W tabs attach to the wall and R tabs to the rail. F and C face each other across 4.6 mm. Check the inward flag for arena bays.
7. At 180°, tape the E panels to the exposed edges. Fit the bridge decks and rails at the five indicated plot pairs. Build the four wheel frames and axles, and tape each wheel to frame A. Remove all hand-fitted pieces before folding.

## What can fail

The 1.6 mm tabs are small. Measure the print scale and test paper stiffness on the pilot. Glue on the spine, reversed feet, thick stock and inaccurate cuts can bind the motion. Release and realign the affected joint before trying again. Keep a record of paper weight, hinge thickness and any changes.

## Verification

The digital tests check tab contact rectangles against the silhouette, drive length at 181 angles for each root, unique bay IDs, the ideal opposite-leaf envelope and rasterization of every cut page. The shader test compiles and links the viewer shaders with EGL ES 3 and checks JavaScript syntax. The actual browser interface was not tested because a Chromium executable was unavailable. The videos use the same geometry with ideal hinges and manually fitted panels. No physical assembly or full closure test has been performed.

