"""John 3:16 paper sculpture. Coordinates are millimetres, x along spine, b away from it."""
from contour import *
from pathlib import Path
from math import *
import json
ROOT=Path(__file__).resolve().parent
W,D,H=254,184,140
FOOT,TAB,TOP=8,5,6
OFFSET,ARM=8,60
def circ(x,y,r,n=80):
 return [(x+r*cos(2*pi*i/n),y+r*sin(2*pi*i/n)) for i in range(n)]
def heart(x,y,w,h):
 # y is the bottom tip, with two rounded lobes.
 return bezier([(x,y),(x-.19*w,y+.20*h,x-.51*w,y+.42*h,x-.50*w,y+.70*h),
 (x-.49*w,y+1.04*h,x-.16*w,y+1.13*h,x,y+.81*h),
 (x+.16*w,y+1.13*h,x+.49*w,y+1.04*h,x+.50*w,y+.70*h),
 (x+.51*w,y+.42*h,x+.19*w,y+.20*h,x,y)],18)
def ellipse(x,y,rx,ry,ang=0,n=48):
 a=radians(ang)
 return move([(rx*cos(2*pi*i/n),ry*sin(2*pi*i/n)) for i in range(n)],x,y,ang)
def inside(p,x,y):
 hit=False
 for (a,b),(c,d) in zip(p,p[1:]+p[:1]):
  if (b>y)!=(d>y) and x<(c-a)*(y-b)/(d-b)+a:hit=not hit
 return hit
def solid(rings,x0,x1,y0,y1):
 # GEOS difference checks the entire rectangular contact, including holes.
 q=poly(rectangle(x0,y0,x1-x0,y1-y0))
 p=geometry(rings)
 return not occupied(q.minus(p))
def occupied(g):
 return any(p and len(p[0])>=3 and area(p[0])>.00001 for p in g.polys(.001))
def geometry(rings):
 p=poly(rings[0])
 for r in rings[1:]:p=p.minus(poly(r))
 return p
def single(g):
 p=g.polys(.15)
 assert len(p)==1,('disconnected',len(p))
 return p[0]
def wreath():
 outer=heart(127,13,218,114)
 g=poly(outer).plus(poly(rectangle(103,0,48,26)))
 g=g.minus(poly(circ(127,67,31)))
 # Open hearts along the border, with at least 2 mm of material around each.
 candidates=[(43,77,8,7),(49,92,9,8),(61,105,9,8),(78,112,9,8),(96,107,8,7),
             (211,77,8,7),(205,92,9,8),(193,105,9,8),(176,112,9,8),(158,107,8,7),
             (72,50,8,7),(87,37,8,7),(182,50,8,7),(167,37,8,7)]
 for x,y,w,h in candidates:
  q=poly(heart(x,y,w,h))
  # Avoid cuts through the outer edge, the central window or attachment zones.
  if occupied(q.buffer(2).minus(g)):continue
  if (45<x<64 or 190<x<209) and 52<y<70:continue
  g=g.minus(q)
 # Pierce leaf-shaped openings in the wreath, leaving bridges of paper and
 # the complete glue areas for the two drive arms and two front links.
 import random
 rng=random.Random(416)
 protected=[poly(rectangle(x,y,w,h)).buffer(2) for x,y,w,h in
            [(46,58,16,10),(192,58,16,10),(106,27,14,9),(134,27,14,9),
             (103,0,48,10)]]
 # Open the middle of the wreath into a narrow, heart-shaped border.
 # Preserve the small bridges that receive the drive arms and front links.
 opening=poly(heart(127,27,183,90))
 for contact in protected:opening=opening.minus(contact)
 g=g.minus(opening)
 for _ in range(210):
  x=rng.uniform(23,231);y=rng.uniform(22,125)
  q=poly(ellipse(x,y,rng.uniform(1.3,2.4),rng.uniform(3.3,6.2),
                 (1 if x<127 else -1)*rng.uniform(25,65),24))
  if occupied(q.buffer(1.6).minus(g)):continue
  if any(occupied(q.minus(q.minus(p))) for p in protected):continue
  g=g.minus(q)
 return single(g)
def globe():
 g=poly(circ(127,65,43)).plus(poly(rectangle(119,0,16,29)))
 return single(g)
def cross():
 p=[(118,0),(136,0),(136,64),(164,64),(164,81),(136,81),(136,108),
    (127,115),(118,108),(118,81),(90,81),(90,64),(118,64)]
 return single(poly(p))
def lily(cx,scale=1,flip=1):
 # Connected petals, stem and leaves, with open notches between the petals.
 parts=[rectangle(cx-1.9,8,3.8,39)]
 for dx,dy,rx,ry,ang in [(-12,46,5,17,48),(11,46,5,17,-48),
                         (-6,52,4.8,17,20),(6,52,4.8,17,-20),(0,55,4.8,17,0),
                         (-9,27,3.9,14,49),(9,31,3.9,14,-48),(-8,17,3.6,12,52)]:
  parts.append(ellipse(cx+dx,dy,rx,ry,ang))
 return merge(parts)
def flowers():
 return single(poly(rectangle(18,0,218,22)).plus(lily(53)).plus(lily(201)))
def plaque(x):
 w=112;h=44;r=4
 return single(poly(bezier([(x+r,0),(x+w-r,0),(x+w,0,x+w,r,x+w,r),
  (x+w,h-r),(x+w,h,x+w-r,h,x+w-r,h),(x+r,h),(x,h,x,h-r,x,h-r),
  (x,r),(x,0,x+r,0,x+r,0)],10)))
def inset_rings(p):
 q=geometry(p['rings']).buffer(-2).polys(.12)
 assert len(q)==1;return q[0]
def petals():
 out=[]
 for cx in (53,201):
  for dx,dy,rx,ry,ang in [(-12,46,3.5,12,48),(11,46,3.5,12,-48),(0,55,3.4,12,0)]:
   out.append(ellipse(cx+dx,dy,rx,ry,ang,36))
 return out
def build():
 rings={'A':wreath(),'B':globe(),'C':cross(),'D':flowers(),'E':plaque(10),'F':plaque(132)}
 bs=dict(zip('ABCDEF',(8,24,40,56,72,72)))
 feet={'A':[(105,117),(137,149)],'B':[(119,126),(128,135)],'C':[(119,125),(129,135)],
       'D':[(26,38),(216,228)],'E':[(16,28),(104,116)],'F':[(138,150),(226,238)]}
 links=[(1,'A','B',108,118,34),(2,'A','B',136,146,34),
        (3,'B','C',122,132,73),(4,'C','D',122,132,14),
        (5,'D','E',48,60,17),(6,'D','F',194,206,17)]
 panels={k:dict(b=bs[k],rings=rings[k],feet=feet[k]) for k in rings}
 return dict(title='The Gift of Everlasting Life',width=W,depth=D,height=H,offset=OFFSET,arm=ARM,
             foot=FOOT,tab=TAB,top=TOP,panels=panels,inlay=inset_rings(panels['C']),petals=petals(),
             links=links,drivers=[(48,60),(194,206)],
             verse=['For God so loved the world,','that he gave his only','begotten Son,',
                    'that whosoever believeth','in him should not perish,','but have everlasting life.'])
if __name__=='__main__':
 d=build();(ROOT/'model.json').write_text(json.dumps(d,separators=(',',':')))
 print([(k,len(q['rings']),len(q['rings'][0])) for k,q in d['panels'].items()])
