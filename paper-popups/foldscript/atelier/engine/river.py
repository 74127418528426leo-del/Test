"""The River of Life | hinged paper garden. All dimensions in mm."""
from pathlib import Path
from design import read, palette, GRID
cfg=read()
tints=palette(cfg)
import numpy as np, math,json,hashlib
from math import sin,cos,pi,sqrt,radians
from shapely import Polygon,Point,LineString,box,union_all,get_parts,make_valid,constrained_delaunay_triangles as cdt
from shapely.affinity import translate,rotate,scale
from collections import defaultdict,Counter
root=Path(__file__).resolve().parent
d=8.;L=d*sqrt(2);height=5.8;front=-78;W=193;D=204
N=GRID
# The envelope is symmetric. A and B are diagonal distances in pitches.
assert all((i<=N[j])==(j<=N[i]) for i in range(18)for j in range(18))
navy='0b2449';blue='113f6b';jade='058873';teal='066371';gold='efad40';lemon='ffe49c';white='fff9e4';ink='071933';pink='eb4864';coral='ff8481';light='74dfaf';sea='038a87';deep='004e4c';copper='c77328'
def poly(*q):return Polygon(q)
def oval(x,y,w,h,theta=0,n=16):
 a=scale(Point(x,y).buffer(1,quad_segs=n),w,h)
 return rotate(a,theta,origin=(x,y)) if theta else a
def line(q,w):return LineString(q).buffer(w/2,quad_segs=3)
def star(x,y,r,n=4,k=.29):
 return Polygon([(x+cos(i*pi/n)*r*(k if i%2 else 1),y+sin(i*pi/n)*r*(k if i%2 else 1))for i in range(n*2)])
def leaf(x,y,w,h,theta):
 q=poly((x,y),(x-w*.46,y+h*.26),(x-w*.51,y+h*.54),(x,y+h),(x+w*.48,y+h*.51),(x+w*.43,y+h*.30))
 return rotate(q,theta,origin=(x,y))
def pick(q):return [g for g in get_parts(q)if g.geom_type=='Polygon'and g.area>1.e-5]
def coords(seq):return np.round(np.array(seq),5).tolist()
def loops(g):return [coords(r.coords[:-1])for r in [g.exterior,*g.interiors]]
def face(r):return Polygon(r[0],r[1:])
class Art:
 def __init__(self,b):
  self.b=b;self.steps=N[b];self.w=L*N[b];self.paints=[];self.cut=[];self.rungs=set()
  self.paint(box(0,0,self.w,height),teal)
  for z,c,t in [(0,navy,1.3),(1.2,gold,.32),(4.72,lemon,.22),(5.17,gold,.62)]:self.band(0,self.w,z,z+t,c)
  for j in range(self.steps):
   x=(j+.5)*L
   self.paint(star(x,3.1,1.24,4,.33),lemon,False)
   for v in (-1,1):self.paint(oval(x+v*3,3.15,1.18,.24,n=4),gold,False)
 def paint(self,g,c,ext=True):
  if not g.is_valid:g=g.buffer(0)
  if g.is_empty:return
  for h in pick(g):
   self.paints.append((c,h))
   if ext:self.cut.append(h)
 def band(self,l,r,b,t,c):self.paint(box(l,b,r,t),c,False)
 def add(self,i,n=1):self.rungs.update(range(i,i+n))
 def shape(self):
  raw=union_all(self.cut,grid_size=.00001).intersection(box(0,0,self.w,111))
  g=raw.buffer(.11,quad_segs=2).buffer(-.11,quad_segs=2).simplify(.033)
  if len(pick(g))!=1:raise ValueError((self.b,[(round(v.area),v.bounds) for v in pick(g)]))
  # Fill microscopic holes in the outline. Printed shadows stay visible.
  g=Polygon(g.exterior,[r for r in g.interiors if Polygon(r).area>5.0])
  return g.intersection(box(0,0,self.w,111))
def palace(a,i,n,H,variant):
 a.add(i,n);x=i*L;w=n*L;r=x+w;m=x+w/2;body=H*.68
 tower=[navy,blue,teal,navy][variant%4]
 # Each spire has a separate pair of crease-linked wedges.
 a.paint(box(x,0,r,body),tower)
 for f in [0,.925]:
  a.band(x+w*f,x+w*(f+.075),.1,body,gold);a.band(x+w*(f+.022),x+w*(f+.044),1.2,body,lemon)
 for y,k,c in [(0,1.2,gold),(1.3,1,ink),(2.7,.35,lemon),(4.0,.75,gold),(body-6.3,.5,lemon),(body-5.48,3.7,gold),(body-1.64,1.5,lemon),(body+.2,.9,gold)]:
  if y<body:a.band(x,r,y,min(body,y+k),c)
  else:continue
 for j in range(n*3):
  l=x+w*j/(n*3);s=w/(n*3)
  a.paint(poly((l+.35,body-5.5),(l+s*.5,body-2.7),(l+s-.35,body-5.5)),tower,False)
  a.paint(star(l+s*.5,body-4.8,.74),lemon,False)
 lo=5.25;hi=body-6.82
 if hi-lo>2:
  levels=2 if hi-lo>26 else 1
  for j in range(n):
   l=x+w*j/n;cx=l+w/(2*n)
   for z in range(levels):
    t=lo+(hi-lo)*z/levels;v=t+(hi-lo)/levels
    for offset,c in [(0,gold),(.51,ink),(1.28,'0b667a'),(1.76,'58c7c3')]:
     a1=t+offset;b1=v-offset;u=w*.32/n-offset
     if b1-a1<=2:continue
     a.paint(poly((cx-u,a1),(cx+u,a1),(cx+u,b1-(b1-a1)*.35),(cx,b1),(cx-u,b1-(b1-a1)*.35)),c,False)
    a.band(cx-.22,cx+.22,t,v-2,lemon);a.band(cx-3,cx+3,t+(v-t)*.47,t+(v-t)*.47+.42,lemon)
    a.paint(star(cx,v-1.08,1.19),lemon,False)
    if v-t>9:
     for f in [-1,1]:
      a.paint(poly((cx+f*.38,t+(v-t)*.48),(cx+f*1.45,t+(v-t)*.64),(cx+f*.38,t+(v-t)*.84)),['ffb754','f87863','aff2dc'][(variant+j+z)%3],False)
      a.paint(star(cx+f*.93,t+(v-t)*.31,.64),white,False)
def gate(a,i):
 a.add(i);x=i*L;m=x+L/2;t=16
 b=box(x,0,x+L,t).difference(oval(m,height+1,3.84,6.4))
 a.paint(b,navy);a.paint(b.difference(b.buffer(-.72)),gold,False)
 for v in (1,3):a.band(x,x+L,t-v,t-v+.62,lemon)
 a.paint(star(m,t-1.6,1.1),lemon,False)
def bridge(a,i,high,lamp):
 a.add(i);x=i*L;w=L;m=x+w/2
 head=box(x,0,x+w,high)
 arch=oval(m,5.67,4.1,high-10.2,n=12)
 vault=head.difference(arch)
 a.paint(vault,blue);a.paint(vault.difference(vault.buffer(-.85,quad_segs=3)),gold,False)
 a.band(x,x+w,high-3.6,high-.7,jade)
 for j in range(6):a.band(x+.62+j*1.92,x+1.25+j*1.92,high-3.6,high-.18,lemon)
 a.band(x,x+w,high-.78,high,lemon)
 if lamp:
  h=high
  a.paint(box(x,h-.15,x+2.95,h+3.65),navy)
  a.paint(poly((x,h+2.6),(x+2.95,h+2.6),(x+3.34,h+6.78),(x+1.54,h+9.12),(x,h+6.78)),gold)
  a.band(x+.53,x+2.53,h+3.3,h+6.2,white);a.band(x+.24,x+2.98,h+6.5,h+7.2,navy)
def flower(a,x,z,w,seed=0):
 for j in range(7):
  th=j*360/7+seed*23;r=math.radians(th)
  a.paint(oval(x-w*.45*sin(r),z+w*.45*cos(r),w*.21,w*.55,th,6),[coral,pink,white][(seed+j%2)%3],False)
 a.paint(oval(x,z,w*.23,w*.23,n=5),lemon,False)
def lotus(a,i,size):
 a.add(i);x=L*(i+.5)
 for t in [1,-1,0]:
  a.paint(leaf(x,4.5,5,6.7,t*53),jade if t else light)
 for j,t in enumerate([44,-44,22,-22,0]):
  a.paint(leaf(x,5.6,4.6,size*(1-abs(t)*.006),t),[pink,pink,coral,coral,'ffdfb0'][j])
  a.paint(leaf(x,5.8,1.75,size*.6,t),['da3059','d8335b','ff955e','ff8353','ff6776'][j],False)
def wood(a,P,S):
 for (x,y),(u,v),m,n in zip(P,P[1:],S,S[1:]):
  base=poly((x-m,y),(x+m,y),(u+n,v),(u-n,v))
  a.paint(base,'a65325')
  for f,k,c in [(-.7,.31,'f19c38'),(-.27,.59,'d77626'),(.5,.23,'ffbe54'),(.18,.1,'ffde8b')]:
   a.paint(poly((x+f*m,y),(x+(f+k)*m,y),(u+(f+k-.11)*n,v),(u+(f-.11)*n,v)),c,False)
def crown(a,x,y,r,seed):
 a.paint(oval(x,y,r*.82,r*.74,n=9),deep)
 for j in range(16):
  ang=(j+.26*sin(seed+j))*22.5+seed*40
  rr=r*(.87+.28*(.5+.5*cos(j*2.37+seed)))
  a.paint(leaf(x,y,r*(.41+.052*sin(j)),rr,ang),[teal,jade,'0bb18b',deep,'0b6950'][int(j*3+seed)%5])
  a.paint(leaf(x,y,r*.115,rr*.95,ang),['039779',light,'169f69','ffce6a'][j%4],False)
 for j in range(3):
  a.paint(leaf(x,y-r*.25,r*.45,r*.9,(j-1)*52),['03634e','00a479','047651'][j],False)
 flower(a,x-.19*r,y+r*.02,r*.43,seed%2)
 for j in range(6):
  ang=j*2*pi/6+.24*seed;cx=x+.62*r*cos(ang);cy=y+.54*r*sin(ang)
  a.paint(oval(cx,cy,1.06,1.13,n=5),'ffaf29'if j%3==0 else 'e64156',False)
  a.paint(oval(cx+.16,cy+.39,.4,.43,n=4),white,False)
  a.paint(star(cx+1.1,cy-1.6,.77),lemon,False)
 flower(a,x+.36*r,y-r*.29,r*.202,(seed+1)%2)
def canopy(a,b):
 # A turned trunk and branching crowns across both families of upright ribs.
 l=L
 if b in [4,5,6]:
  m=(5.20+.26*(5-b))*l
  top=[63,74,62][b-4]
  wood(a,[(m,2),(m-3,18),(m+2,32),(m-2,49),(m,top)],[9,4.4,5.6,3.2,2.35])
  for j,t in enumerate([-1,1]):
   end=m+t*(25 if b!=5 else 30)
   wood(a,[(m,18),(m+t*11,26),(end,41+5*j)],[3.9,3.4,2.4])
   crown(a,end,42+5*j,11.3,b+j)
   sub=m+t*(12.4+2*(b%2))
   wood(a,[(m,34),(sub,49),(sub+t*2,top-6)],[3.5,3,2])
   crown(a,sub+t*2,top-6,12,b+j+1)
  crown(a,m,top,13,b)
  # Root leaves.
  for t in [-1,1]:
   a.paint(leaf(m+t*6,3,6,11,-33*t),jade);flower(a,m+t*8,8,2.4,1)
  a.add(4,2)
 if b in [3,7]:
  x=(5.1 if b==3 else 4.95)*l
  wood(a,[(x,4),(x+3,20),(x-1,38),(x+4,51)],[3.7,2.87,2.8,1.85])
  crown(a,x+3,52,12.3,b);crown(a,x-9,40,10,b+1)
  a.add(4,2)
def moon(a,b):
 # Intersecting round lantern sections on twin openwork stilts.
 if b not in (6,7,8):return
 x=7*L;z=75.5;r=(14.2 if b!=7 else 18.6)
 for s in (-1,1):
  foot=x+s*12;tip=x+s*5
  a.paint(poly((foot-1.9,3),(foot+1.9,3),(tip+.95,z-9),(tip-.95,z-9)),teal)
  a.paint(line([(foot,3),(tip,z-10)],.68),gold,False)
 if b==7:
  for j in range(32):
   t=2*pi*j/32;vx,vy=cos(t),sin(t)
   R=min(31 if j%2==0 else 24.8,21.85/max(.01,vx),29.1/max(.01,vx+vy))
   def pt(d,lat=0):return (x+d*vx-lat*vy,z+d*vy+lat*vx)
   ray=poly(pt(16,-1.6),pt(20,-1.24),pt(R),pt(20,1.24),pt(16,1.6))
   a.paint(ray,gold)
   a.paint(poly(pt(17),pt(19,-.72),pt(R-.45)),white,False)
   if j%2==0:a.paint(oval(*pt(20.8),.47,.47,n=4),navy,False)
 a.paint(oval(x,z,r,r,n=24),navy)
 for dr,c in [(1,gold),(1.8,navy),(2.8,'ffba48'),(4.2,'ffda78'),(6.85,'ffe68c'),(8.05,'fff3bb')]:
  a.paint(oval(x,z,r-dr,r-dr,n=22),c,False)
 for i in range(18):
  v=2*pi*i/18
  a.paint(star(x+(r-2.22)*cos(v),z+(r-2.22)*sin(v),.82),white,False)
 a.paint(star(x,z,r*.63,12,.41),'ffce62',False);a.paint(star(x,z,r*.51,8,.33),white,False)
 a.add(6,2)


def birds(a,b):
 # A bowed pair. The backs, breasts, wing crowns and necks occupy transverse planes.
 if b in (0,1,2):
  s=L*(3.42 if b!=2 else 3.24);x=s-12;z=9
  a.add(2,3)
  a.paint(oval(s,z,15.75,6.94,n=15),'ffedc0')
  a.paint(oval(s-1,z+.6,14.9,5.94,n=15),white,False)
  for j in range(5):
   u=s-11+j*3
   a.paint(line([(u,8),(u+1,7.4),(u+2.4,7.81)],.39),gold,False)
  if b==1:
   # A single continuous S on the inner panel.
   a.paint(oval(20.2,9.2,7.2,5.8,n=14),white)
   arc=[(20,9.6),(17.5,14.4),(17.2,18.9),(19.7,23.6),(20.1,27.4),(19.1,30.3),(17.7,31.4)]
   a.paint(line(arc,4.69),'ecb559');a.paint(line(arc,4.12),white,False)
   a.paint(oval(17.9,31.23,3.91,3.5,9,14),white)
   a.paint(poly((15,31.8),(11.63,27.5),(16.3,29.3)),'f78a24')
   a.paint(poly((14.6,31.8),(13.15,29.4),(16,29.8)),ink,False)
   a.paint(oval(16.63,32.0,.87,.99,n=9),ink,False);a.paint(oval(16.52,32.33,.29,.3,n=5),white,False)
  for k in [3,2,1,0]:
   xx=s-6+k*.64;z0=7+k
   theta=-(37+11*k);length=(21 if b==1 else 17.7)+k*.88
   a.paint(leaf(xx,z0,7.85,length,theta),'e7a74b')
   a.paint(leaf(xx+.45,z0+.36,6.89,length-.91,theta),['fff7e7','ffe5a4','fffcee','fff1d6'][k],False)
   a.paint(leaf(xx+1,z0+.46,1.08,length*.78,theta),gold,False)
   a.paint(leaf(xx+1.16,z0+1.44,.78,length*.71,theta+4),'ffa957',False)
 if b in (2,3,4):
  x=L
  a.add(0,2)
  a.paint(oval(x,9,10.85,6.74,n=15),'ffedc0')
  a.paint(oval(x,10.2,10.39,5.53,n=14),white,False)
  for t in (-1,1):
   a.paint(leaf(x+4*t,8,5.5,9+b*1.2,-18*t),gold);a.paint(leaf(x+4*t,8.3,4.85,8+b*1.2,-18*t),white,False)

towers=cfg['skyline']
def bower(a,b):
 # Two orthogonal families of pierced heart arches around the lower lantern.
 x=8*L
 if b==8:
  # Heart window grows out of the top of the two piers.
  h=29
  q=[]
  for t in np.linspace(0,2*pi,56,endpoint=False):
   q.append((x+.46*16*sin(t)**3,h+.60*(13*cos(t)-5*cos(2*t)-2*cos(3*t)-cos(4*t))))
  inner=Polygon(q)
  outer=inner.buffer(3.28,quad_segs=3).intersection(box(7*L,0,9*L,45))
  a.paint(outer.difference(inner),teal)
  for c,d0,t in [(gold,.4,.7),(lemon,2.4,.36)]:
   a.paint(inner.buffer(d0+t).difference(inner.buffer(d0)),c,False)
  for s in [-1,1]:
   u=x+s*8.12
   a.paint(box(u-1.75,0,u+1.75,28),teal)
   a.band(u-1.24,u-.63,2,28,gold);a.band(u+.4,u+.93,0,28,lemon)
   for j in range(3):
    a.paint(leaf(u,4.1+j*5,4.2,6.5,-s*30),jade)
    flower(a,u,8+j*6,2,1)
   for j in range(3):
    u=x+s*(9-2*j);v=31+3.1*j-.47*j*j
    a.paint(oval(u,v,2.22,2.67,n=6),deep)
    flower(a,u,v,2.23,j%2)
  a.paint(star(x,37,3.4,6,.48),gold)
  a.paint(star(x,37,2.5,6,.4),white,False)
 if b==7:
  for i in [7,8]:
   u=(i+.5)*L
   for v in (-1,1):
    a.paint(leaf(u,4,6.7,13,v*23),jade)
    a.paint(leaf(u,4,2.42,12,v*23),light,False)
   lotus(a,i,15 if i==7 else 19)
   flower(a,u,10,3.3,0)

def build(b):
 a=Art(b)
 # Low ribs set out the terraces and the blue, gold-flecked water.
 if b<=8:
  for j in (6,7):
   if j>=b:bridge(a,j-b,16-1.37*abs(b-3),j==6 and b%2==0)
 if 8<=b<=16:gate(a,1)
 if b==1:
  for k in range(8,16):gate(a,k)
 for j,(l,t,n,H)in enumerate(towers):
  for x,y in [(l,t),(t,l)]:
   if b in (y,y+n):palace(a,x,n,H,j)
 if cfg['subject']=='garden':
  if b in (3,4,5,6,7):canopy(a,b)
  moon(a,b)
 else:
  from sculpt import sculpture
  sculpture(a,b,cfg)
 if b in [7,8]:bower(a,b)
 for x,y in [(0,0),(5,0),(7,0),(6,1),(9,0),(12,0),(8,5),(10,5),(14,0),(16,1)]:
  for j,k in sorted({(x,y),(y,x)}):
   if b in [k,k+1] and j+1<=N[b]:lotus(a,j,7.8+1.07*((x+2*y)%4))
 if cfg["foreground"]=="swans":
  if b<5:birds(a,b)
 else:
  from sculpt import foreground
  foreground(a,b,cfg["foreground"])
 # Give vacant stations a low cut parapet. Leave the documented spire clearances.
 if cfg["density"]=="grand":
  for i in range(a.steps):
   x=(i+.5)*L
   if not any(s.bounds[3]>7 and s.bounds[0]<x<s.bounds[2]for s in a.cut):
    a.paint(poly((x-4.6,4),(x+4.6,4),(x+3.75,7.4),(x,10.35),(x-3.75,7.4)),teal)
    a.paint(star(x,7.35,2.44,6,.64),gold,False)
    a.paint(star(x,7.35,1.35,6,.46),white,False)
 return a
if __name__=='__main__':
 for b in range(18):
  a=build(b);g=a.shape()
  print(b,len(g.interiors),round(g.area),a.rungs)


def spires():
 for i,(a,b,n,H)in enumerate(towers):
  for j,(l,r)in enumerate(((a,b),(b,a))):
   for k in [0,1]:
    yield dict(id=('E'if j==0 else 'W')+str(i+1).zfill(2)+('B'if k else'A'),a=l,b=r,n=n,wall=H*.68,h=H*.32,far=k)
