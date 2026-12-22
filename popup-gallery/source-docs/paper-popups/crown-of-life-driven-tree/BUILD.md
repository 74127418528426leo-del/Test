# Driven tree construction

## Geometry

The coordinate system places X along the spine, Y toward the front leaf and Z above the leaf. The opening angle runs from zero to 180 degrees. The crown hinges at Y = 12 mm. Its main 55 mm driver connects to the opposite leaf at X = 32 mm, 12 mm from the spine. The driver has 5 mm tabs at each end. Its free span is 55 mm.

Let theta be the opening angle, e the front leaf direction, and N its normal. Set s = sin(theta/2), c = cos(theta/2), n = -12 s / 55, and z = sqrt(1 - n²). Then k = s n + c z and m = s z - c n. The crown direction is W = k e + m N. The perpendicular direction in the leaf section is V = m e - k N. The main driver maintains its length because its endpoints are 12 e + 55 W and 12 times the opposite leaf direction.

The wings hinge along the crown centerline. Each wing rotates from its signed X direction toward its signed V direction. A pin at height 35 mm and 15 mm from the hinge connects to a point on the front leaf. The PLUS anchor is X = -13.0656 mm, Y = 19 mm. The MINUS anchor is X = -26.7283 mm, Y = 5 mm. The link center distances are 39.6444 mm and 43.6068 mm respectively. The actual strips include 2 mm beyond each pin center.

The linkage equations in `driven_tree.py` choose continuous branches from zero to 90 degrees for both wings. The model represents the pins as ideal swivels. Flexible thread loops or small eyelets with loose joints are needed to accommodate tilt as well as rotation. Test the joints with scrap cardstock. The digital check does not certify that physical joints or the full card will close.

## Assembly order

1. Join the four base tiles and tape the spine. Build the city districts, drivers, pleats and skywalks.
2. Tape CROWN feet to the front pads at 12 mm from the spine. Fold the main driver tabs. Tape its bottom tab to the rear pad and its upper tab to the rectangle on the back of CROWN.
3. With the card nearly closed, align each wing’s straight edge to the crown centerline. Use flexible tape at the two marked hinge locations. PLUS folds onto the front face and MINUS onto the reverse face.
4. Fit the two links to their wing holes and front leaf marks with loose swivels. Keep their pin centers aligned. Use thin washers if needed.
5. Open slowly through 45, 90, 135 and 180 degrees. Reverse the motion. Stop if any piece catches.

## Checks

Run `python3 validate.py`. The script samples 721 opening angles for the tree, verifies fixed link lengths, checks wing vertices against the leaf planes and checks the cut outlines. It also checks the retained city driver and pleat lengths. It cannot establish friction, joint strength or complete collision clearance with real paper.

