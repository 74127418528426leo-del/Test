"""Original ink artwork for the actual cut contours. Units are millimetres."""
from design import *
from PIL import Image,ImageDraw,ImageFont,ImageChops,ImageOps
import numpy as np,random
A=ROOT/'art';A.mkdir(exist_ok=True)
FONT=ROOT/'fonts/fraunces/Fraunces_400Regular.ttf'
S=8
def rgb(c):return tuple(bytes.fromhex(c.lstrip('#')))
def mix(a,b,t):
 return tuple(round(x*(1-t)+y*t) for x,y in zip(rgb(a),rgb(b)))
class Paint:
 def __init__(self,w,h,lo,hi,seed=1):
  self.w=w;self.h=h
  a=np.array(rgb(lo));b=np.array(rgb(hi));yy=np.linspace(1,0,round(h*S))[:,None,None]
  rng=np.random.default_rng(seed);v=a+(b-a)*yy+rng.normal(0,1.25,(round(h*S),round(w*S),1))
  self.im=Image.fromarray(np.uint8(np.clip(v,0,255)),'RGB');self.d=ImageDraw.Draw(self.im)
 def p(self,x,y):return (round(x*S),round((self.h-y)*S))
 def path(self,p,c):self.d.polygon([self.p(x,y) for x,y in p],fill=c)
 def line(self,p,c,w=.25):
  self.d.line([self.p(x,y) for x,y in p],fill=c,width=max(1,round(w*S)),joint='curve')
 def ellipse(self,x,y,rx,ry,c):
  self.d.ellipse([self.p(x-rx,y+ry),self.p(x+rx,y-ry)],fill=c)
 def ring(self,p,c,w=.3):self.line(p+p[:1],c,w)
 def leaf(self,x,y,length,width,ang,col='#bc3c50',light='#f3a797'):
  p=bezier([(0,0),(-width*.7,length*.4,-width*.6,length*.75,0,length),
            (width*.6,length*.75,width*.7,length*.4,0,0)],9)
  p=move(p,x,y,ang);self.path(p,col);self.ring(p,'#9e613f',.14)
  self.line(move([(0,0),(0,length*.9)],x,y,ang),light,.23)
  for t in (.27,.44,.61):
   for s in (-1,1):
    self.line(move([(0,length*t),(s*width*.34,length*(t+.14))],x,y,ang),light,.13)
 def mask(self,rings):
  m=Image.new('L',self.im.size);d=ImageDraw.Draw(m)
  for i,r in enumerate(rings):d.polygon([self.p(x,y) for x,y in r],fill=255 if i==0 else 0)
  return m
 def finish(self,rings,path):
  m=self.mask(rings);self.im.putalpha(m);self.im.save(path,optimize=True)
def border(a,rings,c='#edbe72'):
 for p in rings:a.ring(p,c,.42)
def ornate_wreath(p):
 a=Paint(W,H,'#5f1429','#b93648',31)
 # Small, individually placed leaves and hearts enrich the pierced stock.
 rng=random.Random(316)
 for side in (-1,1):
  for j in range(6):
   pts=[]
   for i in range(110):
    t=i/109
    pts.append((127+side*(10+(91-j*5)*sin(pi*t*.83)**.85),
                12+116*t-j*2))
   a.line(pts,'#8e3b34',1.15)
   a.line(pts,'#e7a66d',.42)
   for i in range(10,103,5):
    x,y=pts[i];ang=side*(48 if (i//5)%2 else -54)
    length=rng.uniform(5.5,9)
    a.leaf(x,y,length,3.2,ang,rng.choice(['#b92945','#d75156','#e47966','#a9243b']),'#f5af82')
   for i in range(18,100,19):
    x,y=pts[i]
    q=move(heart(0,0,5.6,5),x,y,side*12)
    a.path(q,'#d93b50');a.ring(q,'#f4b17e',.23)
 # Engraved curved vines within the heart-shaped cutout.
 for side in (-1,1):
  for j in range(3):
   pts=[]
   for i in range(100):
    t=i/99;x=127+side*(10+(79-j*5)*sin(pi*t*.93)**.77)
    y=22+100*t-j*3
    pts.append((x,y))
   a.line(pts,'#e1a967',.43 if j==0 else .24)
   for i in range(7,94,7):
    x,y=pts[i];sg=(-1 if i%2 else 1)
    a.leaf(x,y,5.2+1.6*j,2.1,side*(sg*51+18), '#cf645d' if j%2 else '#e28d79','#f8c691')
  for i in range(8):
   t=(i+1)/10;x=127+side*(15+72*sin(pi*t)**.7);y=23+100*t
   a.path(move(heart(0,0,4.5,4),x,y,side*15),'#f1ac83')
 border(a,p['rings'])
 return a
def globe(p):
 a=Paint(W,H,'#072f3c','#397f82',71)
 cx,cy,r=127,65,43
 lon0,lat0=radians(-25),radians(12)
 def project(lon,lat):
  lo,la=radians(lon)-lon0,radians(lat)
  return (cos(la)*sin(lo),cos(lat0)*sin(la)-sin(lat0)*cos(la)*cos(lo),
          sin(lat0)*sin(la)+cos(lat0)*cos(la)*cos(lo))
 def xy(v):return (cx+r*v[0],cy+r*v[1])
 def line_visible(coords,col,width):
  part=[]
  for v in coords:
   if v[2]>=0:part.append(xy(v))
   elif part:
    if len(part)>1:a.line(part,col,width)
    part=[]
  if len(part)>1:a.line(part,col,width)
 for lat in range(-75,76,15):
  line_visible([project(lon,lat) for lon in range(-180,181)],'#b58d49',.28)
 for lon in range(-180,180,15):
  line_visible([project(lon,lat) for lat in range(-90,91)],'#b58d49',.28)
 import json
 data=json.loads((ROOT/'natural-earth-land.geojson').read_text())
 def clipped(ring):
  vv=[project(x,y) for x,y,*_ in ring]
  if vv[0]==vv[-1]:vv.pop()
  if not any(v[2]>0 for v in vv):return []
  out=[];last=vv[-1]
  def cross(u,v):
   t=u[2]/(u[2]-v[2]);w=[u[i]+t*(v[i]-u[i]) for i in range(3)]
   d=sqrt(w[0]**2+w[1]**2);return (w[0]/d,w[1]/d,0)
  for v in vv:
   if (v[2]>=0)!=(last[2]>=0):out.append(cross(last,v))
   if v[2]>=0:out.append(v)
   last=v
  if len(out)<3:return []
  pts=[]
  for u,v in zip(out,out[1:]+out[:1]):
   pts.append(xy(u))
   if u[2]==0 and v[2]==0:
    t=atan2(u[1],u[0]);dt=(atan2(v[1],v[0])-t+pi)%(2*pi)-pi
    for i in range(1,18):pts.append(xy((cos(t+dt*i/18),sin(t+dt*i/18),0)))
  return pts
 shapes=[]
 for f in data['features']:
  g=f['geometry'];polys=[g['coordinates']] if g['type']=='Polygon' else g['coordinates']
  for rings in polys:
   if max(v[1] for v in rings[0]) < -60:continue
   outer=clipped(rings[0])
   if not outer:continue
   a.path(outer,'#c29349');a.ring(outer,'#f3d28b',.24)
   for ring in rings[1:]:
    q=clipped(ring)
    if q:a.path(q,'#28646d');a.ring(q,'#e1bb73',.18)
   shapes.append(outer)
 # Fine stippling inside the land outlines, clipped by the source geometry.
 rng=random.Random(22)
 for _ in range(2000):
  x=rng.uniform(cx-r,cx+r);y=rng.uniform(cy-r,cy+r)
  if any(inside(q,x,y) for q in shapes):
   a.line([(x,y),(x+.28,y+.14)],rng.choice(['#e4b966','#ad7d36']),.12)
 a.ring(circ(cx,cy,42),'#f5d28b',.8);a.ring(circ(cx,cy,40.5),'#d1a45b',.3)
 border(a,p['rings']);return a
def cross(p):
 a=Paint(W,H,'#e6c68b','#fff4d5',3)
 border(a,p['rings'],'#8d5827')
 inset=geometry(p['rings']).buffer(-1.8).polys(.2)[0][0]
 a.ring(inset,'#b47c30',.8)
 inset=geometry(p['rings']).buffer(-3.1).polys(.2)[0][0]
 a.ring(inset,'#fff6c9',.45)
 for x,y,l,ang in [(127,8,12,0),(127,23,12,0),(127,38,12,0),(127,83,16,0),
                    (112,72,12,90),(142,72,12,-90)]:
  a.leaf(x,y,l,3,ang,'#b98942','#fbe6a7')
 a.line([(127,15),(127,103)],'#a96b24',.65)
 for y in (20,29,38,47,56,85,94):
  for side in (-1,1):
   a.leaf(127,y,7.5,2.6,side*38,'#bd8938','#ffedb2')
 for x in (97,105,113,141,149,157):
  for side in (-1,1):
   a.leaf(x,72,5,1.8,side*75,'#bd8938','#ffedb2')
 q=move(heart(0,0,5.8,5),127,6)
 a.path(q,'#a52b40');a.ring(q,'#a36e28',.35)
 for i in range(16):
  ang=2*pi*i/16
  a.line([(127+2*cos(ang),72+2*sin(ang)),(127+7*cos(ang),72+7*sin(ang))],'#c28e38',.34)
 a.ellipse(127,72,2.1,2.1,'#c89948');a.ellipse(126.5,72.5,.8,.8,'#fff8d8')
 return a
def lilies(p):
 a=Paint(W,H,'#68864e','#fff0c8',14)
 a.path(rectangle(18,0,218,22),'#82934f')
 a.line([(18,21),(236,21)],'#cda66d',.65)
 for cx in (53,201):
  a.line([(cx,8),(cx-2,26),(cx,49)],'#527044',2.6)
  for x,y,l,ang in [(cx,12,22,49),(cx,18,22,-48),(cx,25,22,48)]:
   a.leaf(x,y,l,4.0,ang,'#607e4c','#b7b96b')
  for dx,dy,ang in [(-12,46,48),(11,46,-48),(-6,52,20),(6,52,-20),(0,55,0)]:
   x=cx+dx;y=dy-10
   pts=move(bezier([(0,0),(-7,9,-5,20,0,29),(5,20,7,9,0,0)],12),x,y,ang)
   a.path(pts,'#f6e4b7');a.ring(pts,'#b38c56',.35)
   a.line(move([(0,1),(-1,12),(0,25)],x,y,ang),'#d3ac70',.27)
  for dx in (-4,-2,1,4):
   a.line([(cx,43),(cx+dx,55+abs(dx)*.6)],'#b78232',.45)
   a.ellipse(cx+dx,55+abs(dx)*.6,.9,1.55,'#a56c24')
 border(a,p['rings'],'#ad894e');return a
def text_lines(k):
 return ['For God so loved the world,','that he gave his only','begotten Son,'] if k=='E' else ['that whosoever believeth','in him should not perish,','but have everlasting life.']
def font(sz):return ImageFont.truetype(str(FONT),round(sz*S))
def type_at(a,x,y,t,sz,c):
 a.d.text(a.p(x,y),t,font=font(sz),fill=c,anchor='ms')
def plaque(k,p):
 x=10 if k=='E' else 132;cx=x+56
 a=Paint(W,H,'#e3c38f','#fff0cb',5)
 a.ring(p['rings'][0],'#a97a39',.8)
 a.ring(geometry(p['rings']).buffer(-1.5).polys(.2)[0][0],'#d4a452',.38)
 a.ring(geometry(p['rings']).buffer(-2.3).polys(.2)[0][0],'#fff4d5',.28)
 # Use the very same outlines as the embossed lettering in the model.
 import json
 letters=json.loads((ROOT/'letters.json').read_text())[k]
 for dx,dy,color in [(.32,-.46,'#9b642e'),(0,.20,'#fff1c0'),(0,0,'#66152b')]:
  mask=Image.new('L',a.im.size);d=ImageDraw.Draw(mask)
  for glyph in letters:
   for i,ring in enumerate(glyph):
    d.polygon([a.p(x+dx,y+dy) for x,y in ring],fill=255 if i==0 else 0)
  a.im.paste(color,(0,0),mask)
 a.d=ImageDraw.Draw(a.im)
 if k=='F':
  type_at(a,cx,6,'JOHN 3:16',3.1,'#8b5624')
 return a
def base(back):
 a=Paint(W,D,'#e7c696','#fff0cd',9+back)
 # Subtle engraved scenery, away from the fold.
 for y in (3,D-3):a.line([(3,y),(W-3,y)],'#b18a50',.5)
 for x in (3,W-3):a.line([(x,3),(x,D-3)],'#b18a50',.5)
 for y in (5,D-5):a.line([(5,y),(W-5,y)],'#e5b967',.22)
 rng=random.Random(200+back)
 if back:
  # Engraved scallops, kept on the rear leaf so they open with it.
  for cx in (40,214):
   for yy,rad in [(90,28),(102,23)]:
    pts=[(cx+rad*cos(pi*i/120),yy+rad*.48*sin(pi*i/120)+
          2.2*abs(sin(3*pi*i/120))) for i in range(121)]
    a.path(pts+[(cx-rad,yy-2),(cx+rad,yy-2)],'#f0d9b5')
    a.line(pts,'#a67630',.85);a.line([(x,y+.75) for x,y in pts],'#fff0c9',.4)
 for side in (-1,1):
  for i in range(4):
   pts=[]
   for j in range(45):
    x=127+side*(20+104*j/44)
    y=120+8*i+5*sin(j*.17+i)+2*sin(j*.31)
    pts.append((x,y))
   a.line(pts,'#c39652' if i==0 else '#d5ac70',.32)
  for x in (10,20,30):
   a.leaf(x if side<0 else W-x,148,16,4,side*35,'#8d9564','#d6c982')
 return a
def main():
 m=build()
 for k,p in m['panels'].items():
  a={'A':ornate_wreath,'B':globe,'C':cross,'D':lilies}.get(k)
  q=a(p) if a else plaque(k,p);q.finish(p['rings'],A/(k+'.png'))
 for i in range(2):base(i).im.save(A/('base'+str(i)+'.png'),optimize=True)
 print('Artwork complete')
if __name__=='__main__':main()
