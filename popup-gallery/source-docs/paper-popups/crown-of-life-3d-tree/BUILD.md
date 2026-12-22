# Sculpted tree build notes

## Prepare the card

Print all 24 pattern sheets at 100% on landscape US Letter. Check the 20 mm bar. Use 120–160 gsm matte cardstock for moving parts and reinforce the base. Optional reverse ink is mirrored for short-edge duplex. Test registration first. Cut internal openings before outlines. Score the blue lines and mark each part ID before separating it.

Join the four base tiles with flexible tape. Open the base flat. Assemble the twelve districts, drivers, pleats and skywalks as shown in the illustrated guide. The district pieces retain their geometry. The base is 40 mm wider to give the tree room through the opening arc.

## Tree layers

The root positions on the spine are 34, 42 and 50 mm left of the base center for TREE, TREE-MIDDLE and TREE-BACK respectively. The matching gold rays run 25° from the spine on each leaf. Each sheet has a central ridge and two short glue feet. Glue BACK first, then MIDDLE, then TREE. Keep the ridge and all foot creases free of glue.

Each canopy uses two planar faces folded along the ridge. The source computes their positions from the two leaf rays and the fixed 65° angle in the flat net. The three roots and scaled sheets create depth. A layer is driven by the book opening.

## Boughs and fruit

Use the three placement maps. B01–B06 go on TREE, B07–B16 on MIDDLE and B17–B24 on BACK. The arrow gives the bough direction. Fold the gold foot flat against the marked patch. Raise the left face about 35° from TREE and fold the right face about 40° away from the left face. Use shallow 8° and 10° folds on the inner layers. Use removable paper tape on the foot after the card is fully open.

Fold each FRUIT net on its radial creases. Bring the first and fourth faces together and glue the seam tab inside. Fold the four base tabs outward and use removable paper tape to mount them onto the matching square on TREE after opening. The pyramid has an 8 mm square base and a 4 mm height. The cut net includes the seam and base tabs. Each fruit is a raised paper piece.

## Slotted sculpture

Cut SCULPTURE-FRONT and SCULPTURE-CROSS including their 0.8 mm slots. Slide the bottom slot of CROSS down over the top slot of FRONT until the slot ends meet. Fold the three feet onto the base. With the card fully open, center the cross on the base centerline and 30 mm toward the front from the spine. Tape the feet with removable paper tape. Remove and separate the profiles before closing. Test slot fit on scrap first and widen to match the actual stock if necessary.

## First opening and closure

Dry the joints with the card open. Support the leaves and move them slowly. Check the three ridges and the space between layers. The slotted sculpture, boughs and fruit are hand-fitted removable details. Remove them before moving the card toward closed, then store them in a pouch. The three canopy folds open with the card. Stop if anything catches.

## Checks and limits

Run `python3 validate.py` for net bounds, outline crossings, hole containment and overlap, tree attachment footprints, link lengths and patch joins. Run `python3 check_sculpture.py` for ideal face crossings between the fitted profiles and the other tree pieces at 180°. This check excludes tabs, coplanar contact and paper thickness. The link checks sample 361 opening angles for link lengths and seven for patch joins. They do not prove collision-free closure or material strength. The complete physical assembly remains untested. Rebuild all outputs with `bash rebuild.sh`. The model and print nets share source geometry in `parts.py` and `model.py`.

