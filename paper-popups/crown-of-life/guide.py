"""Illustrated assembly guide for the issued 1:1 patterns."""
from printkit import *
c=canvas.Canvas(str(OUT/'Crown_of_Life_Assembly_Guide.pdf'),pagesize=landscape(letter))
c.setTitle('Crown of Life | assembly guide')
def page(n,title,kicker):
 c.setFillColor('#f5f0df');c.rect(0,0,PW*mm,PH*mm,fill=1,stroke=0)
 txt(c,14,13,'CROWN OF LIFE',13,'Play');txt(c,265,13,'MAKER’S GUIDE  /  %02d'%n,9,align='right')
 c.setStrokeColor('#b49b63');line(c,14,17,265,17)
 txt(c,14,31,title,23,'Play');txt(c,14,39,kicker,10)
 line(c,14,204,265,204);txt(c,14,210,'REVELATION 22:2  ·  KING JAMES VERSION',8);txt(c,265,210,str(n),8,align='right')
def para(x,y,lines,size=11,leading=5.6):
 for j,t in enumerate(lines):txt(c,x,y+j*leading,t,size)
def box(x,y,w,h,col='#e7ddc4'):
 c.setFillColor(col);c.roundRect(x*mm,(PH-y-h)*mm,w*mm,h*mm,3*mm,fill=1,stroke=0)
def stroke(points,col='#34585b',width=1):
 c.setStrokeColor(col);c.setLineWidth(width)
 for a,b in zip(points,points[1:]):line(c,*a,*b)
def label(x,y,t):txt(c,x,y,t,9)
def finish():c.showPage()
page(1,'Crown of Life','A two-leaf paper city inspired by the river and the Tree of Life.')
box(14,49,251,68,'#203f43')
for i,t in enumerate(['In the midst of the street of it, and on either side of the river,',
 'was there the tree of life, which bare twelve manner of fruits,',
 'and yielded her fruit every month: and the leaves of the tree',
 'were for the healing of the nations.']):
 txt(c,139,61+10*i,t,16,'PlayI','#f5df9f','center')
txt(c,139,108,'REVELATION 22:2  /  KJV',9,'Play','#f5df9f','center')
para(15,130,['The river follows the spine. Six gate districts rise on each leaf.',
 'Twelve folded terraces are joined by 24 skywalks. A central V-fold tree',
 'opens between them. Each district has a driving link and a four-panel pleat.',
 '',
 'The colored details and verse are printed. The walls, openings, decks,',
 'links, pleats and tree are separate cut or folded paper structures.',
 'The design has been checked digitally. A full physical build remains untested.'],11)
finish()
page(2,'Print and prepare','Print at actual size on landscape US Letter paper.')
box(14,49,119,132);box(141,49,124,132)
txt(c,20,60,'01  Print',15,'Play')
para(20,70,['Print all 18 pattern pages at 100%.',
 'Disable “fit to page.” Measure the',
 '20 mm ruler on a sheet first.',
 '',
 'Use 120–160 gsm matte cardstock',
 'for moving parts. Reinforce the base',
 'with a second sheet of cardstock.',
 '',
 'For color on both sides, use the',
 'matching 18-page reverse print PDF.',
 'Test pages 5 and 6 with short-edge',
 'duplex first. Check registration',
 'against a light before printing all.'],10,5.5)
txt(c,147,60,'02  Cut and score',15,'Play')
para(147,70,['Mark each part ID on its gold tab',
 'before separating the parts.',
 '',
 'Score blue dashed lines with a',
 'blunt tool and ruler. Cut the red',
 'outlines and internal openings.',
 '',
 'Use a cutting mat and sharp craft',
 'knife or a suitable cutting machine.',
 'Keep fingers clear. Start with one',
 'district as a practice build.',
 '',
 'Gold areas receive thin glue. Keep',
 'glue away from the hinge lines.'],10,5.5)
txt(c,15,192,'The small piercings are demanding. The SVG ZIP contains separate cut and score layers.',10)
finish()
page(3,'Join the two leaves','Assemble the four base tiles before installing the districts.')
box(14,48,150,144)
# Plan view of base, central spine and tile seams.
x,y,w,h=24,66,130,100
c.setFillColor('#c7b992');c.rect(x*mm,(PH-y-h)*mm,w*mm,h*mm,fill=1,stroke=0)
c.setFillColor('#539b9d');c.rect(x*mm,(PH-y-h/2-2)*mm,w*mm,4*mm,fill=1,stroke=0)
stroke([(x,y+h/2),(x+w,y+h/2)],'#286ba1',1.1)
stroke([(x+w/2,y),(x+w/2,y+h)],'#ad5b45',1)
for yy in [y+12,y+60]:
 for xx in [x+7,x+25,x+43,x+78,x+96,x+114]:
  c.setFillColor('#467b69');c.rect(xx*mm,(PH-yy-26)*mm,10*mm,26*mm,fill=1,stroke=0)
for xx,yy,t in [(x+28,y+8,'REAR 1'),(x+92,y+8,'REAR 2'),(x+28,y+h-3,'FRONT 1'),(x+92,y+h-3,'FRONT 2')]:
 txt(c,xx,yy,t,8,align='center')
label(25,177,'Blue spine  ·  Brown tile seam')
para(172,58,['1. Place the front tiles side by side.',
 '   Match their patterns and IDs.',
 '',
 '2. Join the seam on the back with',
 '   thin flexible tape. Repeat for',
 '   the rear tiles.',
 '',
 '3. Bring the two river edges together.',
 '   The front spine is at the top of',
 '   its tiles, the rear at the bottom.',
 '',
 '4. Tape the spine on the back as a',
 '   flexible hinge. Open flat to 180°.',
 '   The finished base is 480 × 360 mm.'],9.5,5.6)
finish()
page(4,'Build one district','Work with the base fully open and the printed face toward the outer edge.')
box(14,49,121,140)
# Cross section, drawing is schematic.
stroke([(23,160),(126,160)],'#8c7851',2)
for i in range(6):
 xx=39+13*i;hh=40 if i==5 else 23
 stroke([(xx-5,159),(xx,159),(xx-7,159-hh)],'#2f6c62',2)
 if i<5:stroke([(xx-7,159-hh),(xx-2,159-hh)],'#b18c4d',2)
stroke([(32,136),(97,136)],'#315e75',2)
stroke([(97,136),(101,142)],'#b18c4d',2)
for i in range(6):label(38+13*i,167,str(i+1))
label(23,181,'Schematic side view  ·  1–6 are wall rows')
para(143,57,['1. Score G01-W1 through W6.',
 '   Fold each foot toward the spine.',
 '   On W1–W5 fold the top tab toward',
 '   the outer edge. W6 has a tall crown.',
 '',
 '2. Dry-fit feet on the six gold pads.',
 '   Their wall edges sit at 12, 29, 46,',
 '   63, 80 and 97 mm from the spine.',
 '',
 '3. Glue feet one at a time. Keep all',
 '   walls parallel. Let the glue set.',
 '',
 '4. Fit G01-DECK across the five top',
 '   tabs. Its long gold end folds down',
 '   onto W6 at 40 mm wall height.',
 '   Glue the tabs under the deck.',
 '',
 'Repeat for G02–G12 on their pads.'],10,5.6)
finish()
page(5,'Connect the moving parts','Keep the base open. Fit one set of links at a time and allow the glue to dry.')
box(14,49,121,140)
txt(c,21,60,'Driver',14,'Play')
stroke([(25,90),(51,90),(85,70),(111,70)],'#315e75',2)
stroke([(25,90),(38,90)],'#b18c4d',3);stroke([(97,70),(111,70)],'#b18c4d',3)
label(22,98,'6 mm tab  ·  40 mm span  ·  6 mm tab')
txt(c,21,112,'Pleat',14,'Play')
stroke([(25,145),(36,145),(48,127),(60,145),(72,127),(84,145),(98,145)],'#315e75',2)
stroke([(25,145),(36,145)],'#b18c4d',3);stroke([(84,145),(98,145)],'#b18c4d',3)
label(22,158,'Four 7 mm panels between 3 mm tabs')
label(22,177,'Gold ends are glue areas.')
para(143,57,['1. Fold each DRIVER at its two scores.',
 '   Glue one tab to the opposite leaf’s',
 '   gold pad, and the other to the ear',
 '   on the matching W1. The span is free.',
 '',
 '2. Fold each PLEAT as a small W.',
 '   Glue its base at 1–4 mm from the',
 '   spine, beside W1. Glue the far tab',
 '   to W1 at 20–23 mm wall height.',
 '   Match its narrow strip on W1.',
 '',
 '3. Glue the SKY ends flat on top of',
 '   adjacent decks. Use three per pair.',
 '   The 4 mm ends overlap each deck.',
 '   Keep the 14 mm gap clear.',
 '',
 'The pleats change shape as the leaves',
 'move. Never glue their middle panels.'],10,5.5)
finish()
page(6,'Set the tree and open','The first opening is a slow, supported test.')
box(14,49,121,140)
# Top view of tree foot rays
stroke([(25,130),(119,130)],'#226ba1',1.5)
stroke([(45,130),(106,110)],'#2f6c62',2);stroke([(45,130),(106,150)],'#2f6c62',2)
stroke([(45,130),(110,130)],'#b18c4d',1)
label(21,69,'Top view of the tree’s feet')
label(49,118,'18°');label(49,144,'18°')
label(21,165,'Root is 34 mm left of center.')
label(21,176,'Gold line is the card spine.')
para(143,57,['1. Score the TREE at its central ridge',
 '   and the two gold tabs. Fold the',
 '   crown gently along the ridge.',
 '',
 '2. Set the root on the spine 34 mm',
 '   left of the base center. Align both',
 '   tabs with the 18° gold marks.',
 '   Glue one tab to each leaf.',
 '',
 '3. Let everything dry under light',
 '   pressure. Lift the leaves slowly',
 '   from 180° toward closed.',
 '   Stop if any link catches.',
 '',
 'If a wall leans, release and realign',
 'its foot. If a pleat binds, check for',
 'glue on its middle folds. Remove any',
 'extra glue before testing again.'],10,5.5)
txt(c,15,197,'Store the card flat and dry. Full closure and durability still need a physical trial.',10)
finish();c.save()
