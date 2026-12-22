"""US Letter landscape, actual-size print sheets from the model's own nets."""
from model import *
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
from reportlab.lib.pagesizes import landscape,letter
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import ImageReader
from PIL import ImageOps
from io import BytesIO
pdfmetrics.registerFont(TTFont('Play',str(FONT)))
PW,PH=279.4,215.9
OUT=ROOT/'output'
def line(c,x,y,X,Y):
 c.line(x*mm,(PH-y)*mm,X*mm,(PH-Y)*mm)
def txt(c,x,y,t,size=9,f='Helvetica',color='#20334a',align='left'):
 c.setFillColor(color);c.setFont(f,size)
 {'left':c.drawString,'center':c.drawCentredString,'right':c.drawRightString}[align](x*mm,(PH-y)*mm,t)
def path(c,polys,x,y):
 p=c.beginPath()
 for poly in polys:
  p.moveTo((x+poly[0][0])*mm,(PH-y-poly[0][1])*mm)
  for a,b in poly[1:]:p.lineTo((x+a)*mm,(PH-y-b)*mm)
  p.close()
 return p
def art(c,p,x,y):
 c.saveState();q=path(c,[p.out]+p.holes,x,y);c.clipPath(q,stroke=0,fill=0,fillMode=0)
 buf=BytesIO();p.im.convert('RGB').save(buf,'JPEG',quality=96,subsampling=0);buf.seek(0)
 c.drawImage(ImageReader(buf),x*mm,(PH-y-p.h)*mm,p.w*mm,p.h*mm)
 c.restoreState();c.setStrokeColor('#b62c39');c.setLineWidth(.28)
 c.drawPath(path(c,[p.out]+p.holes,x,y),stroke=1,fill=0)
 c.setStrokeColor('#2168a0');c.setDash(2,2);c.setLineWidth(.45)
 for a,b in p.folds:line(c,x+a[0],y+a[1],x+b[0],y+b[1])
 c.setDash()
def header(c,title,n):
 txt(c,9,8,'THE BIRTH IN BETHLEHEM',13,'Play')
 txt(c,270,8,'LUKE 2:11  /  KJV',9,'Play',align='right')
 txt(c,9,15,title,8)
 c.setStrokeColor('#ad8951');c.setLineWidth(.6);line(c,9,18,270,18)
 txt(c,9,211,'100% / Actual size   |   Red = cut   Blue dashes = score   Gold G = glue tab',7)
 c.setStrokeColor('#20334a');line(c,238,205,258,205)
 line(c,238,204,238,206);line(c,258,204,258,206)
 txt(c,248,203,'20 mm',6,align='center');txt(c,270,211,str(n),8,align='right')
def note(c,x,y,lines):
 for i,t in enumerate(lines):txt(c,x,y+i*5,t,8)
def main():
 parts,floors,panels,links,st,pillars,scrolls=prepare()
 OUT.mkdir(exist_ok=True);c=canvas.Canvas(str(OUT/'Bethlehem_Print_Patterns.pdf'),pagesize=landscape(letter))
 c.setTitle('The Birth in Bethlehem | 1:1 print patterns')
 for s,p in enumerate(floors):
  header(c,('Front' if s==0 else 'Rear')+' leaf  |  spine along '+('top' if s==0 else 'bottom')+' edge',s+1)
  im=ImageOps.flip(p.im) if s else p.im
  buf=BytesIO();im.convert('RGB').save(buf,'JPEG',quality=96,subsampling=0);buf.seek(0)
  x,y=9.7,22;c.drawImage(ImageReader(buf),x*mm,(PH-y-170)*mm,260*mm,170*mm)
  c.setStrokeColor('#b62c39');c.setLineWidth(.28);c.drawPath(path(c,[rect(0,0,260,170)],x,y))
  c.setStrokeColor('#2168a0');c.setDash(2,2);yy=y+(170 if s else 0);line(c,x,yy,x+260,yy);c.setDash()
  c.showPage()
 header(c,'B  |  Bethlehem backdrop',3);art(c,panels['B'],21.7,37)
 note(c,22,167,['Cut the outside red line. Score only the blue foot hinges.','The star and columns are separate raised pieces on sheet 5.'])
 c.showPage()
 header(c,'H  |  Holy Family     S  |  Shepherds     M  |  Manger',4)
 for p,x,y in [(panels['H'],10,30),(panels['S'],151,30),(panels['M'],214,30)]:
  txt(c,x,y-3,p.name,8);art(c,p,x,y)
 note(c,151,111,['Keep the narrow gold feet attached.','Cut around the figures as one piece.','Printed details remain uncut.'])
 note(c,10,143,['The family is one silhouette with two hinged feet.','The shepherds and empty manger each use one foot.','The baby is held by Mary in the artwork.'])
 c.showPage()
 header(c,'V  |  Raised verse     P  |  Columns     C  |  Scroll ends     T  |  Star',5)
 txt(c,29.7,27,'V Raised verse',8);art(c,panels['V'],29.7,31)
 for p,x in zip(pillars,[24,51]):
  txt(c,x,77,p.name,8);art(c,p,x,81)
 for p,x in zip(scrolls,[88,110]):
  txt(c,x,77,p.name,8);art(c,p,x,81)
 txt(c,140,77,st.name,8);art(c,st,140,81)
 note(c,140,115,['Fold the center ridge forward.','Glue the two outer tabs flat.','Columns and scroll ends use the same fold.','Keep all tabs attached.'])
 c.showPage()
 header(c,'L  |  Link strips  ·  B and H and V each use two',6)
 for i,((name,j),p) in enumerate(links.items()):
  x=17+i*32;txt(c,x-3,27,'L'+name+str(j+1),8);art(c,p,x,32)
 note(c,15,166,['Each strip has two gold G tabs. Score the blue lines. The long middle stays straight.',
  'At full opening, glue one tab to the opposite leaf and the other to the back of its matching panel.',
  'Use the labeled pads on the base. See the assembly guide for placement and drying order.'])
 c.showPage()
 header(c,'Optional outer cover  |  attach to the outside of the rear leaf',7)
 im=reverse_art(floors[1]);buf=BytesIO();im.convert('RGB').save(buf,'JPEG',quality=96);buf.seek(0)
 x,y=9.7,22;c.drawImage(ImageReader(buf),x*mm,(PH-y-170)*mm,260*mm,170*mm)
 c.setStrokeColor('#b62c39');c.setLineWidth(.28);c.drawPath(path(c,[rect(0,0,260,170)],x,y))
 txt(c,9,201,'Spine along top edge. Trim and attach after checking the fold orientation.',8)
 c.showPage();c.save()
if __name__=='__main__':main()
