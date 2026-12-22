"""Original dimensioned paper nets. Coordinates are millimetres, y down."""
from PIL import Image,ImageDraw,ImageFont,ImageFilter,ImageChops
import numpy as np, math, random
from pathlib import Path
ROOT=Path(__file__).resolve().parent
S=6
GOLD='#d6ae64'; PALE='#f6df9e'; DARK='#183e47'
FONT=ROOT/'assets'/'PlayfairDisplay_400Regular.ttf'
ITAL=ROOT/'assets'/'PlayfairDisplay_400Regular_Italic.ttf'
THEMES=[
 ('Jasper','#916c50','#4b7566'),('Sapphire','#33568c','#477c9d'),
 ('Chalcedony','#729ca0','#3f7478'),('Emerald','#28735b','#509570'),
 ('Sardonyx','#985c49','#c79567'),('Sardius','#a94d3f','#78474c'),
 ('Chrysolite','#a48a40','#7e8642'),('Beryl','#4c917f','#579997'),
 ('Topaz','#ba8644','#a99051'),('Chrysoprasus','#6d9857','#719f74'),
 ('Jacinth','#b46845','#9e595b'),('Amethyst','#73588e','#886e9b')]
PHRASES=['In the midst','of the street of it,','and on either side','of the river,',
 'was there the tree','of life, which bare','twelve manner of fruits,',
 'and yielded her fruit','every month:','and the leaves of the tree',
 'were for the healing','of the nations.']
VERSE='In the midst of the street of it, and on either side of the river, was there the tree of life, which bare twelve manner of fruits, and yielded her fruit every month: and the leaves of the tree were for the healing of the nations.'
def rect(x,y,w,h):return [(x,y),(x+w,y),(x+w,y+h),(x,y+h)]
def circ(x,y,r,n=24):return [(x+r*math.cos(t),y+r*math.sin(t)) for t in np.linspace(0,2*math.pi,n,endpoint=False)]
def arch(x,b,w,h,n=12):
 r=w/2;sp=b+h-r
 return [(x-r,b),(x+r,b),(x+r,sp)]+[(x+r*math.cos(t),sp+r*math.sin(t)) for t in np.linspace(0,math.pi,n+1)]
def font(sz,italic=False):
 try:return ImageFont.truetype(str(ITAL if italic else FONT),round(sz*S))
 except:return ImageFont.truetype('DejaVuSerif.ttf',round(sz*S))
def xy(p):return tuple(round(q*S) for q in p)
class Part:
 def __init__(self,name,w,h):
  self.name=name;self.w=w;self.h=h;self.out=rect(0,0,w,h);self.holes=[];self.folds=[]
  self.im=Image.new('RGBA',(round(w*S),round(h*S)),DARK);self.d=ImageDraw.Draw(self.im)
 def poly(self,p,c):self.d.polygon([xy(q) for q in p],fill=c)
 def line(self,p,c,w=.22):self.d.line([xy(q) for q in p],fill=c,width=max(1,round(w*S)),joint='curve')
 def ellipse(self,x,y,r,c,outline=None,w=.18):
  self.d.ellipse((round((x-r)*S),round((y-r)*S),round((x+r)*S),round((y+r)*S)),fill=c,outline=outline,width=max(1,round(w*S)))
 def text(self,x,y,t,sz,c=PALE,italic=False):
  self.d.text(xy((x,y)),t,font=font(sz,italic),fill=c,anchor='mm',stroke_width=0)
 def finish(self):
  m=Image.new('L',self.im.size);d=ImageDraw.Draw(m)
  d.polygon([xy(p) for p in self.out],fill=255)
  for h in self.holes:d.polygon([xy(p) for p in h],fill=0)
  self.im.putalpha(m);return self
def illuminated(p,box,opacity=.5):
 x,y,w,h=box
 im=Image.open(ROOT/'assets'/'Illumination.jpg').convert('RGBA')
 # Crop a portion of the original illumination, preserving fine gold linework.
 im=im.resize((round(w*S),round(h*S)),Image.Resampling.LANCZOS)
 im.putalpha(round(255*opacity));p.im.alpha_composite(im,(round(x*S),round(y*S)));p.d=ImageDraw.Draw(p.im)
def rosette(p,x,y,r,col=GOLD,n=8):
 p.ellipse(x,y,r,'#254b4d',col,.20)
 for j in range(n):
  t=2*math.pi*j/n;u=np.array([math.cos(t),math.sin(t)]);v=np.array([-u[1],u[0]])
  pts=[np.array([x,y])+u*r*.12,np.array([x,y])+u*r*.57+v*r*.16,
       np.array([x,y])+u*r*.88,np.array([x,y])+u*r*.57-v*r*.16]
  p.poly(pts,col)
 p.ellipse(x,y,r*.16,PALE)
def frame(p,x,y,w,h,col=GOLD):
 for k in [0,.7]:
  a=rect(x+k,y+k,w-2*k,h-2*k);p.line(a+[a[0]],col,.18)
def wrap_words(t,limit=19):
 lines=[];s=''
 for w in t.split():
  q=(s+' '+w).strip()
  if len(q)>limit and s:lines.append(s);s=w
  else:s=q
 if s:lines.append(s)
 return lines
BAYS=[12,29,46,63,80,97]
def wall(g,row):
 name='G%02d-W%d'%(g+1,row+1);last=row==5;first=row==0
 H=80 if last else 40;top=0 if last else 5;w=62 if first else 56
 p=Part(name,w,top+H+6)
 def P(x,h):return (x,top+H-h)
 def hp(poly):return [P(x,h) for x,h in poly]
 col,col2=THEMES[g][1:];p.poly(rect(0,0,w,p.h),col)
 if last:illuminated(p,(0,0,56,40),.34)
 for h in np.arange(0,40,.65):
  p.line([P(0,h),P(56,h)],col2 if int(h*10)%3==0 else col,.30)
 for h in np.arange(2,40,3.8):
  p.line([P(0,h),P(56,h)],'#a9915d',.18)
  for x in np.arange(2+((int(h)*3)%5),56,6.5):
   p.line([P(x,h),P(x,h+3.5)],'#c1a36a',.14)
 for x in [0.6,17.2,37.4,54.4]:
  p.poly(hp(rect(x,0.5,1.1,38.5)),GOLD)
  for h in np.arange(2,39,2.4):p.line([P(x,h),P(x+1.1,h+.7)],PALE,.18)
 if last:
  # High paired towers and a pointed central crown.
  p.poly(hp(rect(11,42,34,13)),'#173e44');frame(p,11,top+H-55,34,13)
  ls=wrap_words(PHRASES[g],19)
  for j,s in enumerate(ls):p.text(28,top+H-49+(j-(len(ls)-1)/2)*3.2,s,2.35,PALE,True)
  p.text(28,top+H-43.5,'GATE %02d'%(g+1),1.25,PALE)
  for x in [5,51]:rosette(p,x,top+H-48,2.6,PALE)
  t=1 if g%3==0 else 0
  crest=[(0,62),(0,73),(2,73),(5,80),(8,73),(10,73),(10,65),
   (12,65),(12,67+t),(16,71+t),(20,65),(23,65),(25,70),
   (28,76),(31,70),(33,65),(36,65),(40,71+t),(44,67+t),
   (44,65),(46,65),(46,73),(48,73),(51,80),(54,73),(56,73),(56,0)]
  p.out=hp([(0,0)]+crest)+[(56,top+H+6),(0,top+H+6)]
  for x in [5,51]:
   p.holes.append(hp(arch(x,58,4,10,12)))
   p.holes.append(hp(arch(x,71,1.6,3,8)))
  for x in [16,40]:p.holes.append(hp(arch(x,58,3.2,6,10)))
  p.holes.append(hp(arch(28,58,5.0,10,12)))
  for x in [0.6,10.1,21.4,33.5,45,54.4]:
   p.line([P(x,55),P(x,68)],GOLD,.35)
  p.line(hp(crest[:-1]),PALE,.45)
 else:
  p.out=[(0,0),(56,0),(56,top),(w,top),(w,top+6),(56,top+6),
         (56,top+H+6),(0,top+H+6)] if first else rect(0,0,56,p.h)
  p.folds += [[(0,5),(56,5)]]
 p.poly(rect(0,top+H,56,6),GOLD)
 if not last:p.poly(rect(0,0,56,5),GOLD)
 p.folds.append([(0,top+H),(56,top+H)])
 for x in [4.1,9,13.9,42.1,47,51.9]:
  for h in [2.5,10.5,18.5,26.5]:
   p.holes.append(hp(arch(x,h,3.25,5.9,10)))
   p.line(hp(arch(x,h-.35,4.1,6.8,10))+[P(x-2.05,h-.35)],GOLD,.20)
 gates=[(28,1,16,27)] if last else [(22.7,1,4.7,23),(28,1,4.7,26),(33.3,1,4.7,23)]
 for x,b,ww,hh in gates:
  p.holes.append(hp(arch(x,b,ww,hh,16)))
  p.line(hp(arch(x,b-.3,ww+1,hh+.9,16)),PALE,.25)
 for x in np.arange(3,54,5):
  p.holes.append(hp(circ(x,37,1,12)));p.ellipse(*P(x,37),1.4,col2,GOLD,.19)
 for x in [18.5,37.5]:
  for h in [7,15,23,31]:p.poly(hp([(x,h-1),(x+.65,h),(x,h+1),(x-.65,h)]),PALE)
 if first:
  p.poly(hp(rect(56,34,6,6)),GOLD)
  p.poly(hp(rect(16.5,20,3.2,3)),GOLD)
 return p.finish()
def deck(g):
 p=Part('G%02d-DECK'%(g+1),56,91);p.poly(rect(0,0,56,91),THEMES[g][2])
 illuminated(p,(0,0,56,85),.36)
 for y in range(0,85,17):
  p.holes.append([(7,y+5),(49,y+5),(50,y+6),(50,y+12),(49,y+13),(7,y+13),(6,y+12),(6,y+6)])
  p.line([(5,y+4),(51,y+4),(51,y+14),(5,y+14),(5,y+4)],PALE,.35)
  p.line([(0,y),(56,y)],GOLD,.4)
 p.poly(rect(0,85,56,6),GOLD);p.folds=[[(0,85),(56,85)]]
 frame(p,1,1,54,83)
 return p.finish()
def driver(g):
 p=Part('G%02d-DRIVER'%(g+1),6,52);p.poly(rect(0,0,6,52),GOLD)
 for y in np.arange(6,46,1):p.line([(1,y),(5,y+.3)],'#ac8e55',.2)
 p.folds=[[(0,6),(6,6)],[(0,46),(6,46)]]
 return p.finish()
def tree():
 p=Part('TREE',120,124);O=np.array([60.,8.]);C=O+[0,110];g=math.radians(65);L=52
 A=O+L*np.array([math.sin(g),math.cos(g)]);B=O+L*np.array([-math.sin(g),math.cos(g)])
 tabs=[]
 for sign in [1,-1]:
  d=np.array([sign*math.sin(g),math.cos(g)]);n=np.array([sign*math.cos(g),-math.sin(g)])
  q=[O+3*d,O+26*d,O+26*d+6*n,O+3*d+6*n];tabs.append(q)
  p.poly(q,GOLD);p.folds.append([q[0],q[1]])
 # A scalloped, spreading crown and open trunk, mirrored across the central fold.
 edge=[(107.1,30),(89,25),(77,23),(75,34),(87,39),(98,39),
       (106,44),(111,51),(109,56),(116,61),(115,70),(109,76),
       (113,84),(109,93),(100,96),(96,104),(88,108),(79,106),
       (74,113),(67,112),(63,117),(60,118)]
 left=[(120-x,y) for x,y in edge]
 p.out=[O,tabs[0][0],tabs[0][3],tabs[0][2],tabs[0][1],A,*edge[1:],
        *reversed(left[:-1]),tabs[1][1],tabs[1][2],tabs[1][3],tabs[1][0]]
 p.poly(p.out,'#1d563d')
 p.poly([(60,8),(60,118),*reversed(left[:-1])],'#286348')
 rng=random.Random(55)
 for sign in [1,-1]:
  def q(x,y):return (60+sign*x,y)
  p.line([q(0,8),q(1,27),q(0,54),q(0,108)],GOLD,1.6)
  for j in range(12):
   y=41+j*5.5; reach=37*math.sin(math.pi*(j+2)/16)
   p.line([q(0,24+j*5),q(reach*.47,y-4),q(reach,y+3)],GOLD,.50)
   for k in range(3):
    x=reach*(.40+k*.24)
    p.line([q(x,y-2),q(x+3,y+3),q(x+6,y+5)],PALE,.22)
  for j in range(600):
   x=rng.uniform(1.5,52);y=rng.uniform(38,115)
   xx,yy=q(x,y)
   p.poly([(xx-.65,yy),(xx-.12,yy-1.05),(xx+.75,yy-.5),(xx+.2,yy+.7)],
          rng.choice(['#70a265','#9bae70','#d1bd75','#4b8558']))
  for j,(x,y) in enumerate([(23,49),(41,60),(17,70),(38,81),(20,94),(7,105)]):
   x,y=q(x,y);col=THEMES[(j+(0 if sign==1 else 6))%12][1]
   p.ellipse(x,y,2.15,col,PALE,.35);p.ellipse(x-.6,y-.7,.50,'#fff0c4')
   p.line([(x-1,y-2),(x,y-2.9),(x+1,y-2)],GOLD,.3)
  for x,y in [(12,45),(34,54),(46,66),(30,76),(42,89),(22,102)]:
   x,y=q(x,y);p.holes.append([(x-.45,y),(x,y-1),(x+.45,y),(x,y+1)])
 p.line([O,C],PALE,.7);p.folds.append([O,C]);return p.finish(),[O,A,B,C]
CENTERS=[-205,-135,-65,65,135,205,205,135,65,-65,-135,-205]
def floor(rear=False):
 p=Part('REAR' if rear else 'FRONT',480,180)
 # Pearl ground, tiled courts, and fine mineral grain.
 p.poly(rect(0,0,480,180),'#d2c69f')
 illuminated(p,(0,0,480,180),.22)
 rng=random.Random(121+int(rear))
 for x in np.arange(0,480,3):
  for y in np.arange(0,180,3):
   if rng.random()<.20:
    p.line([(x+.3,y+.5),(x+1.6,y+.7)],rng.choice(['#c3b58c','#e7d5a8','#cbbd92']),.13)
 for x in np.arange(0,481,6):
  p.line([(x,0),(x,180)],'#aa9b72',.15)
 for y in np.arange(0,181,6):
  p.line([(0,y),(480,y)],'#aa9b72',.15)
 # Radiating forecourts and individual gate medallions.
 centers=[-205,-135,-65,65,135,205]
 for j,c in enumerate(centers):
  x=c+240;g=CENTERS.index(c,6) if rear else CENTERS.index(c,0,6);col=THEMES[g][1]
  for r in [8,10,13,16,19,22,25]:
   pts=[(x+r*math.cos(t),150+r*.60*math.sin(t)) for t in np.linspace(0,math.tau,97)]
   p.line(pts,GOLD if r%2 else '#8d805d',.25)
  rosette(p,x,150,5,col,12)
  for b in BAYS:
   frame(p,x-28,b-6,56,6,'#9d895a')
   p.poly(rect(x-28,b-6,56,6),'#ad985e')
   p.line([(x-28,b-6),(x+28,b-6)],PALE,.3)
   if not rear:p.text(x-25,b-2.5,'%02d'%(g+1),1.4,DARK)
   else:
    tmp=Image.new('RGBA',(8*S,5*S));d=ImageDraw.Draw(tmp)
    d.text((4*S,2.5*S),'%02d'%(g+1),font=font(1.4),fill=DARK,anchor='mm')
    tmp=tmp.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    p.im.alpha_composite(tmp,(round((x-29)*S),round((b-5)*S)))
  # Opposite-leaf driver tabs outside the walls.
  xx=x+31 if rear else x-31
  p.poly(rect(xx-3,12,6,6),'#aa965d')
 # The crystal river runs along the book spine on both leaves.
 for y in np.arange(0,10,.25):
  c=(int(38+5*y),int(120+3*y),int(136+2*y))
  p.line([(0,y),(480,y)],c,.3)
 for j in range(620):
  x=rng.uniform(1,478);y=rng.uniform(.5,9.5)
  p.line([(x,y),(x+rng.uniform(.5,3),y)],rng.choice(['#9ed4cb','#70b3b4','#d4e7bd']),.17)
 p.line([(0,10),(480,10)],GOLD,.65)
 # Pleat feet on the river bank, opposite the first wall's marked strip.
 sg=-1 if rear else 1
 for c in centers:
  x=c+240+sg*(16.5-28)
  p.poly(rect(min(x,x+sg*3.2),1,3.2,3),GOLD)

 # The Tree of Life has one tab on each leaf.
 a=math.radians(18);d=np.array([math.cos(a),math.sin(a)]);n=np.array([-math.sin(a),math.cos(a)])
 q=[np.array([206,0])+d*t+n*v for t,v in [(3,0),(26,0),(26,6),(3,6)]]
 p.poly(q,'#ac985f');p.line(q+[q[0]],PALE,.3)
 # Two banks of inlaid ornament, with a legible verse on the front leaf.
 if not rear:
  p.poly(rect(127,141,226,35),'#183e47');frame(p,128,142,224,33)
  p.text(240,146,'THE TREE OF LIFE',3.0,PALE)
  lines=['In the midst of the street of it, and on either side of the river,',
   'was there the tree of life, which bare twelve manner of fruits,',
   'and yielded her fruit every month: and the leaves of the tree',
   'were for the healing of the nations.']
  for i,s in enumerate(lines):p.text(240,151.5+i*4.5,s,3.15,PALE,True)
  p.text(240,172.5,'REVELATION 22:2  /  KJV',2.0,PALE)
 else:
  for x in range(20,480,40):rosette(p,x,165,7,THEMES[(x//40)%12][1],12)
 # Fine ruled edges.
 p.line(rect(1,1,478,178)+[(1,1)],GOLD,.45)
 return p.finish()

def skywalk(i):
 p=Part('SKY%02d'%(i+1),22,5);p.poly(rect(0,0,22,5),GOLD)
 p.poly(rect(4,0,14,5),'#347c7b')
 for x in np.arange(4.5,18,1):p.line([(x,.5),(x+.4,4.5)],PALE,.18)
 p.folds=[]
 return p.finish()

def accordion(i):
 p=Part('G%02d-ACCORDION'%(i+1),3.2,34)
 p.poly(rect(0,0,3.2,34),'#467b69')
 for y in range(3,32,2):
  p.line([(0,y),(3.2,y+.6)],GOLD,.18)
 p.poly(rect(0,0,3.2,3),GOLD);p.poly(rect(0,31,3.2,3),GOLD)
 p.folds=[[(0,y),(3.2,y)] for y in [3,10,17,24,31]]
 return p.finish()
def reverse_art(p):
 """Ink for the reverse face, in the same material coordinates as the front."""
 import copy
 q=copy.copy(p);q.im=p.im.copy();q.d=ImageDraw.Draw(q.im)
 if p.name.endswith('-W6'):
  q.poly(rect(11,25,34,13),'#21474a');frame(q,11,25,34,13)
  for x in [17,24.3,31.7,39]:rosette(q,x,31.5,2.7,GOLD,8)
 elif p.name=='FRONT':
  q.poly(rect(127,141,226,35),'#245356');frame(q,128,142,224,33)
  for x in range(139,349,14):rosette(q,x,158.5,5,GOLD,8)
 q.im.putalpha(p.im.getchannel('A'))
 return q.im
