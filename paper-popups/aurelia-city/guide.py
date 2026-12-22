"""Illustrated maker's guide. Diagrams use the dimensions in design.py."""
from printkit import *
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.colors import HexColor
from fair import wheels
from math import sin,cos,pi
W,H=279.4,215.9
s=Sheet('Aurelia_Guide');c=s.c
def page(n,k,title):
 s.page(k)
 s.txt(12,184,title,7,'Display')
 s.txt(12,191,'MAKER’S GUIDE  /  '+str(n).zfill(2),2.6,'Mono',TEAL)
def text(x,y,w,t,size=3.5):
 sty=ParagraphStyle('body',fontName='Sans',fontSize=size*mm,leading=(size+1.5)*mm,textColor=HexColor(INK),spaceAfter=0)
 p=Paragraph(t,sty);_,hh=p.wrap(w*mm,500*mm);p.drawOn(c,x*mm,y*mm-hh)
 return y-hh/mm
def section(x,y,w,title,body):
 s.txt(x,y,title,4,'Bold',TEAL);return text(x,y-3,w,body)
def arrow(x,y,u,v):
 import math
 s.line(x,y,u,v,TEAL,.6);a=math.atan2(v-y,u-x)
 for d in (-.55,.55):s.line(u,v,u-3*cos(a+d),v-3*sin(a+d),TEAL,.5)
def end():s.next()
page(1,'Overview','City of Two Shores')
s.img(ImageReader(str(ROOT/'frames/hero.png')),12,31,157,117.75)
section(177,157,89,'Aurelia','A two-leaf paper city with 270 plots, elevated rail, parks, markets, stations, museums, arenas and a harbor.')
section(177,116,89,'Read before cutting','The open footprint is 1,680 × 1,420 mm. This is a large tabletop sculpture. The city rises through linked paper hinges. End panels, bridges and wheels are fitted by hand at full opening.')
section(177,64,89,'Digital preview','The picture is a simulation of the cut geometry. A complete physical build and closure test have not been performed.')
end()
page(2,'Print preparation','Print at actual size')
section(12,163,121,'1  Check scale','Print one pilot page on US Letter. Select actual size or 100%, with no fit-to-page. Measure the 25.4 mm ruler on every sheet. If it differs, correct printer scaling before cutting.')
s.line(17,114,42.4,114,INK,.5);s.line(17,112,17,116);s.line(42.4,112,42.4,116);s.txt(47,112,'25.4 mm',2.8,'Mono')
section(12,97,121,'2  Gather materials','Use thin, stiff paper for moving parts, a rigid backing for each leaf, a cutting mat, sharp craft knife, ruler, tweezers, paper glue and low-tack tape. Test the paper and glue on the pilot first. Thick stock can prevent closure.')
section(148,163,118,'3  Print the sets','Print single-sided. The wall set is portrait and the other cut sets are landscape. Use the page orientation in the PDF. The six bay volumes contain the small F, R and C pieces.')
section(148,111,118,'4  Read the marks','Solid outlines are cuts. Dashed teal lines are folds. Gold rectangles on the base locate feet. Cut interior openings first on the wheel sheets. Keep IDs in labeled trays. The CSV indexes give every part’s location.')
s.line(149,52,176,52,INK,.3);s.txt(180,51,'cut',2.8,'Mono')
s.line(149,42,176,42,TEAL,.3,[1,.6]);s.txt(180,41,'fold',2.8,'Mono')
end()
page(3,'Base','Join the two leaves')
# Scale diagram of the tiled leaves, schematic.
x,y,w,h=16,36,117,59
for j in range(2):
 yy=y+j*h
 s.rect(x,yy,w,h,'#d6c7a5',INK)
 for i in range(1,7):s.line(x+i*w/7,yy,x+i*w/7,yy+h,TEAL,.2)
 for i in range(1,5):s.line(x,yy+i*h/5,x+w,yy+i*h/5,TEAL,.2)
 s.txt(x+4,yy+h-6,'Leaf '+str(2-j),2.8,'Bold')
s.line(x,y+h,x+w,y+h,INK,.65,[2,1]);s.txt(x+30,y+h+2,'spine',2.6,'Mono')
section(148,163,117,'Use 01_Base','Each leaf has 7 columns and 5 rows of 240 × 142 mm tiles. Lay them out using the x and b ranges printed above each tile. Align matching edges without scaling.')
section(148,111,117,'Back and hinge','Join tiles to a rigid backing on each leaf. Place the two b = 0 edges together and tape a flexible hinge along the back. Keep the spine free of glue. Open flat and check the x edges align.')
text(16,27,115,'Diagram shows tile order. The spine runs along the full 1,680 mm edge.',2.9)
end()
page(4,'Pilot','Build the small trial first')
section(12,162,124,'Cut 10_Pilot','Cut both base leaves, the four plot faces, four root faces, roofs, links and drives. Fold the tabs on the dashed lines. Tape the two base leaves together at their spine.')
section(12,110,124,'Place the walls','On each leaf, glue the two root faces to their marked feet at b = 2 and 10 mm. Glue the plot faces at b = 27 and 51 mm. The feet fold toward increasing b. Keep the faces parallel.')
section(148,162,118,'Add the moving strips','Join each wall pair with its roof. Fit the link from b = 10 to 27 at h = 6. Fold both end tabs down. Fit each 28 mm drive between the opposite leaf at b = 2 and the top of the root at h = 28.')
section(148,98,118,'Test the hinge','Let the glue dry open. Support the walls and close slowly. Stop if anything binds. The trial omits the city’s balconies and removable end panels. Repair a misplaced foot or drive before building the full city.')
# side-view at 180
s.line(18,42,125,42,INK,.45);s.line(34,42,31,72,TEAL,.8);s.line(55,42,52,72,TEAL,.8)
s.line(80,42,79,49,TEAL,.8);s.line(102,42,101,49,TEAL,.8)
s.line(31,72,52,72,GOLD,.8);s.line(79,49,101,49,GOLD,.8);s.line(52,49,79,49,GOLD,.8)
s.txt(18,32,'Root pair',2.5,'Mono');s.txt(77,32,'Plot pair',2.5,'Mono')
end()
page(5,'Walls','Place the city walls')
section(12,163,121,'Use 02_Walls','Work one x column at a time. Match each a / b pair by its ID. F identifies leaf 1 and R identifies leaf 2. P is a root and T is a rail section. The Assembly_index.csv lists b positions.')
section(12,110,121,'Fold the feet','Cut the silhouette and the outside of the feet. Score only the dashed lines. Fold feet toward increasing b and glue on the gold marks. The a face sits at the lower b value and b at the higher value.')
section(148,163,117,'Keep the pairs square','Dry-fit the roofs before gluing the feet. Both faces must remain parallel. Printed faces point outward. Use a temporary square or spacer matching the printed b difference while the glue sets.')
section(148,109,117,'Work in small sections','Leave access to the root, the links and the back of each wall. Let the feet set with the leaves flat. Do not glue neighboring silhouettes together.')
s.line(19,38,121,38,INK,.4);s.line(37,38,37,65,TEAL,.8);s.line(91,38,91,65,TEAL,.8)
s.line(37,65,91,65,GOLD,.8);s.line(37,38,47,38,GOLD,1);s.line(91,38,101,38,GOLD,1)
s.txt(29,28,'a / lower b',2.3,'Mono');s.txt(84,28,'b / higher b',2.3,'Mono')
end()
page(6,'Links and drives','Connect the moving structure')
section(12,163,121,'03_Roofs and 04_Links','Find Q and L IDs in Assembly_index.csv. Fold roof end tabs down onto the matching wall faces. The few rail underside panels marked up fold upward. Links span gaps between adjacent structures at h = 6 mm.')
section(12,105,121,'Glue sequence','First join each pair with its roofs. Then connect root to plot, plot to rail and onward along each column with the L strips. The link is 4.5 mm wide and sits at local x = 14.5 mm in each 112 mm column.')
section(148,163,117,'06_Drives','Each Z strip has 28 mm between folds. O goes on the opposite leaf at b = 2 mm. R goes on the near root wall at h = 26.4–28 mm. Match the strip to the root listed in the index.')
section(148,109,117,'Check motion early','Install one drive and test its column slowly. The arm must move freely. Keep glue away from the spine and hinge lines. Add the remaining drives after the trial column works.')
# drive conceptual cross section
s.line(17,34,71,34,INK,.4);s.line(71,34,125,34,INK,.4);s.line(76,34,74,65,TEAL,.8)
s.line(67,34,74,65,GOLD,.8);s.txt(18,26,'O / opposite leaf',2.2,'Mono');s.txt(79,68,'R / root',2.2,'Mono')
end()
page(7,'Balconies','Build the F · R · C bays')
section(12,163,121,'08_Bays volumes','The Bay_index.csv maps each B number to a plot, face, local x, width and height. Inward bays are marked 1. Work in batches and keep each set of three together.')
section(12,105,121,'Fold the two shelves','F is the floor and C is the canopy. Each has a W tab for the wall and an R tab for the rail. Fold the tabs in opposite directions so the shelf stays between wall and rail. Check the W and R marks before gluing.')
section(148,163,117,'Attach the rail','Glue the separate R panel to the R tabs of F and C. Attach the W tabs to the wall at h and h + 4.6 mm. The floor projects 3.5 mm from the wall. The rail is 4.6 mm tall.')
section(148,105,117,'Face and direction','For face 0 the bays normally project toward lower b. Face 1 projects toward higher b. Reverse those directions when inward is 1. Use tweezers and let each row set before adding the next.')
s.line(22,28,22,66,INK,.8);s.line(22,36,60,36,GOLD,.8);s.line(22,57,60,57,GOLD,.8);s.line(60,36,60,57,TEAL,.8)
s.txt(8,69,'wall',2.3,'Mono');s.txt(64,45,'R',2.5,'Mono');s.txt(34,30,'F',2.5,'Mono');s.txt(34,60,'C',2.5,'Mono')
end()
page(8,'Hand-fitted parts','Finish at full opening')
section(12,163,121,'05_End_panels','These E panels have no folding tabs. Open the city to 180° and support the walls. Use the index to match each panel to its x, b range and height. Tape the edges from inside. Remove the panels before closing.')
section(12,105,121,'07_Bridges','Fit each D deck across the channel at the listed plot pair. Fold its tabs down onto the first plot walls. Fold L and R rails along their long tabs and attach them to the deck. Remove the bridge before closing.')
section(148,163,117,'09_Fairgrounds','Cut the eight white windows from each wheel first. Cut the outer rim, two A frames and axle. Fold frame feet onto the plaza at the lower and higher b positions. Fold axle tabs down onto the frames.')
section(148,99,117,'Fit the wheels','Tape the wheel hub to frame A. The wheel is fixed in this design. The four fairgrounds are hand-fitted at 180°. Remove the wheels and frames before folding. Low-tack tape helps with repeated display.')
end()
page(9,'First opening','Open, inspect and close')
section(12,163,121,'First opening','Allow the glue to dry fully. With end panels, bridges and fairgrounds off, lift one leaf slowly while supporting the root. Pause at 30°, 60° and 90°. Check every link and drive before proceeding to 180°.')
section(12,101,121,'If a joint binds','Stop and return to the last free angle. Check for a glued hinge, reversed foot, misaligned wall or excess paper thickness. Release the affected tab carefully, realign against the index and let it dry.')
section(148,163,117,'Before closing','Remove all hand-fitted parts. Support the walls as you lower the leaf. Never press the city flat by force. The ideal motion assumes paper has no thickness, so the complete build may require a thicker spine or looser joints.')
section(148,101,117,'What was checked','The digital checks cover tab contact, part IDs, page rasterization, drive length and opposite-leaf envelopes. They do not establish glue strength, friction or reliable physical closure. Record any changes during your trial.')
end()
page(10,'Reference','Files and measurements')
section(12,163,121,'Cut sheets','01 Base · 02 Walls · 03 Roofs · 04 Links · 05 End panels · 06 Drives · 07 Bridges · 08 Bays in six volumes · 09 Fairgrounds · 10 Pilot.')
section(12,107,121,'Location indexes','Assembly_index.csv lists non-bay parts in millimetres. Bay_index.csv lists each three-piece bay group. X runs along the spine. b runs outward from the spine on each leaf. Height is measured from that leaf.')
section(148,163,117,'Structural count','720 walls, 4,214 roofs, 330 links, 4,942 removable end panels, 30 drives, 15 bridge pieces, 16 fairground pieces and 152,922 bay pieces. Total 163,189 separate structural pieces.')
section(148,105,117,'Count and limits','Each bay contains three separate pieces. Printed windows and roads are artwork. The count excludes backing, tape and glue. The city has 30 driven column roots and 50,974 repeated bay groups.')
end()
c.save()
