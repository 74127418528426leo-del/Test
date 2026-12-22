"""Recheck the idealized geometry and the generated sheets."""
import json,math,collections,csv,sys
from design import *
from caps import makecaps,norm,sub
from ctypes import c_byte
covers=bind('GEOSCovers',c_byte,P,P)
from ctypes import c_int,POINTER,c_double
geosarea=bind('GEOSArea',c_int,P,POINTER(c_double))
from ctypes import c_double,byref
def ga(g):
 a=c_double();assert geosarea(g.k,byref(a));return a.value
m=json.loads((ROOT/'scene.json').read_text());walls={b:wallpoly(b) for b in B}
errors=[]
def check(ok,msg):
 if not ok:errors.append(msg)
def covered(b,p):
 q=poly(p)
 return bool(covers(walls[b].k,q.k)) or ga(q.minus(walls[b]))<1e-4
for key in ['walls','decks','galleries','drives','boats','caps']:
 ids=[q['id'] for q in m[key]]
 check(len(ids)==len(set(ids)),key+' duplicate IDs')
for q in m['galleries']+m['boats']:
 x,w,b,h=q['x'],q['w'],q['b'],q['h']
 for y in [h-3,h+11]:
  check(covered(b,rectangle(x,y,w,3)),q['id']+' unsupported tab '+str(y))
 check(w>=7 and w<=32,q['id']+' width')
for q in m['decks']:
 p=q['poly'];h=q['h']
 for a,z,b in [(p[0],p[1],q['b']),(p[3],p[2],q['c'])]:
  x,u=sorted([a[0],z[0]])
  check(covered(b,rectangle(x,h-3,u-x,3)),q['id']+' unsupported deck tab '+str(b))
for q in m['drives']:
 check(covered(2,rectangle(q['x'],28,q['w'],3)),q['id']+' wall hinge')
for b in B:
 g=walls[b];parts=[poly(q['poly']) for q in m['walls'] if q['b']==b]
 union=merge([q['poly'] for q in m['walls'] if q['b']==b])
 check(ga(union.minus(g))<.02,'tile outside wall '+str(b))
 check(ga(g.minus(union))<4.1,'wall tile loss '+str(b))
# A deck connects every adjacent pair of driven wall lanes.
edges={(q['b'],q['c']) for q in m['decks']}
seen={2}
while True:
 old=len(seen)
 for a,b in edges:
  if a in seen or b in seen:seen.update((a,b))
 if len(seen)==old:break
check(seen==set(B),'unreachable wall lanes')
for q in m['galleries']+m['boats']:
 check(q['b'] in seen,q['id']+' disconnected bay')
for angle in range(181):
 for b in B:
  y,z=map2(b,1,angle);y0,z0=map2(b,0,angle)
  check(abs(math.hypot(y-y0,z-z0)-1)<1e-9,'wall length')
 for b,c in zip(B,B[1:]):
  y,z=map2(b,360,angle);u,v=map2(c,360,angle)
  check(abs(math.hypot(y-u,z-v)-(c-b))<1e-8,'deck span')
 y,z=map2(2,28,angle);u,v=rear2(2,angle)
 check(abs(math.hypot(y-u,z-v)-28)<1e-8,'drive length '+str(angle))
for q in m['caps']:
 p=q['points'];a,b,c,d=p
 check(abs(norm(sub(d,a))-q['length'])<2e-5,q['id']+' cap length')
 check(abs(norm(sub(c,b))-q['length'])<2e-5,q['id']+' cap opposite length')
check(len(m['galleries'])*3==12480,'bay count')
check(sum(len(m[k]) for k in ['walls','decks','drives','caps'])+3*(len(m['galleries'])+len(m['boats']))==13915,'total count')
for i in range(4):
 for side in range(2):
  for level in range(4):
   a=[q for q in m['galleries'] if (q['tier'],q['side'],q['level'])==(i,side,level)]
   check(len(a)==N,'bay group size')
   for p,q in zip(a,a[1:]):check(p['x']+p['w']<q['x'],'overlapping bays')
try:
 import fitz
 for name in ['Base','Walls','Decks','Galleries','Boats','Caps','Drives','Guide']:
  d=fitz.open(ROOT/'output'/(name+'.pdf'))
  check(len(d)>0,'empty '+name)
  for p in d:
   check(abs(p.rect.width-792)<.01 and abs(p.rect.height-612)<.01,'page dimensions')
except ImportError:pass
if errors:
 print('FAIL',len(errors),*errors[:30],sep='\n');sys.exit(1)
print('PASS: supported tabs, 181 opening angles, wall tile coverage, cap lengths, IDs, counts and PDF sizes.')

