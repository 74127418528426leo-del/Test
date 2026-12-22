"""Original US Letter landscape patterns. All geometry is in millimetres."""
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor
from model import *
from pathlib import Path
R=Path(__file__).resolve().parent
c=canvas.Canvas(str(R/'Practice_Sheets.pdf'),pagesize=(279.4*mm,215.9*mm),pageCompression=1)
c.setTitle('Pop-up mechanics | practice sheets')
ink='#25364a';cut='#9b3336';fold='#167586';glue='#f3d89b';pale='#e5f0ee'
def color(h):return HexColor(h)
def line(a,b,col=ink,w=.24,dash=None):
 c.setStrokeColor(color(col));c.setLineWidth(w*mm);c.setDash([x*mm for x in dash] if dash else [])
 c.line(a[0]*mm,a[1]*mm,b[0]*mm,b[1]*mm);c.setDash([])
def txt(x,y,s,size=3,col=ink):
 c.setFont('Helvetica',size*mm);c.setFillColor(color(col));c.drawString(x*mm,y*mm,s)
def poly(p,fill=None,stroke=None):
 q=c.beginPath();q.moveTo(p[0][0]*mm,p[0][1]*mm)
 for x,y in p[1:]:q.lineTo(x*mm,y*mm)
 q.close()
 if fill:c.setFillColor(color(fill))
 if stroke:c.setStrokeColor(color(stroke));c.setLineWidth(.24*mm)
 c.drawPath(q,fill=int(bool(fill)),stroke=int(bool(stroke)))
def rect(x,y,w,h,fill=None,stroke=None):poly([(x,y),(x+w,y),(x+w,y+h),(x,y+h)],fill,stroke)
def page(n,title):
 txt(12,203,'PAPER WORKSHOP  /  MECHANISM STUDIES',3.2,fold);txt(128,203,title,3.2)
 line((12,199),(267,199),fold)
 line((12,12),(267,12),fold);txt(12,5,'US Letter landscape | 100% | red: cut  blue dashed: score  gold: glue',2.5)
 line((225,6),(250.4,6),ink,.4)
 for x in (225,250.4):line((x,4.7),(x,7.3))
 txt(252,5,'25.4 mm',2.3);txt(266,5,str(n),2.5)
def end():c.showPage()
def shift(o,p):return (o[0]+p[0],o[1]+p[1])
def path(o,p,fill=None,stroke=None):poly([shift(o,v) for v in p],fill,stroke)
def ray(a):return (cos(a),sin(a))
def normal(v,sg):return (-sg*v[1],sg*v[0])
def pad(o,a,sg):
 n=normal(a,sg)
 return [shift(o,add(mul(a,t),mul(n,z))) for t,z in [(START,0),(END,0),(END,T),(START,T)]]
def base(x0=34.7,y0=38,h=140):
 rect(x0,y0,210,h,None,cut);mid=y0+h/2
 line((x0,mid),(x0+210,mid),fold,.32,[1.5,1])
 txt(x0+4,y0+h-6,'FRONT LEAF',2.6,fold);txt(x0+4,y0+4,'REAR LEAF',2.6,fold)
 return mid
for i,v in enumerate(V,1):
 page(i,v['name']+' V-fold | base')
 mid=base();o=(90,mid);a=v['alpha']*pi/180
 for sg in (1,-1):
  p=pad(o,(cos(a),sg*sin(a)),sg);poly(p,glue,ink)
  # Label outside the glue pad.
  txt(p[2][0]+1,p[2][1]+(2 if sg==1 else -4),'A' if sg==1 else 'B',2.7)
 c.setFillColor(color(cut));c.circle(o[0]*mm,o[1]*mm,1*mm,fill=1,stroke=0)
 txt(143,154,'O = red dot on spine',3)
 txt(143,146,'Glue backs of A and B to gold pads.',2.7)
 txt(143,138,'Match O on the separate net.',2.7)
 txt(143,70,'Net: sheet 5',3,fold)
 txt(143,62,'Score spine before mounting.',2.7)
 end()
page(5,'Four V-fold nets | cut each outline')
for v,(ox,oy) in zip(V,[(39,151),(166,151),(39,56),(166,56)]):
 o=(ox,oy);g=v['gamma']*pi/180;A=ray(g);B=ray(-g)
 def side(a,sg):
  n=normal(a,sg)
  return [mul(a,START),add(mul(a,START),mul(n,T)),
          add(mul(a,END),mul(n,T)),mul(a,END),mul(a,L)]
 upper=side(A,1);lower=side(B,-1)
 path(o,[(0,0)]+upper+[(H,0),mul(B,L)]+list(reversed(lower[:-1]))+[(0,0)],pale,cut)
 for a,sg,label in [(A,1,'A'),(B,-1,'B')]:
  n=normal(a,sg)
  path(o,[mul(a,START),mul(a,END),add(mul(a,END),mul(n,T)),add(mul(a,START),mul(n,T))],glue)
  line(shift(o,mul(a,START)),shift(o,mul(a,END)),fold,.3,[1.5,1])
  p=shift(o,add(mul(a,19),mul(n,2)));txt(p[0],p[1],label,2.5)
 line(o,shift(o,(H,0)),fold,.32,[1.5,1])
 txt(ox+2,oy-3,'O',2.5,cut)
 txt(ox-4,oy+42,v['name']+' / '+str(v['gamma']*2)+' deg net',2.8,fold)
 txt(ox+27,oy+2,'ridge',2.3)
end()
page(6,'Box tunnel | base')
mid=base(y0=18,h=180)
rect(70,mid+12,68,6,glue,ink);txt(141,mid+14,'front foot',2.8)
rect(70,mid+32,68,6,glue,ink);txt(141,mid+34,'rear foot',2.8)
rect(86,mid-18,8,6,glue,ink);txt(97,mid-17,'K foot on rear leaf',2.8)
txt(148,77,'Parts on sheet 7',3,fold);txt(148,69,'K aligns under front wall.',2.8)
end()
page(7,'Box tunnel | strip and driver')
x,y=45,39;w=68;lengths=[6,44,20,44,6];y0=y
for h,lab,fill in zip(lengths,['front foot','front wall','deck','rear wall','rear foot'],[glue,pale,'#c6dcd9',pale,glue]):
 rect(x,y,w,h,fill)
 txt(x+3,y+h/2-1,lab,2.8)
 y+=h
 if y<159:line((x,y),(x+w,y),fold,.3,[1.5,1])
rect(x,y0,w,120,None,cut)
rect(61,83,8,6,glue,ink)
txt(x,y+5,'One continuous strip',3,fold)
# K strip, from foot to top
x,y=168,63
for h,lab,fill in [(6,'',glue),(44,'',pale),(6,'',glue)]:
 rect(x,y,8,h,fill);y+=h
for yy in (69,113):line((x,yy),(x+8,yy),fold,.3,[1.5,1])
rect(x,63,8,56,None,cut)
txt(181,65,'K foot: white back to base',2.7)
txt(181,115,'K top: gold face to wall',2.7)
txt(181,92,'Free driver: 44 mm',2.7)
txt(153,147,'Front foot: gold face down.',2.8)
txt(153,139,'Rear foot: white back down.',2.8)
end()
page(8,'Two roof folds | base')
mid=base(y0=18,h=180)
for x,r in zip((53,150),ROOFS):
 rect(x,mid+r['a'],45,6,glue,ink)
 rect(x,mid-r['b']-6,45,6,glue,ink)
 txt(x,mid+32,r['name']+' roof',3,fold)
 txt(x,mid+22,'front pad',2.7)
 txt(x,mid-32,'rear pad',2.7)
end()
page(9,'Two roof folds | strips')
for x,r in zip((42,143),ROOFS):
 y=48;total=6+r['c']+r['d']+6
 for h,lab,fill in [(6,'front foot',glue),(r['c'],'front slope',pale),(r['d'],'rear slope','#c6dcd9'),(6,'rear foot',glue)]:
  rect(x,y,45,h,fill);txt(x+2,y+max(1,h/2-1),lab,2.5);y+=h
  if y<48+total-1e-5:line((x,y),(x+45,y),fold,.3,[1.5,1])
 rect(x,48,45,total,None,cut);txt(x,48+total+6,r['name'],3,fold)
txt(28,29,'Glue the gold faces down. The middle score becomes the roof ridge.',3)
end()
page(10,'Hand-set studies | accordion and arch')
# Accordion: independent fan, not driven by the book.
x,y=25,87
rect(x,y,88,45,pale,cut)
for j in range(1,4):line((x+22*j,y),(x+22*j,y+45),fold,.3,[1.5,1])
txt(25,140,'Accordion scenery strip',3,fold)
txt(25,77,'Alternate mountain / valley folds.',2.8)
txt(25,69,'Set by hand. It is not linked to the spine.',2.8)
# Open-bottom arch with two feet. Rounded arch is sampled.
x,y=155,87
outer=[(0,0),(0,20)]+[(27+27*cos(pi-pi*i/40),20+20*sin(pi-pi*i/40)) for i in range(41)]+[(54,0)]
inner=[(46,0),(46,20)]+[(27+19*cos(pi*i/40),20+13*sin(pi*i/40)) for i in range(41)]+[(8,0)]
outline=outer+[(54,-6),(46,-6)]+inner+[(8,-6),(0,-6)]
path((x,y),outline,pale,cut)
for xx in (0,46):
 rect(x+xx,y-6,8,6,glue)
 line((x+xx,y),(x+xx+8,y),fold,.3,[1.5,1])
txt(155,140,'Open-bottom arch',3,fold)
txt(155,69,'Cut the notch from the bottom first.',2.8)
txt(155,61,'Fold feet and place by hand on a spare card.',2.8)
end()
page(11,'Open-top tunnel | alternate strip')
x,y,w=45,39,68
for h,lab,fill in zip([6,44,20,44,6],
 ['front foot','front wall','deck frame','rear wall','rear foot'],
 [glue,pale,'#c6dcd9',pale,glue]):
 rect(x,y,w,h,fill)
 if lab!='deck frame':txt(x+3,y+h/2-1,lab,2.8)
 y+=h
 if y<159:line((x,y),(x+w,y),fold,.3,[1.5,1])
rect(x,39,w,120,None,cut)
rect(61,83,8,6,glue,ink)
# The opening leaves 6 mm side rails and 3 mm at both deck hinges.
rect(x+6,92,56,14,'#ffffff',cut)
txt(x+9,97,'remove',2.7,cut)
txt(150,148,'Use the base on sheet 6.',3,fold)
txt(150,138,'Use K from sheet 7.',2.8)
txt(150,128,'Cut out the white deck window.',2.8)
txt(150,118,'Keep both side rails intact.',2.8)
txt(150,108,'The deck hinges remain continuous.',2.8)
txt(45,169,'Alternate to the solid strip on sheet 7',3,fold)
end()
c.save()
print('Wrote',R/'Practice_Sheets.pdf')
