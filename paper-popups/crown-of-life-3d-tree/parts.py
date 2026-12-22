"""Original dimensioned paper nets. Coordinates are millimetres, y down."""
from PIL import Image,ImageDraw,ImageFont,ImageFilter,ImageChops,ImageEnhance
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
def unit2(v):return v/np.linalg.norm(v)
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
FRUIT_POS=[(22,75),(42,83),(13,92),(33,101),(18,108),(6,111)]
BOUGH_SITES=[
 [(9,50,.80,.60),(27,62,.94,.34),(46,73,.85,.53)],
 [(8,43,.65,.76),(16,56,.85,.53),(31,65,.92,.39),(45,89,.72,.69),(18,101,.55,.84)],
 [(10,45,.70,.71),(25,61,.90,.44),(42,79,.85,.53),(19,96,.55,.84)]]
def tree(with_fruit=True,layer=0):
 p=Part('TREE',120,124);O=np.array([60.,8.]);C=O+[0,110];g=math.radians(65);L=52
 A=O+L*np.array([math.sin(g),math.cos(g)]);B=O+L*np.array([-math.sin(g),math.cos(g)])
 tabs=[]
 for sign in [1,-1]:
  d=np.array([sign*math.sin(g),math.cos(g)]);n=np.array([sign*math.cos(g),-math.sin(g)])
  q=[O+3*d,O+8*d,O+8*d+4*n,O+3*d+4*n];tabs.append(q)
  p.poly(q,GOLD);p.folds.append([q[0],q[1]])
 # A scalloped, spreading crown and open trunk, mirrored across the central fold.
 edge=[(69,23),(67,34),(68,42),(72,47),(79,50),(85,56),(89,62),
       (97,63),(104,67),(109,72),(115,76),(116,84),(111,90),
       (114,96),(110,103),(102,106),(98,113),(91,116),(83,114),
       (77,119),(70,121),(65,118),(60,120)]
 left=[(120-x,y) for x,y in edge]
 p.out=[O,tabs[0][0],tabs[0][3],tabs[0][2],tabs[0][1],*edge,
        *reversed(left[:-1]),tabs[1][1],tabs[1][2],tabs[1][3],tabs[1][0]]
 p.poly(p.out,'#20583d')
 p.poly([(60,8),(60,120),*reversed(left[:-1])],'#32694b')
 rng=random.Random(55)
 for sign in [1,-1]:
  def q(x,y):return (60+sign*x,y)
  # Tapered trunk, branching limbs and fine bark ridges.
  p.poly([q(0,8),q(7,20),q(5,35),q(4,48),q(13,60),q(6,58),q(0,75)],'#745232')
  for j in range(5):
   p.line([q(j*.9,12+j),q(1+j*.7,28),q(j*.7,43),q(j*.5,57)],GOLD,.24)
  limbs=[[(2,38),(8,52),(20,63),(34,71)],
         [(3,45),(12,62),(27,77),(48,82)],
         [(2,53),(8,72),(18,85),(35,99)],
         [(1,62),(5,82),(10,99),(19,113)],
         [(3,70),(7,88),(9,105),(8,117)]]
  for limb in limbs:
   pts=[q(x,y) for x,y in limb];p.line(pts,'#78563b',1.5);p.line(pts,GOLD,.48)
   for x,y in limb[1:]:
    p.line([q(x,y),q(x+3,y+5),q(x+6,y+7)],PALE,.20)
  # Small overlapping leaf sprays follow the ends of the limbs.
  clusters=[(13,67),(24,70),(38,75),(49,82),(44,95),(34,103),
            (20,112),(8,115),(11,94),(22,87),(30,81),(8,78)]
  for cx,cy in clusters:
   for j in range(18):
    x=cx+rng.gauss(0,3.2);y=cy+rng.gauss(0,2.6)
    xx,yy=q(x,y);a=rng.uniform(-1.2,1.2)
    d=np.array([math.sin(a),math.cos(a)]);n=np.array([-d[1],d[0]])
    c=np.array([xx,yy]);L=rng.uniform(1.25,2.1);W=L*.39
    shape=[c-d*L,c-d*L*.45+n*W,c+d*L*.30+n*W*.85,c+d*L,
           c+d*L*.30-n*W*.85,c-d*L*.45-n*W]
    p.poly(shape,rng.choice(['#4b9258','#6caa62','#86b76a','#a8c574','#36774d']))
    p.line([c-d*L*.8,c+d*L*.8],'#c9c984',.13)
  for j,(x,y) in enumerate(FRUIT_POS if with_fruit else []):
   x,y=q(x,y)
   for dx,dy in [(-1,-1),(1,-1),(-1,1),(1,1)]:
    p.line([(x+dx*3,y+dy*4),(x+dx*4,y+dy*4),(x+dx*4,y+dy*3)],GOLD,.25)
  # Open spaces between the main limbs.
  for x,y,dx,dy in [(9,54,1.2,3.5),(17,61,1.4,3),(6,68,1,3)]:
   x,y=q(x,y);p.holes.append([(x-dx,y),(x,y-dy),(x+dx,y),(x,y+dy)])
 for sign in [1,-1]:
  for dx,y,vx,vy in BOUGH_SITES[layer]:
   anchor=np.array([60+sign*dx,y]);v=unit2(np.array([sign*vx,vy]));u=np.array([sign*v[1],-abs(v[0])])
   q=[anchor-u*t-v*w for t,w in [(0,0),(5,0),(5,5),(0,5)]]
   p.poly(q,'#bda369');p.line(q+[q[0]],PALE,.22)
 p.line([O,C],PALE,.7);p.folds.append([O,C]);return p.finish(),[O,A,B,C]
CENTERS=[-225,-155,-85,85,155,225,225,155,85,-85,-155,-225]
def floor(rear=False):
 p=Part('REAR' if rear else 'FRONT',520,180)
 # Pearl ground, tiled courts, and fine mineral grain.
 p.poly(rect(0,0,520,180),'#d2c69f')
 illuminated(p,(0,0,520,180),.22)
 rng=random.Random(121+int(rear))
 for x in np.arange(0,520,3):
  for y in np.arange(0,180,3):
   if rng.random()<.20:
    p.line([(x+.3,y+.5),(x+1.6,y+.7)],rng.choice(['#c3b58c','#e7d5a8','#cbbd92']),.13)
 for x in np.arange(0,521,6):
  p.line([(x,0),(x,180)],'#aa9b72',.15)
 for y in np.arange(0,181,6):
  p.line([(0,y),(520,y)],'#aa9b72',.15)
 # Radiating forecourts and individual gate medallions.
 centers=[-225,-155,-85,85,155,225]
 for j,c in enumerate(centers):
  x=c+260;g=CENTERS.index(c,6) if rear else CENTERS.index(c,0,6);col=THEMES[g][1]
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
  p.line([(0,y),(520,y)],c,.3)
 for j in range(620):
  x=rng.uniform(1,518);y=rng.uniform(.5,9.5)
  p.line([(x,y),(x+rng.uniform(.5,3),y)],rng.choice(['#9ed4cb','#70b3b4','#d4e7bd']),.17)
 p.line([(0,10),(520,10)],GOLD,.65)
 # Pleat feet on the river bank, opposite the first wall's marked strip.
 sg=-1 if rear else 1
 for c in centers:
  x=c+260+sg*(16.5-28)
  p.poly(rect(min(x,x+sg*3.2),1,3.2,3),GOLD)

 # Three nested V-folds, each anchored on both leaves.
 a=math.radians(25);d=np.array([math.cos(a),math.sin(a)]);n=np.array([-math.sin(a),math.cos(a)])
 for root,scale in TREE_LAYERS:
  q=[np.array([260+root,0])+d*t*scale+n*v*scale for t,v in [(3,0),(8,0),(8,4),(3,4)]]
  p.poly(q,'#ac985f');p.line(q+[q[0]],PALE,.3)
 # Two banks of inlaid ornament, with a legible verse on the front leaf.
 if not rear:
  p.poly(rect(147,141,226,35),'#183e47');frame(p,148,142,224,33)
  p.text(260,146,'THE TREE OF LIFE',3.0,PALE)
  lines=['In the midst of the street of it, and on either side of the river,',
   'was there the tree of life, which bare twelve manner of fruits,',
   'and yielded her fruit every month: and the leaves of the tree',
   'were for the healing of the nations.']
  for i,s in enumerate(lines):p.text(260,151.5+i*4.5,s,3.15,PALE,True)
  p.text(260,172.5,'REVELATION 22:2  /  KJV',2.0,PALE)
 else:
  for x in range(20,520,40):rosette(p,x,165,7,THEMES[(x//40)%12][1],12)
 # Fine ruled edges.
 p.line(rect(1,1,518,178)+[(1,1)],GOLD,.45)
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
  q.poly(rect(147,141,226,35),'#245356');frame(q,148,142,224,33)
  for x in range(159,369,14):rosette(q,x,158.5,5,GOLD,8)
 q.im.putalpha(p.im.getchannel('A'))
 return q.im

TREE_LAYERS=[(-34,1.0),(-42,.90),(-50,.80)]
def tree_layers():
 main,coords=tree();layers=[(main,coords,*TREE_LAYERS[0])]
 for i,scale in enumerate([.90,.80],1):
  src,cs=tree(False,i);p=Part('TREE-'+['CORE','MIDDLE','BACK'][i],120*scale,124*scale)
  p.im=src.im.resize((round(src.w*S*scale),round(src.h*S*scale)),Image.Resampling.LANCZOS)
  p.im=ImageEnhance.Brightness(p.im).enhance(1.08 if i==1 else .86);p.d=ImageDraw.Draw(p.im)
  p.out=[tuple(np.array(q)*scale) for q in src.out]
  p.holes=[[tuple(np.array(q)*scale) for q in h] for h in src.holes]
  p.folds=[[tuple(np.array(q)*scale) for q in f] for f in src.folds]
  layers.append((p,[np.array(q)*scale for q in cs],*TREE_LAYERS[i]))
 return layers
def fruit(i):
 # A four-sided paper pyramid with four base tabs and one seam tab.
 a=4.;h=4.;R=math.sqrt(2*a*a+h*h);alpha=2*math.asin(a/R)
 apex=np.array([11.,11.]);angles=[math.radians(-145)+j*alpha for j in range(5)]
 corners=[apex+R*np.array([math.cos(t),math.sin(t)]) for t in angles]
 p=Part('FRUIT%02d'%(i+1),22,22);tabs=[]
 for j in range(4):
  A,B=corners[j:j+2];d=(B-A)/np.linalg.norm(B-A)
  n=((A+B)/2-apex);n=n/np.linalg.norm(n)
  q=[A+.7*d,A+.7*d+1.5*n,B-.7*d+1.5*n,B-.7*d];tabs.append(q)
  p.poly([apex,A,B],THEMES[(i+j*2)%12][1]);p.line([apex,A,B],PALE,.22)
  p.poly(q,GOLD);p.line([q[0],q[1],q[2],q[3]],PALE,.16)
  m=(apex+A+B)/3;p.ellipse(*m,.36,PALE)
  p.folds.append([tuple(A),tuple(B)])
  if j:p.folds.append([tuple(apex),tuple(A)])
 A=corners[4];d=(apex-A)/R;n=np.array([-d[1],d[0]])
 # The seam tab points into the unused angular wedge.
 if np.dot(n,corners[3]-A)>0:n=-n
 seam=[A+.7*d,A+.7*d+1.3*n,apex-.9*d+1.3*n,apex-.9*d]
 p.poly(seam,GOLD)
 p.out=[apex,corners[0]]
 for j in range(4):p.out += [tabs[j][0],tabs[j][1],tabs[j][2],tabs[j][3],corners[j+1]]
 p.out += [seam[0],seam[1],seam[2],seam[3],apex]
 p.folds.append([tuple(apex),tuple(corners[4])])
 return p.finish(),(apex,corners,tabs,seam)

def bough(i,scale):
 p=Part('BOUGH%02d'%(i+1),22,30)
 p.out=[(11,0),(13,5),(16,3),(16,8),(20,8),(18,12),(22,14),(19,17),
        (20,20),(16,21),(15,25),(11,25),(11,30),(6,30),(6,25),
        (5,21),(2,20),(0,17),(3,16),(1,12),(4,12),(3,8),(7,9),(6,4),(10,6)]
 p.poly(p.out,'#296447')
 p.poly([(11,0),(22,14),(20,20),(15,25),(11,25)],'#3e7750')
 p.line([(11,25),(10.7,18),(11,10),(11,1)],GOLD,.65)
 rng=random.Random(311+i)
 for sign in [1,-1]:
  for j in range(5):
   y=9+j*3;end=(11+sign*(3+j*.75),y-3)
   p.line([(11,y+4),end],GOLD,.32)
   x,yy=end
   for k in range(3):
    xx=x+sign*(k-1)*.8;z=yy+(k-1)*1.2
    p.poly([(xx,z-1),(xx+.6,z),(xx,z+1),(xx-.6,z)],
           rng.choice(['#8ca66a','#b7ba73','#6d9e61']))
 p.poly(rect(6,25,5,5),GOLD)
 p.folds=[[(11,0),(11,25)],[(6,25),(11,25)]]
 if scale!=1:
  q=Part(p.name,22*scale,30*scale)
  q.im=p.im.resize((round(22*S*scale),round(30*S*scale)),Image.Resampling.LANCZOS)
  q.out=[tuple(np.array(v)*scale) for v in p.out]
  q.folds=[[tuple(np.array(v)*scale) for v in f] for f in p.folds]
  return q.finish()
 return p.finish()

def sculpture(cross=False):
 """Slotted, removable upright profiles. Coordinates are millimetres."""
 p=Part('SCULPTURE-CROSS' if cross else 'SCULPTURE-FRONT',96,106)
 # The narrower profile uses the same trunk and root height.
 factor=.44 if cross else 1.
 def q(x,y):return (48+(max(factor,.85) if cross and y>=80 else factor)*x,y)
 right=[(8,100),(7,88),(6,81),(12,76),(19,71),(26,68),(29,63),
        (36,62),(39,57),(37,53),(43,49),(42,43),(38,41),(40,36),
        (36,31),(31,30),(30,25),(25,22),(20,23),(17,18),(12,16),
        (8,18),(5,13),(0,9)]
 left=[(-x,y) for x,y in right]
 outline=[(-8,100),*left[1:],*reversed(right[:-1])]
 # A slot from the top on FRONT, and from the bottom on CROSS.
 if not cross:
  i=outline.index((0,9))
  outline=outline[:i]+[(-.4,9.3),(-.4,55),(.4,55),(.4,9.3)]+outline[i+1:]
 else:
  outline=outline+[(.4/.85,100),(.4/factor,55),(-.4/factor,55),(-.4/.85,100),(-3,100),(-3,106),(-7,106),(-7,100)]
 # Foot tabs project from the lower edge, and fold out onto the base.
 if cross:
  # One tab on the left half, clear of the central slot.
  outline=outline
  p.folds.append([q(-7,100),q(-3,100)])
 else:
  outline=outline+[(8,106),(3,106),(3,100),(-3,100),(-3,106),(-8,106)]
  p.folds.extend([[q(-8,100),q(-3,100)],[q(3,100),q(8,100)]])
 p.out=[q(x,y) for x,y in outline]
 p.poly(p.out,'#32704c' if cross else '#286448')
 rng=random.Random(618+int(cross))
 # Tapering trunk and branching bark, with a warm metallic edge.
 p.poly([q(x,y) for x,y in [(-8,100),(8,100),(5,81),(9,73),(3,72),
   (0,77),(-4,71),(-9,74),(-5,84)]],'#765034')
 for s in [-1,1]:
  for j in range(4):
   p.line([q(s*(1+j*1.3),99),q(s*(1+j*.8),88),q(s*j*.8,79)],GOLD,.24)
  limbs=[[(2,84),(8,73),(17,67),(28,61)],
         [(2,77),(8,63),(19,54),(33,47)],
         [(1,69),(5,55),(13,43),(22,30)],
         [(1,62),(3,45),(7,31),(10,20)],
         [(0,54),(1,38),(3,25),(3,15)]]
  for branch in limbs:
   p.line([q(s*x,y) for x,y in branch],'#704d32',1.65*factor)
   p.line([q(s*x,y) for x,y in branch],GOLD,.42*factor)
   for x,y in branch[1:]:
    p.line([q(s*x,y),q(s*(x+2),y-4),q(s*(x+4),y-6)],PALE,.18*factor)
 # Fine foliage on the printed sculpture, clipped to its outline on output.
 for cx,cy,spread in [(0,20,3),(9,25,4),(19,31,5),(28,38,5),(35,46,4),
                        (28,54,5),(18,44,5),(9,39,4),(14,58,4),(23,63,3)]:
  for s in ([-1,1] if cx else [1]):
   for j in range(20):
    x=s*cx+rng.gauss(0,spread*.65);y=cy+rng.gauss(0,spread*.65)
    x,y=q(x,y);a=rng.uniform(-1.3,1.3);d=np.array([math.sin(a),math.cos(a)])
    n=np.array([-d[1],d[0]]);v=np.array([x,y]);L=rng.uniform(.8,1.7)
    p.poly([v-d*L,v+n*L*.36,v+d*L,v-n*L*.36],
           rng.choice(['#5f9d59','#91b966','#aac777','#428552']))
    p.line([v-d*L*.7,v+d*L*.7],'#bed080',.12)
 # Genuine cutouts between branches, clear of the interlocking slot.
 for s in [-1,1]:
  for x,y,rx,ry in [(10,69,2.0,2.6),(20,60,2.0,2.5),(9,53,1.5,2.5)]:
   p.holes.append([q(s*(x-rx),y),q(s*x,y-ry),q(s*(x+rx),y),q(s*x,y+ry)])
 for x,y in [(-8,100),(3,100)] if not cross else [(-7,100)]:
  p.poly([q(x,y),q(x+5,y),q(x+5,106),q(x,106)],GOLD)
 return p.finish()
