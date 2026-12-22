"""Illustrated assembly and meaning guide for the driven tree."""
from printkit import *
c=canvas.Canvas(str(OUT/'Driven_Tree_Guide.pdf'),pagesize=landscape(letter))
c.setTitle('Crown of Life | driven tree guide')
def box(x,y,w,h,col='#e7ddc4'):
 c.setFillColor(col);c.roundRect(x*mm,(PH-y-h)*mm,w*mm,h*mm,3*mm,fill=1,stroke=0)
def page(n,title,sub):
 c.setFillColor('#f5f0df');c.rect(0,0,PW*mm,PH*mm,fill=1,stroke=0)
 txt(c,14,13,'CROWN OF LIFE',13,'Play');txt(c,265,13,'MAKER GUIDE  /  %02d'%n,9,align='right')
 c.setStrokeColor('#b49b63');line(c,14,17,265,17)
 txt(c,14,31,title,23,'Play');txt(c,14,39,sub,10)
 line(c,14,204,265,204);txt(c,14,210,'REVELATION 22:2  /  KJV',8);txt(c,265,210,str(n),8,align='right')
def para(x,y,lines,size=10,step=5.6):
 for j,t in enumerate(lines):txt(c,x,y+j*step,t,size)
def stroke(pts,col='#32665d',width=1.4):
 c.setStrokeColor(col);c.setLineWidth(width)
 for a,b in zip(pts,pts[1:]):line(c,*a,*b)
def dot(x,y,col='#b18b45'):
 c.setFillColor(col);c.circle(x*mm,(PH-y)*mm,1.3*mm,fill=1,stroke=0)
page(1,'The river and the tree','A single driven tree stands between the two banks of the city.')
box(14,48,251,63,'#203f43')
for j,t in enumerate(['In the midst of the street of it, and on either side of the river,',
 'was there the tree of life, which bare twelve manner of fruits,',
 'and yielded her fruit every month: and the leaves of the tree',
 'were for the healing of the nations.']):
 txt(c,139,60+10*j,t,16,'PlayI','#f5df9f','center')
txt(c,139,105,'REVELATION 22:2  /  KING JAMES VERSION',9,'Play','#f5df9f','center')
para(15,128,['The city recalls the New Jerusalem. The blue river follows the spine of the card.',
 'The crown rises as the leaves separate. Two hinged wings spread to either side of the river.',
 'Twelve colored fruit marks recall the recurring fruit. The leaves evoke healing for the nations.',
 'The design is an artistic interpretation. Revelation 22:1 places the river at God’s throne,',
 'and Revelation 21:12 describes twelve gates named for the tribes of Israel.',
 'See https://www.biblegateway.com/passage/?search=Revelation%2022%3A1-5&version=KJV'],11,6.2)
c.showPage()
page(2,'Prepare the pieces','Use a scrap test before cutting the complete city.')
box(14,49,119,140);box(141,49,124,140)
para(20,61,['Print all 20 sheets at 100% on',
 'landscape US Letter. Check the',
 '20 mm ruler before cutting.',
 '',
 'Use 120–160 gsm matte stock.',
 'Reinforce the base with flexible',
 'tape across tile seams and spine.',
 '',
 'Cut red outlines and openings.',
 'Score blue dashed lines only.',
 'Keep each part ID with its piece.',
 '',
 'Use small paper pivots or loose',
 'thread loops at the gold pin marks.'])
para(147,61,['Build the twelve city districts',
 'and their links first. See pages 6–8.',
 '',
 'Join the four base tiles. The two',
 'river edges meet at the spine.',
 'Open the base flat to 180°.',
 '',
 'The new tree uses six pieces.',
 'TREE-CROWN is the main face.',
 'Two wings hinge at its center.',
 'TREE-DRIVER pulls the crown.',
 'Two PIN-LINK pieces turn the wings.',
 '',
 'There are no hand-set tree layers.'])
c.showPage()
page(3,'Mount the crown','Keep the driver free to move at both creases.')
box(14,49,121,140)
stroke([(24,153),(121,153)],'#b18b45',2)
stroke([(58,153),(58,82)],'#32665d',2)
stroke([(37,153),(58,111)],'#315e75',2)
dot(37,153);dot(58,111);dot(58,153)
txt(c,24,165,'Rear leaf',9);txt(c,81,165,'Front leaf',9)
txt(c,63,80,'Crown',9);txt(c,22,105,'Driver',9)
txt(c,22,180,'Side view  /  schematic',9)
para(143,57,['1. Fold the two gold feet on CROWN.',
 '   Tape them to the front leaf pads',
 '   at 12 mm from the spine.',
 '',
 '2. Score both tabs on TREE-DRIVER.',
 '   Tape the lower tab to the rear',
 '   leaf pad. Its left edge is 32 mm',
 '   right of the base centerline.',
 '',
 '3. Tape the upper tab to the back',
 '   of CROWN at its gold rectangle.',
 '   The 55 mm free span stays loose.',
 '',
 '4. Open slowly. The crown should',
 '   rise as the leaves separate.',
 '   Stop if a tab binds.'])
c.showPage()
page(4,'Hinge and pin the wings','The wing links turn as the card opens and closes.')
box(14,49,121,140)
stroke([(30,115),(114,115)],'#32665d',2)
stroke([(72,75),(72,155)],'#315e75',2)
dot(72,115);dot(72,75);dot(72,155)
txt(c,79,76,'MINUS / rear',8);txt(c,79,153,'PLUS / front',8)
txt(c,21,169,'Top view  /  fully open',9)
txt(c,21,183,'Tape hinges run along the crown centerline.',9)
para(143,55,['1. Tape each straight wing edge',
 '   to the crown centerline at the',
 '   two gold marks. Use flexible tape',
 '   and leave the hinge line free.',
 '',
 '2. Fold PLUS toward the front.',
 '   Fold MINUS toward the rear.',
 '   Check that both lie flat when shut.',
 '',
 '3. Pin each link to its wing hole.',
 '   Pin the other end to its front',
 '   leaf dot. PLUS is 19 mm from the',
 '   spine and 13.07 mm left of center.',
 '   MINUS is 5 mm from the spine and',
 '   26.73 mm left of center.',
 '',
 '4. Use loose swivels with thin washers.',
 '   Allow the link to tilt and turn.'],10,5.4)
c.showPage()
page(5,'Test the motion','The model uses ideal hinges. Check a paper prototype before making the full city.')
box(14,49,121,140)
para(21,62,['Start with a scrap base and tree.',
 '',
 'Open to 45°, 90°, 135° and 180°.',
 'The wings should spread gradually.',
 '',
 'Close slowly in reverse.',
 'The wings should lie against CROWN.',
 'Keep the pins loose enough to turn.',
 '',
 'If a link rubs, add a thin washer.',
 'If it buckles, check the pin centers',
 'and the 55 mm main driver span.'],10,6)
para(143,57,['The digital check samples 721 angles.',
 'It checks link lengths and wing',
 'vertices against the two leaf planes.',
 '',
 'The wing links need pivots that can',
 'turn in more than one direction.',
 'A snug brad alone may bind.',
 'Try small eyelets with loose thread',
 'loops or flexible paper hinges.',
 '',
 'Paper thickness and friction can',
 'change the motion. Adjust on scrap',
 'before cutting the full city.',
 '',
 'Store the card flat only if the',
 'links and wings settle freely.'],10,5.6)
c.showPage()

page(6,'Join the base','The river edges meet at the flexible spine.')
box(14,49,121,140)
stroke([(24,68),(124,68),(124,164),(24,164),(24,68)],'#32665d',1.7)
stroke([(24,116),(124,116)],'#315e75',2)
stroke([(74,68),(74,164)],'#b18b45',1.5)
for x,y,t in [(47,88,'REAR 1'),(97,88,'REAR 2'),(47,146,'FRONT 1'),(97,146,'FRONT 2')]:
 txt(c,x,y,t,8,align='center')
txt(c,25,178,'Blue marks the spine.',9)
para(143,57,['1. Join front tiles 1 and 2 along',
 '   their short edges. Tape the back.',
 '',
 '2. Join rear tiles the same way.',
 '   Match the printed patterns.',
 '',
 '3. Bring the river edges together.',
 '   Tape the spine on the back.',
 '',
 '4. Open flat. The base measures',
 '   520 by 360 mm. Keep the spine',
 '   flexible and free of stiff glue.'])
c.showPage()
page(7,'Build the city','Assemble one gate district as a trial before repeating it.')
box(14,49,121,140)
stroke([(23,156),(125,156)],'#b18b45',2)
for i in range(6):
 x=34+15*i;top=109 if i==5 else 129
 stroke([(x-4,156),(x,156),(x-6,top)],'#32665d',2)
stroke([(28,129),(103,129),(109,109)],'#315e75',2)
txt(c,22,175,'Side view  /  six wall rows',9)
para(143,57,['1. Fold the feet on W1 through W6.',
 '   Tape or glue them to the gold pads.',
 '   Wall edges sit 12, 29, 46, 63, 80',
 '   and 97 mm from the spine.',
 '',
 '2. Fold the top tabs of W1–W5.',
 '   Set the DECK across them and',
 '   fold its end onto W6.',
 '',
 '3. Fit each DRIVER to the opposite',
 '   leaf and W1 ear. Fold each PLEAT',
 '   into four panels and attach its ends.',
 '',
 '4. Fit SKY links between decks.',
 '   Keep the free spans unglued.',
 '   Repeat for all twelve districts.'])
c.showPage()
page(8,'Check the full card','Dry-fit the moving links before fixing the last joints.')
box(14,49,121,140)
para(21,63,['City motion',
 '',
 'The gate walls follow the leaves.',
 'The driver spans and pleats turn.',
 '',
 'Tree motion',
 '',
 'The crown rises with the main driver.',
 'The wings rotate on their hinges.',
 'The two pinned links stay installed.',
 '',
 'Try the tree on a scrap base first.'],10,6)
para(143,57,['1. Let the city joints dry with',
 '   the base open.',
 '',
 '2. Add the driven tree as shown',
 '   on pages 3–4.',
 '',
 '3. Open and close slowly. If the',
 '   wings catch, check hinge alignment',
 '   and loosen the swivels.',
 '',
 '4. Stop if a link buckles. Check',
 '   the marked pin centers and',
 '   the free length of each link.',
 '',
 'Never force the card closed.',
 'A complete physical test is pending.'])
c.showPage()
c.save()
