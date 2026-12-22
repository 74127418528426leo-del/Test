"""Assembly guide and part index for the Azure Meridian cutting kit."""
from printkit import *
import csv
s=Sheet('Guide')
def heading(k,title,sub):
 s.page('Assembly guide / '+k);s.txt(15,185,title,7,'Display')
 s.txt(15,175,sub,3,'Sans',TEAL)
def lines(y,arr):
 for t in arr:
  if t.startswith('## '):
   y-=3;s.txt(15,y,t[3:],3.7,'Bold',TEAL);y-=6
  elif t.startswith('> '):
   s.txt(19,y,t[2:],2.8,'Mono',INK);y-=5
  elif not t:y-=3
  else:s.txt(15,y,t,3.05,'Sans');y-=5
 return y
heading('01','A ship that folds','A full-scale paper engineering kit  /  millimetres')
lines(160,[
 'Azure Meridian is a two-leaf, four-bar pop-up with a shaped hull, stepped decks,',
 'removable end panels, 4,160 folding balcony bays and 24 orange lifeboat panels.',
 'The three pieces in each bay form a floor, an outer rail and a canopy.',
 '',
 '## Size and materials',
 '> Each leaf  1800 x 530 mm     Open footprint  1800 x 1060 mm',
 '> Open wall height  about 410 mm     Paper thickness in preview  0.15 mm',
 'Use thin printable cardstock for moving pieces and flexible bookbinding tape for hinges.',
 'Mount the two base leaves on flat backing. Test your printer with the 25.4 mm ruler.',
 'Use a cutting mat and a suitable craft knife. Score folds lightly before cutting.',
 '',
 '## Printing',
 'Print landscape US Letter at 100% / Actual Size. Disable Fit to Page and borderless scaling.',
 'Print single-sided. The files are full-size tiled sheets. Retain each ID before cutting.',
 'Gold rectangles on the base mark feet. The cut line is solid and folds are dashed.',
 '',
 '## Read before assembly',
 'This is a digitally checked design. A physical full-size assembly has not been tested.',
 'The bow and stern end panels are fitted by hand at full opening and removed to close.',
 'Print Pilot.pdf for a small test section first. Paper thickness and glue can change the motion.'
]);s.next()
heading('02','Set the base','Coordinate x runs from bow to stern. Coordinate b runs out from the spine.')
lines(160,[
 '## Assemble both leaves',
 'Base.pdf contains 32 front tiles followed by 32 rear tiles. Each set is 8 columns by',
 '4 rows. Tile origins are printed above the artwork. Trim artwork to its rectangular edge.',
 'Butt-join matching edges on a flat surface and tape on the back. Keep the printed face up.',
 'For the front, increasing b runs down the sheet. For the rear it runs up the sheet.',
 'Join both leaves along b = 0 with a flexible tape hinge. Keep it straight and freely moving.',
 '',
 '## Locate the walls',
 'Wall IDs use W lane - x tile - height tile - fragment. Tile sizes before clipping are',
 '120 mm along x and 100 mm along h. The lane number maps to b in the table below.',
 'Join wall tiles on the blank side, matching their cut edges and the coordinate index.',
 'Tiles with feet are at h = 0. Fold the feet onto the gold pads on the front leaf.',
 'The printed face points outward on the port and starboard sides. Far-side tiles are',
 'mirrored on the sheet so that their printed faces point outward when assembled.',
 'Fold feet toward +b. For b < 102 glue the printed foot face down. For b >= 102 use the blank face.',
]); 
for i,b in enumerate(B):
 x=16+(i%7)*36;y=87-(i//7)*9
 s.txt(x,y,f'W{i:02d}  b={b}',2.7,'Mono',TEAL)
lines(63,[
 'For exact foot locations and tile bounds, use Parts.csv. Tape only the blank side at seams.',
 'Keep the wall at b aligned to its marked base pads. The spine is b = 0.',
 'The walls lean slightly toward the spine at full opening by design.'
]);s.next()
heading('03','Build a folding bay','Make and test one bay before repeating the assembly.')
# Cross section, at the fully open pose. The drawing is schematic.
x0=47;y0=99;scale1=4.0
s.line(x0,95,x0,157,INK,.7);s.line(x0+24,99,x0+24,143,INK,.7)
s.rect(x0,y0,24,1.3,'#d1b995',INK)
s.rect(x0,y0+44,24,1.3,PALE,INK)
s.txt(15,155,'Wall',3,'Bold');s.line(29,153,x0,151,TEAL)
s.txt(80,145,'C  canopy',3,'Bold');s.line(78,144,72,144,TEAL)
s.txt(80,125,'R  rail',3,'Bold');s.line(78,124,71,124,TEAL)
s.txt(80,101,'F  floor',3,'Bold');s.line(78,101,72,101,TEAL)
s.line(x0,92,x0+24,92,TEAL);s.txt(x0,87,'6 mm',2.5,'Mono',TEAL)
s.line(40,99,40,143,TEAL);s.txt(20,120,'11 mm',2.6,'Mono',TEAL)
lines(76,[
 'F and C are 12 mm deep before folding. The middle 6 mm is the floor or canopy.',
 'Score the two dashed lines. Each 3 mm tab joins a wall or the rail.',
 'R is 11 mm high. Match the same four-digit ID on F, R and C.',
 '',
 '## Glue at the fully open angle',
 'F  Fold the W tab down onto the wall below h. Fold the other tab up inside the rail.',
 'C  Fold the W tab up onto the wall above h + 11. Fold the other tab down inside R.',
 'Keep the printed floor and canopy faces upward and the printed rail face outward.',
 'On the opposite side, mirror the direction of projection. Bay span is 6 mm on both sides.',
 'On F the upper tab is W. On C the upper tab is R. The ID tab is at the opposite end.'
]);s.next()
heading('04','Join the ship','Work from the spine outward and leave the end panels off during motion tests.')
lines(160,[
 '## Connect the moving structure',
 'Open the base flat to 180 degrees. Support each wall while gluing its feet to the front.',
 'Decks join neighboring walls. Match each D ID to its b, c and h values in Parts.csv.',
 'Fold both 3 mm deck tabs down against the walls. Keep the printed side of the deck up.',
 'For h = 360 and h = 40 the sheets include the upper-deck artwork.',
 '',
 '## Install the drives',
 'Each Z strip has a 28 mm arm and two 3 mm tabs. Attach R to the rear leaf at b = 2',
 'and W to the root wall at b = 2, h = 28. Use the x positions in Parts.csv.',
 'Both ends must hinge freely. The arm sets the wall angle as the rear leaf moves.',
 'Use a temporary spacer or hold the wall while the hinges set. Open and close slowly.',
 '',
 '## Add the bays',
 'Galleries.pdf groups 65 bays per sheet. Follow the IDs and the wall coordinates in Parts.csv.',
 'Install the 24 L units from Boats.pdf in the same way. These have orange rail artwork.',
 'Work in small groups and let glue dry before testing. Avoid glue on the moving creases.',
 'Check that the rails stay parallel to the wall and all bays fold inward without binding.'
]);s.next()
heading('05','Fit the end panels','These panels are removable so the ship can close.')
lines(160,[
 '## At full opening only',
 'Caps.pdf contains 320 developed panels. Each has an E ID and B or S for bow or stern.',
 'Find its two wall lanes and height interval in Parts.csv. The listed corner coordinates',
 'are in the fully open frame. Use low-tack tape on the back along the two wall edges.',
 'Fit hull panels first, then the stepped tiers, bridge and funnels. Do not bridge a gap',
 'with tension. Place each panel by its listed corners and check the seam before taping.',
 '',
 '## Close and reopen',
 'Remove every E panel before closing. Support the walls and move the rear leaf slowly.',
 'The animated preview opens with the end panels removed, then shows the installed panels.',
 'If a part catches, stop and inspect its tabs and neighboring pieces. Paper has thickness.',
 'Store the E panels flat in ID order. Refit them after the next full opening.',
 '',
 '## Contents',
 'Base 64 sheets    Walls 189    Decks 99    Galleries 64    Boats 3    Caps 6    Drives 1',
 'The guide and Parts.csv explain placement. Sheet counts refer to the separate PDFs.',
 'Printed artwork and the 3D preview use the same geometry. Printed windows do not count',
 'as cut parts. The comparison counts separate structural paper pieces.'
]);s.next()
heading('06','Geometry and checks','A mathematical model of the folding motion')
lines(160,[
 'The front leaf stays fixed. Let theta be the opening angle, in degrees.',
 'A wall point at (x, b, h) moves in the transverse plane with a unit vector (k, m).',
 '> s = sin(theta / 2)     c = cos(theta / 2)',
 '> ny = -(2 / 28) s        nz = sqrt(1 - ny^2)',
 '> k = s ny + c nz        m = s nz - c ny',
 '> y = b + h k            z = h m',
 '',
 'The rear leaf point b moves to (b cos(theta), b sin(theta)). A drive joins its b = 2',
 'point to the root wall at h = 28. The resulting drive length stays 28 mm.',
 'Deck and bay spans join points at equal h, so their lengths remain fixed in the model.',
 'The checks sample 181 angles and confirm the contact areas of the tabs and cut tiles.',
 '',
 '## Limits',
 'This ideal geometry treats sheets as zero-thickness surfaces for motion calculations.',
 'The preview adds a thin visible edge. It does not simulate glue, tape, collisions between',
 'stacked sheets, friction or paper bending. Physical construction still needs a test.',
 'The removable end panels are installed at 180 degrees and are excluded from motion.'
]);s.next()
heading('07','Piece count','Every listed piece corresponds to a cut shape in the kit.')
lines(160,[
 '>  12,480   Balcony pieces  (4,160 floors + rails + canopies)',
 '>     479   Wall tiles',
 '>     552   Deck panels',
 '>     320   Removable bow and stern panels',
 '>      72   Lifeboat pieces  (24 sets of 3)',
 '>      12   Drive strips',
 '>  13,915   Total, excluding the two base leaves, tape and glue',
 '',
 'The seven earlier cards contained 1,236 structural pieces combined. The balcony pieces',
 'alone are 10.10 times that count. Repeated bays are individual folding assemblies.',
 'This comparison measures the number of separate pieces, not the number of unique shapes.',
 '',
 'Parts.csv gives the assembly coordinates for each piece or three-piece unit.',
 'The source files generate the geometry, artwork, cutting sheets and 3D preview.',
 'Run validate.py to repeat the digital checks. See README.md for the build commands.'
]);s.next();s.close()
def index():
 with (OUT/'Parts.csv').open('w',newline='') as f:
  wr=csv.writer(f);wr.writerow(['type','id','b_mm','c_mm','h_mm','x_mm','width_mm','details'])
  for q in M['walls']:
   a,b,c,d=bbox(q['poly']);wr.writerow(['wall',q['id'],q['b'],'','',a,c-a,json.dumps({'height_range':[b,d],'foot':q['foot'],'polygon_x_h':q['poly']},separators=(',',':'))])
  for q in M['decks']:
   a,b,c,d=bbox(q['poly']);wr.writerow(['deck',q['id'],q['b'],q['c'],q['h'],a,c-a,json.dumps(q['poly'],separators=(',',':'))])
  for typ,key in [('bay F/R/C','galleries'),('boat F/R/C','boats')]:
   for q in M[key]:wr.writerow([typ,q['id'],q['b'],'',q['h'],q['x'],q['w'],json.dumps({'side':q['sign'],'tier':q['tier']+1,'level':q['level']+1},separators=(',',':'))])
  for q in M['drives']:wr.writerow(['drive',q['id'],2,2,28,q['x'],q['w'],'R rear; W root wall'])
  for q in M['caps']:wr.writerow(['removable end',q['id'],q['b'],q['c'],q['h0'],'','',json.dumps({'kind':q['kind'],'side':q['side'],'h1':q['h1'],'corners_x_y_z':q['points']},separators=(',',':'))])
index()

