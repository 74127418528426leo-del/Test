"""Original illustrated paper textures. All coordinates are millimetres, y down."""
from PIL import Image, ImageDraw, ImageFont
import numpy as np, math, random
from pathlib import Path
S=8
ROOT=Path(__file__).resolve().parent
FONTS={k:str(ROOT/'fonts'/v) for k,v in {
 'serif':'PlayfairDisplay_400Regular.ttf',
 'italic':'PlayfairDisplay_400Regular_Italic.ttf',
 'sans':'Jost_400Regular.ttf'}.items()}
def font(kind,size):
 try: return ImageFont.truetype(FONTS[kind],max(1,round(size*S)))
 except OSError: return ImageFont.truetype('DejaVuSerif.ttf',max(1,round(size*S)))
def xy(p):return tuple(round(v*S) for v in p)
class Art:
 def __init__(self,w,h,background=None):
  self.w,self.h=w,h
  self.im=Image.new('RGBA',(round(w*S),round(h*S)),background or (0,0,0,0))
  self.d=ImageDraw.Draw(self.im)
 def poly(self,p,c):self.d.polygon([xy(q) for q in p],fill=c)
 def line(self,p,c,w=.25):self.d.line([xy(q) for q in p],fill=c,width=max(1,round(w*S)),joint='curve')
 def ellipse(self,b,c,outline=None,w=.2):
  self.d.ellipse(xy(b[:2])+xy(b[2:]),fill=c,outline=outline,width=max(1,round(w*S)))
 def text(self,p,t,size,c,kind='serif',angle=0,center=False):
  f=font(kind,size)
  box=f.getbbox(t); w=box[2]-box[0]+12;h=box[3]-box[1]+12
  im=Image.new('RGBA',(w,h));d=ImageDraw.Draw(im);d.text((6-box[0],6-box[1]),t,font=f,fill=c)
  if angle:im=im.rotate(angle,expand=True,resample=Image.Resampling.BICUBIC)
  x,y=xy(p)
  if center:x-=im.width//2;y-=im.height//2
  self.im.alpha_composite(im,(x,y))
 def mask(self,outer,holes=()):
  m=Image.new('L',self.im.size,0);d=ImageDraw.Draw(m);d.polygon([xy(p) for p in outer],fill=255)
  for h in holes:d.polygon([xy(p) for p in h],fill=0)
  self.im.putalpha(m)
GOLD='#d7b569'; INK='#173d38'; CREAM='#fff0cb'
def flower(a,x,y,r,c):
 a.line([(x,y+2*r),(x+.25*r,y)],'#4c783b',max(.10,r*.18))
 for j in range(5):
  t=j*math.tau/5;xx=x+math.cos(t)*r*.65;yy=y+math.sin(t)*r*.65
  a.ellipse((xx-r*.43,yy-r*.43,xx+r*.43,yy+r*.43),c)
 a.ellipse((x-r*.25,y-r*.25,x+r*.25,y+r*.25),'#e9b348')
def pine(a,x,y,h,col='#255e50'):
 a.line([(x,y-h*.16),(x,y)],'#715039',max(.2,h*.034))
 for k in range(4):
  top=y-h+k*h*.19;wid=h*(.10+k*.038)
  a.poly([(x,top),(x-wid,top+h*.31),(x-wid*.23,top+h*.26),(x,top+h*.31),(x+wid,top+h*.31)],col)
  a.line([(x,top+h*.04),(x-wid*.73,top+h*.24)],'#80a77c',max(.12,h*.018))
def sheep(a,x,y,s):
 a.ellipse((x-s*.62,y-s*.12,x+s*.62,y+s*.08),'#688a50')
 for dx in [-.37,-.19,.19,.37]:
  a.line([(x+s*dx,y-s*.32),(x+s*(dx-.04),y)],'#514a36',s*.065)
 a.ellipse((x-s*.55,y-s*.72,x+s*.44,y-s*.21),'#e4cf9e','#795d3b',s*.03)
 for k in range(8):
  xx=x-s*.44+k*s*.105;yy=y-s*(.51+.05*math.sin(k*2))
  a.ellipse((xx-s*.13,yy-s*.16,xx+s*.13,yy+s*.11),'#fff0c9')
 a.ellipse((x+s*.32,y-s*.50,x+s*.57,y-s*.22),'#5d5140')
 a.line([(x+s*.42,y-s*.46),(x+s*.62,y-s*.49)],'#6d5941',s*.06)
def river_x(y):return -27+8*np.sin(np.asarray(y)/25)
def base(rear=False):
 a=Art(254,120)
 yy,xx=np.mgrid[0:120*S,0:254*S]/S
 x=xx-127;y=-yy if rear else yy
 rng=np.random.default_rng(45+int(rear))
 noise=rng.normal(0,2.2,x.shape)
 field=(np.sin(x*.075+y*.045)+.55*np.cos(x*.16-y*.08)+.3*np.sin(y*.29+x*.11))
 dist=np.abs(x-river_x(y))
 colors=np.empty(x.shape+(4,),dtype=np.uint8)
 for i,(lo,hi) in enumerate([(83,139),(119,164),(63,92)]):
  colors[:,:,i]=np.clip((lo+hi)/2+field*(hi-lo)/4+noise,0,255)
 bank=dist<19+1.3*np.sin(y*.25)
 water=dist<15.5+1.1*np.sin(y*.20)
 for i,c in enumerate([185,163,103]): colors[:,:,i][bank]=np.clip(c+noise[bank],0,255)
 for i,c in enumerate([41,132,144]):colors[:,:,i][water]=np.clip(c+field[water]*7+noise[water],0,255)
 colors[:,:,3]=255;a.im=Image.fromarray(colors,'RGBA');a.d=ImageDraw.Draw(a.im)
 r=random.Random(240+int(rear))
 # Fine engraved water ripples
 for _ in range(420):
  v=r.uniform(1,119);wy=-v if rear else v;u=float(river_x(wy))+127+r.uniform(-13,13)
  a.line([(u,v),(u+r.uniform(.5,3.3),v-.15)],r.choice(['#75b6b0','#96c6b6','#3f9599']),r.uniform(.1,.25))
 # Meandering gold contour lines in the meadow
 for n in range(17):
  v0=n*7.1+1
  pts=[]
  for u in np.arange(0,255,1):
   v=v0+2.7*math.sin(u*.042+n*.31)+1.1*math.sin(u*.097)
   wy=-v if rear else v
   if 0<v<120 and abs(u-127-float(river_x(wy)))>21:pts.append((u,v))
   else:
    if len(pts)>1:a.line(pts,'#a4a565',.16)
    pts=[]
  if len(pts)>1:a.line(pts,'#a4a565',.16)
 for _ in range(1200):
  u=r.uniform(2,252);v=r.uniform(2,118);wy=-v if rear else v
  if abs(u-127-float(river_x(wy)))<21:continue
  if not rear and u>144 and v>62:continue
  if r.random()<.26:
   flower(a,u,v,r.uniform(.32,.75),r.choice(['#f4d889','#ebad99','#d5b9dd','#f5eacb']))
  else:
   a.line([(u,v),(u-.35,v-.8),(u+.4,v-.25)],r.choice(['#b5bb72','#6e934e','#a3ac62']),.15)
 for u,v,s in [(17,83,4),(29,86,3.2),(51,101,3.4),(226,36,3.3),(239,42,2.5)]:
  if rear:v=120-v
  sheep(a,u,v,s)
 if rear:
  # A distant dawn panorama, printed on the far leaf.
  a.poly([(1,79),(253,79),(253,119),(1,119)],'#b4c3b4')
  for v in np.arange(80,119,.5):
   f=(v-80)/39
   c=tuple(int(q) for q in np.array([227,188,139])*(1-f)+np.array([108,158,169])*f)
   a.line([(1,v),(253,v)],c,.55)
  for k in range(45):
   t=math.pi*k/44
   a.line([(127+9*math.cos(t),102+9*math.sin(t)),(127+22*math.cos(t),102+16*math.sin(t))],'#e8cf92',.18)
  a.ellipse((118,93,136,111),'#f5d58b','#e6c27a',.4)
  for k,col in enumerate(['#67818a','#52757a','#496d5b','#719058']):
   pts=[(1,65)]
   for u in np.arange(1,254,1):
    v=91-k*6+4.8*math.sin(u*.071+k*1.2)+2.7*math.sin(u*.151+k)
    pts.append((u,v))
   pts += [(253,60),(1,60)];a.poly(pts,col)
   a.line(pts[1:-2],['#a5b2a3','#8ea59a','#a1af72','#b2b875'][k],.28)
  for k in range(65):
   u=r.uniform(3,251);v=r.uniform(61,71)
   if abs(u-127-float(river_x(-v)))>18:pine(a,u,v,r.uniform(2.0,5.3),r.choice(['#365e4c','#486f50','#557a54']))
  # River continues through the painted foothills.
  for v in np.arange(60,89,.5):
   c=float(river_x(-v))+127;w=.5+15*(88-v)/28
   a.line([(c-w,v),(c+w,v)],'#bba875',.65)
   a.line([(c-w+.8,v),(c+w-.8,v)],'#509c9d',.55)
  for k in range(110):
   v=r.uniform(61,88);c=float(river_x(-v))+127;w=.5+15*(88-v)/28
   u=c+r.uniform(-w*.8,w*.8)
   a.line([(u,v),(u+r.uniform(.3,1.7),v)],'#b5d3bd',.16)
 else:
  # Botanical clusters printed at a larger scale in the foreground.
  for cx,cy in [(12,62),(40,71),(65,96),(98,82),(123,106),(145,46),(232,52)]:
   for j in range(11):
    x=cx+r.uniform(-4,4);y=cy+r.uniform(-2.5,2.5)
    flower(a,x,y,r.uniform(.65,1.15),r.choice(['#f5e4bf','#e6a18d','#bda7d0','#e2be59']))
 a.line([(1,1),(253,1),(253,119),(1,119),(1,1)],'#bdad70',.28)
 if not rear:
  # Verse cartouche stays clear of all moving pieces.
  a.poly([(150,67),(249,67),(249,114),(150,114)],'#f4e6bc')
  for inset in [0,1.2,2.2]:
   a.line([(150+inset,67+inset),(249-inset,67+inset),(249-inset,114-inset),(150+inset,114-inset),(150+inset,67+inset)],GOLD,.23)
  a.text((199.5,72),'STILL WATERS',2.3,INK,'sans',center=True)
  for j,t in enumerate(['He maketh me to lie down','in green pastures: he leadeth','me beside the still waters.']):
   a.text((199.5,80+j*6),t,3.1,INK,'italic',center=True)
  a.text((199.5,106),'PSALM 23:2  ·  KJV',2.1,INK,'sans',center=True)
 return a
def mountain(a,O,C,A,B,variant=0):
 # Each half is painted in barycentric coordinates, with the summit at C.
 for side,foot in enumerate([A,B]):
  def p(s,t):return tuple(np.array(O)*(1-s-t)+np.array(foot)*s+np.array(C)*t)
  base=['#315c67','#416d72'][side] if variant==0 else ['#426574','#315462'][side]
  a.poly([O,foot,C],base)
  # Broken geological planes and thin, hand-engraved strata
  for k in range(9):
   t=.045+k*.095
   a.poly([p(0,t),p((1-t)*.32,t+.035),p((1-t)*.62,t-.02),p(1-t,t),
           p((1-t)*.48,t+.065)],['#527f78','#638c7f','#759886','#789298','#78979a','#91a6a3','#a9b9b3','#c7cec0','#e4dfc6'][k])
  for k in range(24):
   f=(k+1)/25
   a.line([p(f,0),p(f*.78,.14),p(f*.54,.27),p(f*.30,.45),p(0,.66+f*.30)],
          '#9bb2a2' if side==0 else '#7f9d99',.12)
  a.poly([p(0,1),p(.20,.80),p(.15,.70),p(.09,.77),p(.04,.70),p(0,.82)],'#e9e6d4')
  a.line([p(0,1),p(.03,.85),p(.09,.77)],'#faf0d3',.3)
  for k in range(24):
   t=(k%4)*.032+.025;s0=(1-t)*((k*0.618)%1)
   x,y=p(s0,t);x1,y1=p(min(1-t,s0+.035),t)
   a.line([(x,y),(x1,y1)],'#c4c49b',.15)
  a.line([O,foot,C],GOLD,.22)
def masonry(a,rect,hole):
 x0,y0,x1,y1=rect
 a.poly([(x0,y0),(x1,y0),(x1,y1),(x0,y1)],'#b89a72')
 for y in np.arange(y0+2,y1,3.5):
  a.line([(x0,y),(x1,y)],'#725f4c',.23)
  off=2 if int(y*2)%2 else 0
  for x in np.arange(x0+off,x1,7):a.line([(x,y),(x,min(y+3.5,y1))],'#806950',.18)
 a.line([(x0,y0+1),(x1,y0+1)],'#eed5a2',.5)
 # Individually cut-looking arch stones and fine wear on the wall.
 cx=(hole[0][0]+hole[1][0])/2;r=abs(hole[1][0]-hole[0][0])/2
 spring=hole[2][1];sgn=1 if hole[5][1]>spring else -1
 palette=['#d3b88c','#c5a77c','#dfc597','#bfa17c']
 ring=min(2.5,r*.20)
 for j in range(11):
  lo=math.pi*j/11+.012;hi=math.pi*(j+1)/11-.012
  def arc(rad,t):return (cx+rad*math.cos(t),spring+sgn*rad*math.sin(t))
  a.poly([arc(r+.10,lo),arc(r+ring,lo),arc(r+ring,hi),arc(r+.10,hi)],palette[j%4])
  a.line([arc(r+ring,lo),arc(r+ring,hi)],'#ebd5ae',.22)
 for x in [x0+2.0,x1-2.0]:
  a.line([(x,y0+2),(x,y1-2)],'#e3c89b',.3)
  a.line(hole+[hole[0]],'#f4dbac',.65)
