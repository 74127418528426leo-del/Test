"""Four hand-fitted Ferris wheels. Local coordinates follow the city wall planes."""
from design import *
import math
FRAME=[(-12,6),(-8,6),(0,26),(8,6),(12,6),(2,32),(-2,32)]
GOLD='#e1b66e';TEAL='#4f9295';CORAL='#b96c57';DARK='#745449'
def polar(r,a):
 t=math.radians(a);return (r*math.cos(t),r*math.sin(t))
def ring(r,a):
 x,z=polar(r,a);return (x,31+z)
def angles():
 return [j*45+t for j in range(8) for t in (-3,3,12.75,22.5,32.25)]
def wheel_outer():return [ring(18,a) for a in angles()]
def holes():
 for j in range(8):
  aa=[j*45+t for t in (3,12.75,22.5,32.25,42)]
  yield [ring(16.2,a) for a in aa]+[ring(2.2,a) for a in aa[::-1]]
def wheel_pieces():
 aa=angles()
 for i,a in enumerate(aa):
  b=aa[(i+1)%len(aa)]
  yield [ring(18,a),ring(18,b),ring(16.2,b),ring(16.2,a)],(GOLD if i%5==0 else TEAL)
  yield [(0,31),ring(2.2,a),ring(2.2,b)],GOLD
 for j in range(8):
  a=j*45-3;b=j*45+3
  yield [ring(2.2,a),ring(16.2,a),ring(16.2,b),ring(2.2,b)],GOLD
def wheels(ps):
 for p in ps:
  if p['style']=='fair':
   yield dict(id='W'+p['id'],side=p['side'],x=p['x']+56,lo=p['lo']+3,hi=p['hi']-3,plot=p['id'])
def faces(ps):
 for q in wheels(ps):
  s=q['side'];x=q['x'];lo=q['lo'];hi=q['hi']
  for b in (lo,hi):
   p=[(x+u,b,h) for u,h in FRAME]
   yield s,p,DARK,[(0,0)]*len(p)
  for p,col in wheel_pieces():
   yield s,[(x+u,lo-.25,h) for u,h in p],col,[(0,0)]*len(p)
  yield s,[(x-1.5,lo,30),(x+1.5,lo,30),(x+1.5,hi,30),(x-1.5,hi,30)],GOLD,[(0,0)]*4
