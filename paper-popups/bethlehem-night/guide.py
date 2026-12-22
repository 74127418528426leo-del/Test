"""Illustrated assembly guide for the matching print sheets."""
from model import *
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
pdfmetrics.registerFont(TTFont('Play',str(FONT)))
pdfmetrics.registerFont(TTFont('PlayI',str(ITAL)))
PH=279.4
NAV='#19334b';G='#a47c3e';PAPER='#f6eddb';MUT='#4e6070';RED='#b42c3c';SCORE='#24699a'
def line(c,x,y,X,Y,col=G,w=.6,dash=None):
 c.setStrokeColor(col);c.setLineWidth(w);c.setDash(dash or [])
 c.line(x*mm,(PH-y)*mm,X*mm,(PH-Y)*mm);c.setDash()
def box(c,x,y,w,h,fill,stroke=None):
 if fill:c.setFillColor(fill)
 if stroke:c.setStrokeColor(stroke)
 c.rect(x*mm,(PH-y-h)*mm,w*mm,h*mm,fill=bool(fill),stroke=bool(stroke))
def txt(c,x,y,t,size=10,f='Helvetica',col=NAV,center=False):
 c.setFillColor(col);c.setFont(f,size)
 (c.drawCentredString if center else c.drawString)(x*mm,(PH-y)*mm,t)
def para(c,x,y,w,t,size=10.5,leading=15,col=NAV):
 st=ParagraphStyle('p',fontName='Helvetica',fontSize=size,leading=leading,textColor=col,spaceAfter=0)
 p=Paragraph(t,st);_,h=p.wrap(w*mm,250*mm);p.drawOn(c,x*mm,(PH-y)*mm-h)
 return h/mm
def head(c,title,n,sub):
 box(c,0,0,215.9,279.4,'#fcf8ef')
 box(c,0,0,215.9,26,NAV)
 txt(c,13,11,'THE BIRTH IN BETHLEHEM',13,'Play','#f8e4b3')
 txt(c,13,20,sub,8,'Helvetica','#e5cc96')
 txt(c,13,37,title,21,'Play')
 line(c,13,42,203,42)
 line(c,13,266,203,266)
 txt(c,13,272,'LUKE 2:11  /  MAKER’S GUIDE',8,'Helvetica',MUT)
 txt(c,197,272,str(n),9,'Helvetica',MUT)
def step(c,y,num,title,body):
 txt(c,13,y+4,str(num),13,'Play',G)
 txt(c,23,y+4,title,13,'Play')
 h=para(c,23,y+7,178,body)
 return y+7+h
def side(c,x,y,w,h,kind,b=40,d=40):
 # Open-book cross section, schematic. Front is right.
 box(c,x,y,w,h,'#f0e5cf')
 ox=x+w*.48;oy=y+h*.78;sc=min(w/250,h/110)
 a=d*b/(d+2*b)
 sign=-1 if kind=='B' else 1
 bx=ox+sign*b*sc;ax=ox-sign*a*sc;tz=oy-d*sc
 line(c,x+4,oy, x+w-4,oy,NAV,1.4)
 line(c,bx,oy,bx,tz-2,NAV,2)
 line(c,ax,oy,bx,tz,G,2)
 line(c,bx,oy,bx+sign*6*sc,oy,RED,2)
 txt(c,ox,oy+5,'spine',7,'Helvetica',MUT,True)
 txt(c,x+4,y+6,'OPEN SIDE VIEW',7,'Helvetica',MUT)
 txt(c,x+w-4,y+h-3,'schematic',7,'Helvetica',MUT,False) if False else None
 txt(c,ax,oy+10,'L tab',7,'Helvetica',G,True)
 txt(c,bx,oy+10,'foot',7,'Helvetica',RED,True)
def fold_diagram(c,x,y,w,h):
 box(c,x,y,w,h,'#f0e5cf')
 yy=y+h*.65;cx=x+w*.5
 line(c,x+6,yy,x+w-6,yy,MUT,1)
 points=[(cx-35,yy),(cx-23,yy),(cx,yy-14),(cx+23,yy),(cx+35,yy)]
 for a,b in zip(points,points[1:]):line(c,*a,*b,G,2)
 for xx in [cx-29,cx+29]:line(c,xx,yy-1,xx,yy+1,RED,2)
 txt(c,cx,y+6,'ridge faces outward',9,'Helvetica',NAV,True)
 txt(c,cx-29,yy+6,'glue',8,'Helvetica',RED,True)
 txt(c,cx+29,yy+6,'glue',8,'Helvetica',RED,True)
def plan(c,x,y,scale):
 # top-down plan, rear negative and front positive
 ox=x+130*scale;oy=y+170*scale
 box(c,x,y,260*scale,340*scale,'#f0e5cf',G)
 line(c,x,oy,x+260*scale,oy,SCORE,1.2,[3,2])
 for name,cx,w,H,b,s,d,xs in CONFIG:
  sg=-1 if s else 1;yy=oy+sg*b*scale
  xx=ox+(cx-w/2)*scale
  line(c,xx,yy,xx+w*scale,yy,NAV,2)
  txt(c,ox+cx*scale,yy-1.5,name,8,'Helvetica',NAV,True)
  a,L,_=motion(math.pi,b,d)
  for v in xs:
   ax=ox+v*scale;ay=oy-sg*a*scale
   box(c,ax-2*scale,ay,4*scale,2*scale,G)
 txt(c,x+2,y+5,'REAR',7,'Helvetica',MUT)
 txt(c,x+2,y+340*scale-2,'FRONT',7,'Helvetica',MUT)
def main():
 out=ROOT/'output';out.mkdir(exist_ok=True)
 c=canvas.Canvas(str(out/'Bethlehem_Assembly_Guide.pdf'),pagesize=letter)
 c.setTitle('The Birth in Bethlehem | Assembly guide')
 head(c,'The finished card',1,'01  /  OVERVIEW')
 hero=out/'Bethlehem_Hero.jpg'
 if hero.exists():
  c.drawImage(ImageReader(str(hero)),22*mm,(PH-152)*mm,172*mm,105*mm,mask='auto')
 para(c,13,157,190,'A two-leaf paper Nativity with five driven scenic panels, eight moving links, a folded star, two raised columns and two scroll ends. The complete verse rises on its own panel.',12,17)
 para(c,13,187,190,'“'+VERSE+'”',13,18,G)
 txt(c,13,211,'Luke 2:11  ·  King James Version',10,'Play',MUT)
 para(c,13,225,190,'Finished open size 260 × 340 mm. Print the six pattern sheets at actual size on US Letter. Sheet 7 is an optional cover. The 360° video is a digital simulation of the same idealized pieces. A physical prototype has not been tested.',10.5,15)
 c.showPage()
 head(c,'Prepare the paper',2,'02  /  PRINT AND CUT')
 y=48
 for num,title,body in [
 (1,'Print at 100%','Use US Letter landscape and Actual size. Disable Fit to page. Measure the 20 mm ruler on every sheet. Reprint if it differs by more than 0.5 mm. Use matte 160–200 gsm paper for moving parts and a flexible 200–250 gsm base. Test your printer with the stock first.'),
 (2,'Score before cutting','Use a blunt scoring tool and ruler on the blue dashed lines. Red outlines are cut lines. Gold G areas are glue tabs. Leave every tab attached. Use small scissors for the figures and a craft knife on a cutting mat for the star.'),
 (3,'Join the leaves','Cut sheets 1 and 2 around the red outer rectangle. Place both printed sides up with their spine edges touching. The rear sheet sits above the front sheet. Align the left and right edges. Tape the seam on the back with flexible paper tape. Leave a tiny gap for the fold.'),
 (4,'Cut and sort','Cut B, H, S, M and V from sheets 3–5. Keep their feet and the narrow base rails. Cut T, both P columns and both C scroll ends. Cut the eight L strips from sheet 6. Keep each labeled group together. Printed scenery details stay uncut. Optional sheet 7 goes on the outside of the rear leaf, with its spine edge aligned to the hinge.')]:
  y=step(c,y,num,title,body)+9
 c.showPage()
 head(c,'Make the raised details',3,'03  /  FOLDED RELIEF')
 fold_diagram(c,13,49,190,47)
 y=105
 for num,title,body in [
 (1,'Fold the star T','Score its vertical center and the two short tab hinges. Bend the center toward you to form a shallow ridge. Bend the outer tabs back so both sit flat against B. Dry fit at the bright star on the backdrop, then glue only the outer tabs. The ridge projects about 3 mm.'),
 (2,'Fold the columns P','Score the three long lines on each column. Make the same shallow ridge, then glue the two side tabs to the backdrop. Place their tops 16 mm down from B’s top and their centerlines 14 mm and 222 mm from its left edge.'),
 (3,'Fold the scroll ends C','Repeat the ridge on each small scroll end. On V, place their tops 2 mm below the top edge and their centerlines 6 mm and 214 mm from the left. Glue only the side tabs. Let the glued tabs set while the ridges hold their shape.')]:
  y=step(c,y,num,title,body)+8
 c.showPage()
 head(c,'Place the five panels',4,'04  /  FEET AND SPINE')
 plan(c,13,49,.46)
 para(c,141,49,62,'Top view at full opening. Dark lines show panel hinges. Gold squares show link anchors on the opposite leaf.',9,13)
 para(c,141,84,62,'B is on the rear leaf. H, S, M and V are on the front leaf. All feet fold away from the spine.',9,13)
 para(c,141,123,62,'The printed pads locate every foot and link tab. Match each letter. Keep the printed faces toward the viewer at the front.',9,13)
 para(c,13,215,190,'Open the base flat with the rear leaf behind the front. Fold B’s feet toward the rear. Fold the other panels’ feet toward the front. Glue each foot onto its matching pad, one panel at a time. Hold each panel at 90° to its own leaf with a square until dry. B goes first, then H, S, M and V. Keep the two leaves flat while the feet set.',10.5,15)
 c.showPage()
 head(c,'Fit the moving links',5,'05  /  THE OPENING MECHANISM')
 side(c,13,48,190,54,'H')
 para(c,13,108,190,'Each L strip joins one panel to the opposite leaf. Fold both 5 mm G tabs. With the base fully open and the panel square, glue one tab to its matching pad on the opposite leaf. Align the other tab above its anchor’s left-to-right position. Glue it upward from height d. For B, glue on the front at the outer edges. For H, S, M and V, glue on the back. Keep the long middle straight.',10.5,15)
 txt(c,13,149,'Link',10,'Play');txt(c,59,149,'Foot b',10,'Play');txt(c,91,149,'Anchor a',10,'Play');txt(c,127,149,'Height d',10,'Play');txt(c,165,149,'Span L',10,'Play')
 line(c,13,152,203,152)
 for i,(name,cx,w,H,b,s,d,xs) in enumerate(CONFIG):
  a,L,_=motion(math.pi,b,d);yy=159+8*i
  for xx,t in [(13,name+(' ×2' if len(xs)==2 else '')),(59,f'{b:.1f}'),(91,f'{a:.2f}'),(127,f'{d:.1f}'),(165,f'{L:.2f}')]:txt(c,xx,yy,t,10)
 para(c,13,205,190,'All measurements are millimetres. b and a are measured outward from the spine. d is measured upward from the panel hinge. L is the straight fold-to-fold length, excluding both tabs. B links anchor on the front leaf. All other links anchor on the rear leaf.',10,14)
 para(c,13,238,190,'Fit B first, then H, S, M and V. Let each joint set before removing the square. Do not shorten the middle of a link.',10,14)
 c.showPage()
 head(c,'Open, inspect and enjoy',6,'06  /  TEST AND MEANING')
 y=48
 for num,title,body in [
 (1,'First opening','After the glue dries, lift the leaves together slowly. Pause at 120°, 90° and 45°. Guide the panels gently along their hinges. Stop if a strip buckles or a foot lifts. Never force the card shut.'),
 (2,'If a joint catches','Check that feet point away from the spine and each link reaches its matching pad. If a strip bends, release the wet glue or carefully lift its tab, then refit with the card flat. For a stiff hinge, rescore the crease lightly. If the stack is too thick, use thinner stock and flexible tape.'),
 (3,'Read the scene','In Luke 2:11 an angel announces the birth of the Saviour to shepherds. The shepherds, the child held by Mary and the rising verse echo that announcement. Luke 2:7 describes the manger. The star recalls Matthew 2:2, a separate account. The raised gold star and glowing artwork suggest hope and divine glory. The lantern and architecture are artistic details.')]:
  y=step(c,y,num,title,body)+8
 para(c,13,232,190,'The model checks ideal geometry only. Paper thickness, hinge stiffness and glue can affect closure. Record any changes made during a real build.',10,14,G)
 c.showPage();c.save()
if __name__=='__main__':main()
