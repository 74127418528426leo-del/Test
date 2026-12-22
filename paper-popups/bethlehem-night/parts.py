"""Dimensioned original paper nets. All coordinates are millimetres, y down."""
from pathlib import Path
import math, random
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from scipy import ndimage
ROOT=Path(__file__).resolve().parent
S=6
FONT=ROOT/'assets/PlayfairDisplay_400Regular.ttf'
ITAL=ROOT/'assets/PlayfairDisplay_400Regular_Italic.ttf'
GOLD='#d4a654'; LIGHT='#ffe1a0'; INK='#13283f'; BLUE='#263f59'
VERSE='For unto you is born this day in the city of David a Saviour, which is Christ the Lord.'
def rect(x,y,w,h):return [(x,y),(x+w,y),(x+w,y+h),(x,y+h)]
def xy(p):return tuple(round(z*S) for z in p)
def font(s,italic=False):return ImageFont.truetype(str(ITAL if italic else FONT),round(s*S))
class Part:
 def __init__(self,name,w,h):
  self.name=name;self.w=w;self.h=h;self.out=rect(0,0,w,h);self.holes=[];self.folds=[]
  self.im=Image.new('RGBA',(round(w*S),round(h*S)),INK);self.d=ImageDraw.Draw(self.im)
 def poly(self,p,c):self.d.polygon([xy(q) for q in p],fill=c)
 def line(self,p,c=GOLD,w=.2):self.d.line([xy(q) for q in p],fill=c,width=max(1,round(w*S)),joint='curve')
 def dot(self,x,y,r,c=GOLD):
  self.d.ellipse((round((x-r)*S),round((y-r)*S),round((x+r)*S),round((y+r)*S)),fill=c)
 def text(self,x,y,t,s,c=LIGHT,italic=False):
  self.d.text(xy((x,y)),t,font=font(s,italic),fill=c,anchor='mm')
 def finish(self):
  m=Image.new('L',self.im.size);d=ImageDraw.Draw(m)
  d.polygon([xy(q) for q in self.out],fill=255)
  for h in self.holes:d.polygon([xy(q) for q in h],fill=0)
  self.im.putalpha(m);return self
def frame(p,x,y,w,h):
 for inset in [0,.7]:
  a=rect(x+inset,y+inset,w-2*inset,h-2*inset);p.line(a+[a[0]],GOLD,.20)
def rosette(p,x,y,r):
 pts=[(x+math.cos(i*math.pi/4)*r*(1 if i%2==0 else .24),y+math.sin(i*math.pi/4)*r*(1 if i%2==0 else .24)) for i in range(8)]
 p.poly(pts,GOLD);p.dot(x,y,r*.15,LIGHT)
def reverse_art(p):
 if p.name=='R Rear leaf':
  q=Part('Cover',260,170)
  q.poly(rect(0,0,260,170),'#142940')
  rng=random.Random(42)
  for i in range(1500):
   x=rng.uniform(2,258);y=rng.uniform(2,168)
   q.dot(x,y,rng.uniform(.035,.15),rng.choice(['#9f8250','#536780','#668092']))
  frame(q,3,3,254,164);frame(q,7,7,246,156)
  for x in [13,247]:
   for y in [13,157]:rosette(q,x,y,4)
  for r in [18,20,23,27]:
   pts=[(130+r*math.cos(t),55+r*math.sin(t)) for t in np.linspace(0,2*math.pi,120)]
   q.line(pts,GOLD,.18)
  for j in range(32):
   t=2*math.pi*j/32
   q.line([(130+23*math.cos(t),55+23*math.sin(t)),(130+26*math.cos(t),55+26*math.sin(t))],GOLD,.22)
  rosette(q,130,55,16)
  q.text(130,99,'The Birth in Bethlehem',8,LIGHT)
  q.text(130,111,'A NATIVITY IN FOLDED PAPER',3,GOLD)
  q.text(130,124,'Luke 2:11',4,LIGHT,True)
  for side in [-1,1]:
   for y in [55,138]:
    pts=[(130+side*(32+88*t),y+2*math.sin(4*math.pi*t)) for t in np.linspace(0,1,100)]
    q.line(pts,GOLD,.24)
    for t in np.linspace(.08,.95,15):
     x=130+side*(32+88*t);yy=y+2*math.sin(4*math.pi*t)
     q.poly([(x,yy),(x+side*1.3,yy-1.8),(x+side*3.5,yy-2.5),(x+side*2.3,yy-.2)],GOLD)
  return q.finish().im
 q=p.im.copy();d=ImageDraw.Draw(q)
 d.rectangle((0,0,q.width,q.height),fill='#a77b45')
 for y in range(0,q.height,3):
  d.line((0,y,q.width,y),fill=('#b68b53' if y%9==0 else '#aa814b'),width=1)
 q.putalpha(p.im.getchannel('A'));return q
def rdp(a,eps):
 if len(a)<3:return a
 v=a[-1]-a[0];den=np.dot(v,v)
 t=np.clip(((a-a[0])@v)/den,0,1) if den>0 else np.zeros(len(a))
 dist=np.linalg.norm(a-(a[0]+t[:,None]*v),axis=1);i=int(np.argmax(dist))
 if dist[i]<=eps:return a[[0,-1]]
 return np.vstack((rdp(a[:i+1],eps)[:-1],rdp(a[i:],eps)))
def contour(mask):
 # Trace the outer boundary of a connected pixel mask at 3 samples/mm.
 m=np.array(mask.resize((round(mask.width*3/S),round(mask.height*3/S)),Image.Resampling.NEAREST))>127
 m=ndimage.binary_fill_holes(m)
 labels,n=ndimage.label(m)
 if n:m=labels==np.argmax(np.bincount(labels.ravel())[1:])+1
 edges={}
 def edge(a,b):edges.setdefault(a,[]).append(b)
 h,w=m.shape
 for y,x in zip(*np.where(m)):
  if y==0 or not m[y-1,x]:edge((x,y),(x+1,y))
  if x==w-1 or not m[y,x+1]:edge((x+1,y),(x+1,y+1))
  if y==h-1 or not m[y+1,x]:edge((x+1,y+1),(x,y+1))
  if x==0 or not m[y,x-1]:edge((x,y+1),(x,y))
 loops=[]
 while edges:
  start=next(iter(edges));a=start;loop=[a]
  while a in edges:
   b=edges[a].pop()
   if not edges[a]:del edges[a]
   loop.append(b);a=b
   if a==start:break
  if len(loop)>3:loops.append(loop)
 a=np.array(max(loops,key=len),float)/3
 # Split the closed curve at its farthest point to avoid a zero chord.
 i=int(np.argmax(np.linalg.norm(a-a[0],axis=1)))
 a=np.vstack((rdp(a[:i+1],.55)[:-1],rdp(a[i:],.55)))
 return [tuple(q) for q in a[:-1]]
def silhouette(name,w,H,asset,feet,manual=None):
 p=Part(name,w,H+6)
 im=Image.open(ROOT/'assets'/asset).convert('RGBA')
 mask=Image.new('L',p.im.size);md=ImageDraw.Draw(mask)
 if manual:
  box,points=manual;im=im.crop(box)
  x0,y0,x1,y1=box
  pp=[((x-x0)/(x1-x0)*w,(y-y0)/(y1-y0)*(H-3)) for x,y in points]
  md.polygon([xy(q) for q in pp],fill=255)
 else:
  box=im.getchannel('A').point(lambda v:255 if v>100 else 0).getbbox();im=im.crop(box)
 im=im.resize((round(w*S),round((H-3)*S)),Image.Resampling.LANCZOS)
 p.im.paste(im,(0,0));p.d=ImageDraw.Draw(p.im)
 if not manual:mask.paste(im.getchannel('A').point(lambda v:255 if v>105 else 0),(0,0))
 md.rectangle((0,round((H-3)*S),round(w*S),round(H*S)),fill=255)
 p.poly(rect(0,H-3,w,3),'#77502e')
 p.line([(0,H-2.4),(w,H-2.4)],GOLD,.25)
 for a,b in feet:
  md.rectangle((round(a*S),round(H*S),round(b*S),round((H+6)*S)),fill=255)
  p.poly(rect(a,H,b-a,6),GOLD);p.folds.append([(a,H),(b,H)])
  p.text((a+b)/2,H+3,'G',1.5,INK)
 p.out=contour(mask);return p.finish()
FAMILY_POINTS=[(90,930),(115,885),(190,810),(245,730),(290,650),(330,565),(350,480),(390,395),(425,320),(480,253),(540,187),(600,145),(647,138),(684,150),(715,180),(730,208),(739,189),(742,155),(756,116),(785,92),(826,75),(875,74),(925,87),(965,110),(1010,150),(1050,207),(1090,253),(1120,320),(1150,400),(1180,490),(1200,575),(1230,660),(1280,746),(1340,810),(1410,853),(1460,884),(1480,920),(1460,947),(1360,953),(1230,954),(1080,961),(950,972),(800,979),(660,984),(500,978),(350,967),(220,955),(130,946)]
def backdrop():
 p=Part('B Bethlehem',236,121)
 im=Image.open(ROOT/'assets/Bethlehem.png').convert('RGBA').resize((236*S,115*S),Image.Resampling.LANCZOS)
 p.im.paste(im,(0,0));p.d=ImageDraw.Draw(p.im)
 p.out=[(0,0),(236,0),(236,115),(222,115),(222,121),(214,121),(214,115),(22,115),(22,121),(14,121),(14,115),(0,115)]
 for a,b in [(14,22),(214,222)]:
  p.poly(rect(a,115,b-a,6),GOLD);p.folds.append([(a,115),(b,115)])
  p.text((a+b)/2,118,'G',2,INK)
 return p.finish()
def floor(side,configs):
 p=Part('F Front leaf' if side==0 else 'R Rear leaf',260,170)
 def label(x,y,t,sz,c,italic=False):
  if side==0:p.text(x,y,t,sz,c,italic);return
  layer=Image.new('RGBA',p.im.size)
  ImageDraw.Draw(layer).text(xy((x,y)),t,font=font(sz,italic),fill=c,anchor='mm')
  # Reflect about the label's own baseline region, keeping its location.
  box=layer.getbbox()
  if box:
   tile=layer.crop(box).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
   p.im.alpha_composite(tile,(box[0],box[1]));p.d=ImageDraw.Draw(p.im)

 p.poly(rect(0,0,260,170),'#19324b' if side==0 else '#10263d')
 rng=random.Random(29+side)
 for _ in range(1850):
  x=rng.uniform(2,258);y=rng.uniform(2,168)
  p.dot(x,y,rng.uniform(.045,.15),rng.choice(['#a88c58','#35506a','#6d755f']))
 frame(p,2,2,256,166);frame(p,5,5,250,160)
 for x in [10,250]:
  for y in [10,160]:rosette(p,x,y,3.5)
 # Subtle gold terrain lines across the ground, kept clear of the verse.
 if side==0:
  for j in range(4):
   pts=[(x,113+j*2+1.6*math.sin(x/13+j)) for x in np.linspace(8,252,100)]
   p.line(pts,'#647778',.15)
  # Mirrored vines and leaves illuminate the unoccupied forecourt.
  for side in [-1,1]:
   for row in [0,1]:
    pts=[]
    for t in np.linspace(0,1,100):
     x=130+side*(9+108*t);y=146+row*9+2.8*math.sin(t*math.pi*3+row)
     pts.append((x,y))
    p.line(pts,'#bd9554',.28)
    for t in np.linspace(.12,.94,15):
     x=130+side*(9+108*t);y=146+row*9+2.8*math.sin(t*math.pi*3+row)
     for flip in [-1,1]:
      p.poly([(x,y),(x+side*1.2,y+flip*1.8),(x+side*3.6,y+flip*2.6),(x+side*2.5,y+flip*.5)],'#a98b54')
  rosette(p,130,151,6)
  p.text(130,165,'BETHLEHEM  ·  JUDEA',2.2,GOLD)
 else:
  label(130,133,'GLORY TO GOD IN THE HIGHEST',3.6,LIGHT,True)
  label(130,142,'Luke 2:14',2.8,GOLD)
 for cfg in configs:
  name,cx,w,H,b,s,d,xx=cfg
  if s==side:
   feet=FEET[name]
   for u,v in feet:
    x=130+cx-w/2+u;y=b
    p.poly(rect(x,y,v-u,6),'#786043');p.line(rect(x,y,v-u,6)+[rect(x,y,v-u,6)[0]],GOLD,.23)
    label(x+(v-u)/2,y+3,name,2,LIGHT)
  else:
   a=d*b/(d+2*b)
   for j,x in enumerate(xx):
    p.poly(rect(130+x-2,a,4,5),'#786043');p.line(rect(130+x-2,a,4,5)+[ (130+x-2,a)],GOLD,.23)
    label(130+x,a+2.5,name+str(j+1),1.45,LIGHT)
 p.folds=[];return p.finish()
def link(name,L):
 p=Part(name,4,L+10)
 p.poly(rect(0,0,4,L+10),'#755333')
 p.poly(rect(.5,5,3,L),'#4a382c')
 for y in np.arange(7,L+4,3):p.line([(.7,y),(3.3,y+1.3)],'#846547',.15)
 for y in [5,L+5]:p.folds.append([(0,y),(4,y)])
 p.text(2,2.5,'G',1.7,INK);p.text(2,L+7.5,'G',1.7,INK)
 return p.finish()
def star():
 R=9;p=Part('T Folded star',24,18)
 cx=12;cy=9
 pts=[(cx+math.cos(i*math.pi/8)*(R if i%2==0 else 2.4),cy+math.sin(i*math.pi/8)*(R if i%2==0 else 2.4)) for i in range(16)]
 # The flat ends provide 1.8 mm wide glue hinges.
 pts[0]=(21,8.1);pts.insert(1,(21,9.9))
 # leftmost tip is at index 9 after insertion
 pts[9]=(3,9.9);pts.insert(10,(3,8.1))
 p.out=pts[:1]+[(24,8.1),(24,9.9),(21,9.9)]+pts[2:10]+[(0,9.9),(0,8.1),(3,8.1)]+pts[11:]
 for a,b in zip(pts,pts[1:]+pts[:1]):p.poly([(cx,cy),a,b],LIGHT if pts.index(a)%2==0 else GOLD)
 p.poly(rect(0,8.1,3,1.8),GOLD);p.poly(rect(21,8.1,3,1.8),GOLD)
 p.folds=[[(3,8.1),(3,9.9)],[(12,0),(12,18)],[(21,8.1),(21,9.9)]]
 return p.finish()
def pillar(name):
 # A shallow V folds out from the printed wall. Two long side tabs attach it.
 p=Part(name,12,93)
 p.poly(rect(0,0,12,93),'#8c6338')
 p.poly(rect(2,0,4,93),'#bb8750');p.poly(rect(6,0,4,93),'#8d5931')
 for x in [2.2,3.2,4.3,5.4,6.6,7.7,8.8,9.8]:
  p.line([(x,7),(x,86)],'#e5b76d' if x<6 else '#b88849',.23)
 for y in [1,4,8,14,78,84,88,91]:
  p.poly(rect(2,y,8,1.1),GOLD)
  p.line([(2,y+1.2),(10,y+1.2)],'#634027',.25)
 for y in np.arange(20,77,7):
  p.poly([(6,y-2),(7,y),(6,y+2),(5,y)],LIGHT)
  p.dot(6,y,.35,'#8b542a')
 for x in [1,11]:
  p.line([(x,1),(x,92)],LIGHT,.18)
 p.folds=[[(2,0),(2,93)],[(6,0),(6,93)],[(10,0),(10,93)]]
 return p.finish()
FEET={'B':[(14,22),(214,222)],'H':[(26,32),(96,102)],
      'S':[(20,26)],'M':[(20,26)],'V':[(9,15),(205,211)]}
def verse_panel():
 w=220;H=24;p=Part('V Raised verse',w,H+6)
 p.out=[(0,2),(2,0),(218,0),(220,2),(220,24),(211,24),(211,30),(205,30),(205,24),
        (15,24),(15,30),(9,30),(9,24),(0,24)]
 p.poly(rect(0,0,w,H),'#ead3a1')
 rng=random.Random(14)
 for i in range(1100):
  x=rng.uniform(1,219);y=rng.uniform(1,23)
  p.dot(x,y,rng.uniform(.025,.075),rng.choice(['#c6a471','#f5dfb5']))
 frame(p,1,1,218,22)
 for x in [16,204]:rosette(p,x,12,2.6)
 p.text(110,6,'For unto you is born this day in the city of David a Saviour,',3.6,INK,True)
 p.text(110,12.1,'which is Christ the Lord.',3.6,INK,True)
 p.text(110,18.3,'LUKE 2:11  ·  KING JAMES VERSION',2.25,'#69451f')
 for a,b in FEET['V']:
  p.poly(rect(a,24,b-a,6),GOLD);p.text((a+b)/2,27,'G',1.8,INK)
  p.folds.append([(a,24),(b,24)])
 return p.finish()
def scroll_end(name):
 p=Part(name,10,20)
 p.poly(rect(0,0,10,20),'#ba8e4d')
 p.poly(rect(1.5,0,3.5,20),'#e9ce96');p.poly(rect(5,0,3.5,20),'#ab7841')
 for x in [2,2.7,3.5,4.3,5.7,6.4,7.2,8]:
  p.line([(x,1),(x,19)],LIGHT if x<5 else '#80572f',.16)
 for y in [1,3,17,19]:
  p.line([(1.5,y),(8.5,y)],GOLD,.38)
 p.folds=[[(1.5,0),(1.5,20)],[(5,0),(5,20)],[(8.5,0),(8.5,20)]]
 return p.finish()
