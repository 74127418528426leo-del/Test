"""Check the actual printable contours and ideal zero-thickness linkage."""
from design import *
from itertools import combinations
from pathlib import Path
import json
m=json.loads((ROOT/'model.json').read_text()); checks=[]
def check(name,ok,detail=''):
 checks.append(dict(name=name,passed=bool(ok),detail=detail))
 if not ok: print('FAIL',name,detail)
P=m['panels']
for k,p in P.items():
 r=p['rings'];g=geometry(r)
 check(k+' connected after 0.5 mm inset',len(g.buffer(-.5).polys(.05))==1)
 check(k+' bounded',all(0<=x<=W and 0<=h<=H and p['b']+h<=D for ring in r for x,h in ring))
 for l,u in p['feet']:
  check(f'{k} foot {l} attached',solid(r,l,u,0.001,.75))
for n,a,b,l,u,h in m['links']:
 check(f'Link {n} donor contact',solid(P[a]['rings'],l,u,h-TAB,h-.001))
 check(f'Link {n} receiver contact',solid(P[b]['rings'],l,u,h+.001,h+TAB))
 check(f'Link {n} adjacent planes',P[b]['b']>P[a]['b'] and not any(P[a]['b']<v['b']<P[b]['b'] for v in P.values()))
for l,u in m['drivers']:
 check(f'Driver {l} contact',solid(P['A']['rings'],l,u,60,66))
for k,shapes in [('C',[m['inlay']]),('D',[[p] for p in m['petals']])]:
 for i,r in enumerate(shapes):
  check(f'{k} relief {i+1} within panel',not occupied(geometry(r).minus(geometry(P[k]['rings']))))
feet=[(p['b'],l,u,k) for k,p in P.items() for l,u in p['feet']]
check('Base feet do not overlap',all(not (b==c and max(l,v)<min(u,w)) for (b,l,u,k),(c,v,w,j) in combinations(feet,2)))
def point(x,b,h,t):
 s=sin(t/2);c=cos(t/2);ny=-OFFSET/ARM*s;nz=sqrt(1-ny*ny)
 k=s*ny+c*nz;z=s*nz-c*ny
 return (x,-(b+h*k),h*z)
def rear(x,b,h,t):return (x,-b*cos(t)+h*sin(t),b*sin(t)+h*cos(t))
def dist(a,b):return sqrt(sum((x-y)**2 for x,y in zip(a,b)))
err=0
for i in range(181):
 t=pi*i/180
 for n,a,b,l,u,h in m['links']:
  err=max(err,abs(dist(point(l,P[a]['b'],h,t),point(l,P[b]['b'],h,t))-(P[b]['b']-P[a]['b'])))
 for l,u in m['drivers']:
  err=max(err,abs(dist(rear(l,8,0,t),point(l,8,60,t))-60))
check('181 opening angles preserve link and driver lengths',err<1e-8,f'max error {err:.3g} mm')
check('Negative control rejects missing contact',not solid(P['C']['rings'],1,5,60,65))
check('Negative control rejects a hole',not solid(P['A']['rings'],120,130,60,65))
check('Negative control rejects disconnected relief',occupied(poly(rectangle(0,0,2,2)).minus(geometry(P['C']['rings']))))
letters=json.loads((ROOT/'letters.json').read_text())
for k,groups in letters.items():
 plate=geometry(P[k]['rings'])
 check(k+' embossed outlines on plaque',all(not occupied(geometry(g).minus(plate)) for g in groups))
check('Natural Earth map source valid',len(json.loads((ROOT/'natural-earth-land.geojson').read_text())['features'])>100)
out=dict(passed=all(c['passed'] for c in checks),checks=checks,limitations=['Ideal zero-thickness geometry only.','No physical paper prototype or collision test of real paper thickness.','Print scaling, glue, stiffness and assembly tolerances affect closure.'])
(ROOT/'output/Checks.json').write_text(json.dumps(out,indent=2))
print(len(checks),'checks,',sum(c['passed'] for c in checks),'passed')
assert out['passed']
