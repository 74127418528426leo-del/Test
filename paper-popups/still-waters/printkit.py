"""Actual-size US Letter cutting sheets and an illustrated assembly guide."""
from scene import *
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import landscape,letter
from reportlab.lib.utils import ImageReader
from reportlab.lib.colors import HexColor,Color
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.units import mm
from PIL import Image
from io import BytesIO
import textwrap,os
W,H=landscape(letter);OUT='output'
for k,v in FONTS.items():pdfmetrics.registerFont(TTFont(k,v))
def text(c,x,y,t,size=9,col=INK,f='sans',align='left'):
 c.setFillColor(HexColor(col));c.setFont(f,size)
 {'left':c.drawString,'center':c.drawCentredString,'right':c.drawRightString}[align](x*mm,H-y*mm,t)
def line(c,pts,col,width=.25,dash=None,close=False):
 c.setStrokeColor(HexColor(col));c.setLineWidth(width*mm);c.setDash(dash or [])
 p=c.beginPath();p.moveTo(pts[0][0]*mm,H-pts[0][1]*mm)
 for x,y in pts[1:]:p.lineTo(x*mm,H-y*mm)
 if close:p.close()
 c.drawPath(p);c.setDash([])
def pic(c,im,x,y,w,h):
 # RGB JPEG inside a vector clipping path; original cut outlines stay exact.
 im=im.convert('RGBA');bg=Image.new('RGB',im.size,'white');bg.paste(im,mask=im.getchannel('A'))
 buf=BytesIO();bg.save(buf,'JPEG',quality=94,subsampling=0);buf.seek(0)
 c.drawImage(ImageReader(buf),x*mm,H-(y+h)*mm,w*mm,h*mm)
def pathclip(c,polys,x,y):
 p=c.beginPath()
 for poly in polys:
  p.moveTo((x+poly[0][0])*mm,H-(y+poly[0][1])*mm)
  for u,v in poly[1:]:p.lineTo((x+u)*mm,H-(y+v)*mm)
  p.close()
 c.clipPath(p,stroke=0,fill=0,fillMode=0)
def part(c,p,x,y):
 c.saveState();pathclip(c,[p.outer]+p.holes,x,y);pic(c,p.a.im,x,y,p.a.w,p.a.h);c.restoreState()
 def moved(poly):return [(x+u,y+v) for u,v in poly]
 line(c,moved(p.outer),'#ac4143',.22,close=True)
 for h in p.holes:line(c,moved(h),'#ac4143',.22,close=True)
 for f in p.folds:line(c,moved(f),'#286b88',.24,[2*mm,1*mm])
def header(c,n,title,sub):
 text(c,12,11,'STILL WATERS',12,INK,'serif')
 text(c,267,11,('CUTTING SHEETS' if n>0 else 'MAKER GUIDE')+'  /  %02d'%abs(n),8,INK,'sans','right')
 line(c,[(12,15),(267,15)],GOLD,.4)
 text(c,12,23,title,14,INK,'serif');text(c,12,29,sub,8,'#52665b')
def footer(c,n):
 line(c,[(12,197),(267,197)],GOLD,.3)
 text(c,12,204,'RED solid  /  cut     BLUE dashed  /  score     GOLD  /  glue tab',8,'#52665b')
 line(c,[(239,203),(264.4,203)],INK,.45)
 text(c,251.7,210,'25.4 mm',7,INK,'sans','center')
def note(c,x,y,lines):
 for i,s in enumerate(lines):text(c,x,y+i*4.2,s,8,'#52665b')
def run():
 os.makedirs(OUT,exist_ok=True);bases,ps=build()
 c=canvas.Canvas(OUT+'/Still_Waters_Cut_Sheets.pdf',pagesize=(W,H),pageCompression=1)
 c.setTitle('Still Waters - actual-size cutting sheets')
 for i,b in enumerate(bases):
  header(c,i+1,'Front leaf' if i==0 else 'Rear leaf','Print at 100% on US Letter landscape. Trim the red outline.')
  x,y=12.7,42
  im=b.im if i==0 else b.im.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
  pic(c,im,x,y,254,120)
  line(c,rect(x,y,254,120),'#ac4143',.22,close=True)
  spine=y if i==0 else y+120
  line(c,[(x,spine),(x+254,spine)],'#286b88',.4,[2*mm,1*mm])
  if i==0:
   for hole in [circle(-27,64,1.15),slot()]:
    line(c,[(x+u+127,y+v) for u,v in hole],'#ac4143',.22,close=True)
  note(c,18,174,['The blue edge is the spine. Join the two blue edges with flexible tape on the back.',
                 'Keep the artwork facing up. Match left to left and right to right.'])
  footer(c,i+1);c.showPage()
 header(c,3,'Two mountain V-folds','Cut each silhouette. Score the central ridge and both gold tab hinges.')
 part(c,ps[0],14,44);part(c,ps[1],145,44)
 note(c,18,141,['V1  /  Western peaks','V2  /  Eastern peaks','Glue the backs of the gold tabs to the matching V pads on both leaves.',
                  'The point where the two tab hinges meet sits on the spine.'])
 footer(c,3);c.showPage()
 header(c,4,'Outer arched bridge','B  /  Cut the two enclosed arch windows before trimming the outside.')
 part(c,ps[2],32,40)
 note(c,120,51,['Score all four blue lines.','The wide middle band is the deck.','Both feet attach to the front leaf.',
                'Keep the arch rims and deck intact.','Use a craft knife on a mat, or fold','gently into the waste and snip.'])
 footer(c,4);c.showPage()
 header(c,5,'Inner arch and connecting parts','b  /  Inner bridge     K  /  rear driver     L  /  inner link     A  /  reed concertina')
 for p,x,y in [(ps[3],20,43),(ps[6],85,43),(ps[7],110,43),(ps[5],140,43)]:part(c,p,x,y)
 note(c,20,130,['b  /  Two enclosed windows. Score the four hinges.',
                'K  /  Gold ends are 6 mm. The free middle is 46 mm.',
                'L  /  Gold ends are 4 mm. The free middle is 6 mm.',
                'A  /  Four 10 mm reed panels between two 4 mm tabs.'])
 footer(c,5);c.showPage()
 header(c,6,'Verse shelter','R  /  Two sloping panels meet at the ridge. The gold strips are the feet.')
 part(c,ps[4],35,42)
 note(c,105,52,['Read the first three lines on the front slope.',
                'Turn the card around to read the remaining lines.',
                'The complete verse also appears on the front leaf.',
                'Score the ridge and both feet. Do not cut the ridge.'])
 footer(c,6);c.showPage()
 header(c,7,'Boat, guides and removable cairn','S  /  slider     G  /  guides (two copies)     T  /  boat     P  /  cairn')
 for p,x,y in [(ps[8],22,43),(ps[9],54,43),(ps[9],54,58),(ps[10],95,43),(ps[11],150,40)]:part(c,p,x,y)
 note(c,20,120,['S  /  Leave the slider free beneath the two G guides. Glue only the outer gold feet.',
                'T  /  Fold the small boat foot and glue it to the end of S.',
                'P  /  Score the square, raise the four triangles and tape their free edges inside.',
                'Place the cairn on the meadow after opening. Lift it out before closing.'])
 footer(c,7);c.showPage()
 header(c,8,'The fir grove','Three small V-fold trees. Score each center ridge and both gold tab hinges.')
 for p,x in zip(ps[12:],[22,105,188]):part(c,p,x,43)
 note(c,22,103,['Cut the notched tree outlines carefully. Leave the central ridge intact.',
                'At each marked t, align the root of the V with the spine.',
                'Glue the backs of the gold tabs to the matching t pads on both leaves.',
                'The three trees have slightly different ridge lengths.'])
 footer(c,8);c.showPage()
 header(c,9,'Underside boat drive','C  /  crank     D  /  connecting rod     Red circles are fastener holes.')
 part(c,ps[15],30,45);part(c,ps[16],65,45)
 note(c,22,80,['Use three small paper fasteners. Fit C and D beneath the front leaf.',
                'The pivot is the red circle on the front leaf. The red slot guides the boat pin.',
                'The 8 mm crank and 30 mm rod share a pivot. Read guide page 5 before fitting.',
                'For a simpler build, omit C and D and move the boat by hand.'])
 footer(c,9);c.showPage()
 header(c,10,'Bridge reverse linings','Optional color on the exposed backs. Fit before scoring and assembly.')
 for p,x,y in [(ps[17],16,42),(ps[17],92,42),(ps[18],168,42),(ps[18],218,42)]:part(c,p,x,y)
 note(c,18,105,['Cut the four liners and their arch openings. Glue to the blank sides of the bridge walls.',
                'The larger pair belongs to B, the smaller pair to b. Center each window on its opening.',
                'Leave the hinges clear. Use a thin coat of glue and allow it to dry flat.'])
 footer(c,10);c.showPage()
 header(c,11,'Mountain reverse linings','Optional mirrored liners. Keep glue away from the ridge and tab hinges.')
 part(c,ps[19],14,42);part(c,ps[20],145,42)
 note(c,18,141,['Cut each liner without the gold feet. Match its outline to the blank back of V1 or V2.',
                'Score the center ridge, then glue one face at a time. Leave a narrow free crease.'])
 footer(c,11);c.showPage()
 header(c,12,'Fir reverse linings','Optional mirrored liners for the three small trees.')
 for p,x in zip(ps[21:24],[22,105,188]):part(c,p,x,43)
 note(c,22,103,['Cut the notched edges. Match each liner to the blank back of its tree.',
                'Score the ridge and glue one face at a time. Keep the gold feet free.'])
 footer(c,12);c.showPage()
 header(c,13,'Meadow flowers','Three hand-raised flower panels. Score the gold feet and glue them to W.')
 for p,x in zip(ps[24:27],[30,105,180]):part(c,p,x,45)
 note(c,22,92,['Cut around each broad flower silhouette. Glue only the gold foot to its W pad.',
                'Raise the flowers by hand after opening. Fold them toward the spine before closing.'])
 footer(c,13);c.showPage();c.save()
 guide()
def guide():
 c=canvas.Canvas(OUT+'/Still_Waters_Guide.pdf',pagesize=(W,H),pageCompression=1)
 c.setTitle('Still Waters - illustrated maker guide')
 def start(n,title,sub):
  header(c,-n,title,sub)
 def end(n):footer(c,n);c.showPage()
 def para(x,y,w,s,size=9):
  # wrap by actual font width
  words=s.split();rows=[];r=''
  for word in words:
   trial=(r+' '+word).strip()
   if pdfmetrics.stringWidth(trial,'sans',size)>w*mm and r:rows.append(r);r=word
   else:r=trial
  if r:rows.append(r)
  for j,row in enumerate(rows):text(c,x,y+j*4.5,row,size,'#334c44')
  return y+len(rows)*4.5
 def block(x,y,w,title,body):
  text(c,x,y,title,12,INK,'serif');return para(x,y+7,w,body)+5
 start(1,'Still Waters','Psalm 23:2  /  King James Version  /  A folding paper landscape')
 # Actual open view from the same model
 im=Image.open(OUT+'/Still_Waters_180.jpg');pic(c,im,20,34,160,111.1)
 text(c,190,48,'The verse',13,INK,'serif')
 for j,s in enumerate(['He maketh me to lie down','in green pastures: he leadeth','me beside the still waters.']):
  text(c,190,57+j*6,s,10,INK,'italic')
 text(c,190,80,'Psalm 23:2  ·  KJV',8,'#52665b')
 para(190,93,74,'Two mountain V-folds frame a nested bridge and a verse shelter. A concertina links the bridge to the leaf. The boat slides by hand.',9)
 para(20,161,244,'Print the thirteen cutting sheets in landscape at actual size. Measure the 25.4 mm bar before cutting. See guide page 6 for reverse linings. Use light copy paper for the first trial, a ruler, blunt scoring tool, scissors, glue and flexible tape. An enclosed window needs a safe entry into the waste.',10)
 end(1)
 start(2,'Join the landscape','Build in this order. The front leaf stays on the table.')
 y=43
 for title,body in [
 ('1  /  Prepare the leaves','Trim sheets 1 and 2. Put the blue edges together, artwork up, matching left to left. Tape the backs along the spine with a tiny hinge gap. Open flat. The gold pads show the attachment locations.'),
 ('2  /  Fold the mountains','Cut V1 and V2 on sheet 3. Score the ridge and tab hinges. Fold the ridge outward. With the card flat, align each apex O at the spine end of the V pads. Glue the backs of the gold tabs to the matching front and rear pads. Hold until set.'),
 ('3  /  Assemble the outer bridge','Cut B on sheet 4, including both windows. Score four folds. Place the front foot on F and the rear foot on B on the front leaf. Keep the middle deck free. Glue the foot backs to their pads. Dry-fit K from the rear leaf to the top of the front wall, then glue only its gold ends.'),
 ('4  /  Add the inner arch','Fold b from sheet 5. Attach its two feet to f and b on the front leaf. Glue L between the solid left piers of the outer and inner front walls, at 20 mm above their foot hinges. The 6 mm middle is free. Test gently before the glue sets.')]:
  y=block(17,y,244,title,body)
 end(2)
 start(3,'Finish the folds','Dry-fit every joint and stop if a wall twists or a tab pulls.')
 y=43
 for title,body in [
 ('5  /  Connect the reeds','Score A at all five lines. Alternate the four 10 mm panels as a concertina. Glue its first 4 mm tab to A on the front leaf. Attach the other tab to the left pier of the outer front wall, from 16 to 20 mm above the foot. Keep the pleats free.'),
 ('6  /  Plant the fir grove','Cut the three trees on sheet 8. Score their central ridges and tab hinges. Glue each pair of tab backs to its matching t pads on both leaves, with the root on the spine.'),
 ('7  /  Raise the verse shelter','Score R at both feet and the ridge. Glue the front foot to r and the rear foot to R on the rear leaf. The verse runs across the two slopes. Read the front slope, then turn the card around for the rear slope.'),
 ('8  /  Fit the sliding boat','Fold both G guides into shallow bridges. Glue only their outer 4 mm feet to the marked pads. Thread S under both bridges. Fold T at its 3 mm foot and glue it to the leading end of S. Slide by hand within the marked travel range. Keep glue out of the guides.'),
 ('9  /  Place the cairn','Score P around the square. Raise the four triangles and tape their meeting edges on the inside. Place this separate piece on the marked meadow once the card is open. Lift it out before closing. Fold the boat flat or remove the slider for storage.')]:
  y=block(17,y,244,title,body)
 end(3)
 start(4,'Test the sculpture','First opening  /  troubleshooting  /  mechanism map')
 y=43
 for title,body in [
 ('Open slowly','Let glue dry fully with the card supported. Lift the rear leaf through 45, 90 and 135 degrees, then lay it flat. Watch the driver, inner link and reed pleats. Reverse the motion without pressing. A thick stack may need a wider taped spine.'),
 ('If the bridge leans','Check that both feet are on the correct pads, the deck is free and K has 46 mm between its hinges. The inner link must land on solid stock, clear of both arch windows. Lift wet glue and reposition if needed.'),
 ('If the folds catch','Look for glue across a hinge, a reversed tab or a reed trapped under the bridge. Remove the cairn and park the boat before closing. Try thinner paper. Trim only waste outside a hinge.'),
 ('What is driven','The mountains, bridge, inner link, reed concertina and roof move with the leaves in the ideal model. The boat is hand-operated and the cairn is removable. The preview uses ideal hinges and zero paper thickness. A physical build has not been tested.')]:
  y=block(17,y,244,title,body)
 end(4)
 start(5,'The boat drive','Optional underside linkage  /  Three small paper fasteners')
 y=43
 for title,body in [
 ('1  /  Make the openings','On sheet 1 cut the small pivot circle and curved-ended straight slot. On sheet 7 punch the hole in S. On sheet 9 punch both holes in C and D. Use a mat and a suitable small punch or carefully cut the waste.'),
 ('2  /  Fit the linkage','With the front leaf face down, fasten one end of C to the pivot. Connect its other end to one end of D. Pass the third fastener through D, the base slot and the hole in S. Leave each joint loose enough to turn. Fit the two G guides on the printed side.'),
 ('3  /  Set the travel','The crank is 8 mm between holes and the rod is 30 mm. The slot permits about 7.06 mm of travel. Turn the crank by hand on the underside. Stop at the ends of the slot. Keep the boat foot clear of the second guide.'),
 ('4  /  Check before closing','Hold the front leaf above the table so the fasteners have clearance. Move the boat to either end and check for binding. Fold the boat flat or remove S. Lift out P. The underside mechanism stays on the leaf. You may omit it and slide S directly.')]:
  y=block(17,y,244,title,body)
 # Underside plan, shown schematically with both end positions.
 text(c,20,151,'Underside plan',11,INK,'serif')
 def plan(y,xoff):return (32+(y-64)*5.3,181-xoff*2.6)
 pivot=plan(64,0)
 line(c,[plan(Y0,0),plan(Y1,0)],'#286b88',1.4)
 for phi,col in [(PHI1,'#a66542'),(PHI0,'#527e75')]:
  joint=plan(64+8*math.cos(phi),8*math.sin(phi))
  tip=plan(slider_y(phi),0)
  line(c,[pivot,joint,tip],col,.8)
  c.setFillColor(HexColor(col))
  for xx,yy in [pivot,joint,tip]:c.circle(xx*mm,H-yy*mm,.85*mm,stroke=0,fill=1)
 text(c,22,190,'Pivot',7,INK,'sans')
 text(c,210,190,'Slider slot',7,INK,'sans')
 text(c,105,151,'Crank positions at 20 and 80 degrees',8,'#52665b')
 end(5)
 start(6,'Finish the reverse faces','Optional liners  /  Added thickness requires a dry fit')
 y=43
 for title,body in [
 ('Before assembling','Print sheets 10 to 12 for the reverse linings shown in the preview. Cut the liners and their windows. Glue the larger pair to the blank backs of the outer bridge walls and the smaller pair to the inner walls.'),
 ('Mount the mountain liners','The mountain and fir liners are mirrored. Match the notched outline and the central ridge to the blank side of each V. Score the ridge first. Glue each face separately, keeping the crease and all gold feet free.'),
 ('Allow the pieces to dry','Use a thin film of glue. Dry the lined parts under light weight before folding. Test the whole stack without forcing it. For a thinner card, omit the liners and color the blank backs with pencils.'),
 ('Read the verse','The shelter carries the verse across its two slopes. Read the front slope from the front leaf, then turn the card around to read the rear slope. The complete verse is also printed on the front leaf.')]:
  y=block(17,y,244,title,body)
 end(6)
 start(7,'Raise the meadow','Hand-set flowers and storage')
 y=43
 for title,body in [
 ('Flower panels','Cut the three broad flower silhouettes from sheet 13. Score at the gold foot. Glue only the foot to each W pad on the front leaf. Raise the flower face to about 90 degrees by hand.'),
 ('Fold for storage','Lower the flowers toward the spine before closing. Fold the boat flat, lift out the cairn and park the slider. The flowers and cairn are hand-set. The V-folds and bridge follow the opening leaves.'),
 ('Check the stack','The optional reverse liners and flower panels add thickness. Close slowly and stop if a panel catches. A small gap in the taped spine can accommodate the stack. Keep the base leaves supported.'),
 ('Artwork and motion','The printed hills, distant sunrise, river and fine stone lines are flat illustration. The mountains, firs, bridge, shelter and reeds are separate folded paper. The boat moves with a hand-operated crank when fitted.')]:
  y=block(17,y,244,title,body)
 end(7);c.save()
if __name__=='__main__':run()
