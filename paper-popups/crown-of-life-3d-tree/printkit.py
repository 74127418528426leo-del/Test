"""Print the identical dimensioned nets used by the folding model."""
import os
os.environ.setdefault('OPENBLAS_NUM_THREADS','1')
from model import *
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
from reportlab.lib.pagesizes import landscape,letter
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import ImageReader
from PIL import ImageOps
from io import BytesIO
import zipfile,html,json
pdfmetrics.registerFont(TTFont('Play',str(FONT)))
pdfmetrics.registerFont(TTFont('PlayI',str(ITAL)))
PW,PH=279.4,215.9
OUT=ROOT/'output';OUT.mkdir(exist_ok=True)
def line(c,x,y,X,Y):c.line(x*mm,(PH-y)*mm,X*mm,(PH-Y)*mm)
def txt(c,x,y,t,size=9,font='Helvetica',color='#203c40',align='left'):
 c.setFillColor(color);c.setFont(font,size)
 f={'left':c.drawString,'center':c.drawCentredString,'right':c.drawRightString}[align]
 f(x*mm,(PH-y)*mm,t)
def path(c,polys,x,y):
 p=c.beginPath()
 for poly in polys:
  p.moveTo((x+poly[0][0])*mm,(PH-y-poly[0][1])*mm)
  for a,b in poly[1:]:p.lineTo((x+a)*mm,(PH-y-b)*mm)
  p.close()
 return p
def art(c,p,x,y,back=False):
 c.saveState();q=path(c,[p.out]+p.holes,x,y);c.clipPath(q,stroke=0,fill=0,fillMode=0)
 im=(reverse_art(p) if back else p.im).convert('RGB');buf=BytesIO();im.save(buf,'JPEG',quality=92);buf.seek(0)
 c.drawImage(ImageReader(buf),x*mm,(PH-y-p.h)*mm,p.w*mm,p.h*mm)
 c.restoreState()
 if back:return
 c.setStrokeColor('#b12d39');c.setLineWidth(.28)
 c.drawPath(path(c,[p.out]+p.holes,x,y),stroke=1,fill=0)
 c.setStrokeColor('#226ba1');c.setDash(2,2);c.setLineWidth(.45)
 for a,b in p.folds:line(c,x+a[0],y+a[1],x+b[0],y+b[1])
 c.setDash()
def header(c,title,sub,n):
 txt(c,9,8,'CROWN OF LIFE',14,'Play');txt(c,270,8,'REVELATION 22:2',10,'Play',align='right')
 txt(c,9,14,title+'  |  '+sub,8)
 c.setStrokeColor('#b6a26c');c.setLineWidth(.6);line(c,9,17,270,17)
 txt(c,9,211,'100% scale  •  Red cut  /  Blue dashed score  /  Gold glue tabs',7)
 txt(c,270,211,str(n),8,align='right')
 # 20 mm calibration line in footer
 c.setStrokeColor('#203c40');line(c,240,207,260,207);line(c,240,206,240,208);line(c,260,206,260,208)
 txt(c,250,205,'20 mm',6,align='center')
def main():
 parts,floors,walls,decks,drivers,tr,tn,skies,accs,trees,fruits,boughs=prepare()
 c=canvas.Canvas(str(OUT/'Crown_of_Life_Print_Patterns.pdf'),pagesize=landscape(letter))
 c.setTitle('Crown of Life | 1:1 print patterns')
 n=0
 for side,p in enumerate(floors):
  # Rear is reflected vertically across the spine, keeping left and right aligned.
  im=p.im.convert('RGB')
  if side:im=ImageOps.flip(im)
  for tile in range(2):
   n+=1;header(c,('Front' if side==0 else 'Rear')+' leaf',f'Tile {tile+1} of 2; join the long spine edges',n)
   tileim=im.crop((tile*260*S,0,(tile+1)*260*S,180*S))
   buf=BytesIO();tileim.save(buf,'JPEG',quality=94);buf.seek(0)
   x,y=9.7,21
   c.drawImage(ImageReader(buf),x*mm,(PH-y-180)*mm,260*mm,180*mm)
   c.setStrokeColor('#b12d39');c.setLineWidth(.35)
   c.drawPath(path(c,[rect(0,0,260,180)],x,y))
   c.setStrokeColor('#226ba1');c.setDash(2,2)
   yy=y if side==0 else y+180;line(c,x,yy,x+260,yy);c.setDash()
   txt(c,9,205,'Spine at '+('top' if side==0 else 'bottom')+' edge. Tile 1 is left of tile 2 when viewed from above.',7)
   c.showPage()
 for start in range(0,72,8):
  n+=1;header(c,'Gate walls',f'Parts {start+1}–{start+8} of 72',n)
  for j in range(8):
   g,r=divmod(start+j,6);p=walls[g][r];x=9+66*(j%4);y=23+92*(j//4)
   txt(c,x,y-2,p.name,8);art(c,p,x,y)
  c.showPage()
 for start in range(0,12,4):
  n+=1;header(c,'Terrace parts',f'Gates {start+1}–{start+4}',n)
  for j in range(4):
   g=start+j;x=9+66*j
   txt(c,x,21,decks[g].name,8);art(c,decks[g],x,24)
   txt(c,x,123,drivers[g].name,7);art(c,drivers[g],x,127)
   txt(c,x+25,123,'PLEAT %02d'%(g+1),7);art(c,accs[g],x+27,127)
  c.showPage()
 n+=1;header(c,'Skywalks','Three links per neighboring pair of terraces',n)
 for j,p in enumerate(skies):
  x=10+44*(j%6);y=30+39*(j//6)
  txt(c,x,y-3,p.name,8);art(c,p,x,y)
 c.showPage()
 for ti,(p,coords,root,scale) in enumerate(trees):
  n+=1;header(c,'Tree canopy',f'{p.name}  /  root {root} mm  /  {scale:.0%} layer',n)
  art(c,p,40,32)
  for i,t in enumerate(['Cut the outline and branch','openings. Score the ridge','and both gold tabs.','','The marked areas receive','the raised boughs.']):
   txt(c,174,45+6*i,t,10)
  c.showPage()
 for start in range(0,24,12):
  n+=1;header(c,'Raised boughs',f'Boughs {start+1}–{start+12}',n)
  for j in range(12):
   p=boughs[start+j][0];x=16+66*(j%4);y=30+55*(j//4)
   txt(c,x,y-3,p.name,8);art(c,p,x,y)
  c.showPage()
 n+=1;header(c,'Faceted fruit','Fold each pyramid and glue its seam before mounting',n)
 for j,(p,net) in enumerate(fruits):
  x=17+43*(j%6);y=34+73*(j//6)
  txt(c,x,y-3,p.name,8);art(c,p,x,y)
 c.showPage()
 n+=1;header(c,'Slotted tree sculpture','Two upright profiles interlock at the center',n)
 for j,p in enumerate(parts[-2:]):
  x=18+115*j;y=31
  txt(c,x,y-3,p.name,8);art(c,p,x,y)
 txt(c,18,154,'FRONT has a slot from the crown. CROSS has a slot from the base.',10)
 txt(c,18,163,'Cut the slots carefully. Interlock the profiles and fold their feet onto the base.',10)
 txt(c,18,172,'Mount with removable paper tape only after the card is fully open.',10)
 c.showPage();c.save()
 # Optional reverse ink. Mirror the entire sheet horizontally for short-edge duplex.
 c=canvas.Canvas(str(OUT/'Crown_of_Life_Reverse_Print.pdf'),pagesize=landscape(letter))
 c.setTitle('Crown of Life | optional reverse ink')
 def back(p,x,y):
  c.saveState();c.translate(PW*mm,0);c.scale(-1,1);art(c,p,x,y,True);c.restoreState()
 for i in range(4):
  header(c,'Reverse ink','Leave this side blank for the base tiles',i+1);c.showPage()
 for start in range(0,72,8):
  header(c,'Reverse ink','Match the corresponding gate-wall sheet',5+start//8)
  for j in range(8):
   g,r=divmod(start+j,6);back(walls[g][r],9+66*(j%4),23+92*(j//4))
  c.showPage()
 for start in range(0,12,4):
  header(c,'Reverse ink','Match the corresponding terrace sheet',14+start//4)
  for j in range(4):
   g=start+j;x=9+66*j;back(decks[g],x,24);back(drivers[g],x,127);back(accs[g],x+27,127)
  c.showPage()
 header(c,'Reverse ink','Match the skywalk sheet',17)
 for j,p in enumerate(skies):back(p,10+44*(j%6),30+39*(j//6))
 c.showPage()
 for ti,(p,coords,root,scale) in enumerate(trees):
  header(c,'Reverse ink','Match the tree sheet',18+ti);back(p,40,32);c.showPage()
 for start in range(0,24,12):
  header(c,'Reverse ink','Match the bough sheet',21+start//12)
  for j in range(12):back(boughs[start+j][0],16+66*(j%4),30+55*(j//4))
  c.showPage()
 header(c,'Reverse ink','Match the fruit sheet',23)
 for j,(p,net) in enumerate(fruits):back(p,17+43*(j%6),34+73*(j//6))
 c.showPage()
 header(c,'Reverse ink','Match the slotted tree sculpture sheet',24)
 for j,p in enumerate(parts[-2:]):back(p,18+115*j,31)
 c.showPage();c.save()
 # Machine-cut vectors, with separate cut and score layers.
 def svg(p):
  def d(poly):return 'M '+' L '.join(f'{x:.4f},{y:.4f}' for x,y in poly)+' Z'
  cut=' '.join(d(q) for q in [p.out]+p.holes)
  score=''.join(f'<path d="M {a[0]:.4f},{a[1]:.4f} L {b[0]:.4f},{b[1]:.4f}"/>' for a,b in p.folds)
  return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{p.w}mm" height="{p.h}mm" viewBox="0 0 {p.w} {p.h}">'
   f'<g id="CUT" fill="none" stroke="#b12d39" stroke-width=".1" fill-rule="evenodd"><path d="{cut}"/></g>'
   f'<g id="SCORE" fill="none" stroke="#226ba1" stroke-width=".15" stroke-dasharray="1 1">{score}</g></svg>')
 with zipfile.ZipFile(OUT/'Crown_of_Life_Cut_Paths.zip','w',zipfile.ZIP_DEFLATED) as z:
  for p in parts:z.writestr(p.name+'.svg',svg(p))
  z.writestr('README.txt','Millimetres at 1:1. Red CUT paths include outer boundaries and holes. Blue SCORE lines are folds only. Do not cut scores. Artwork is in the print PDF. Floor leaves are full size 520 × 180 mm.')
 print('Printed',n,'pages and',len(parts),'SVG files')
if __name__=='__main__':main()
