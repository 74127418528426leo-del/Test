"""Run with python3 check.py. Tests ideal hinges and intentional bad inputs."""
from model import *
import json
from pathlib import Path
checks=[]
def check(name,ok,error=0):
 checks.append(dict(name=name,passed=bool(ok),error_mm=round(error,8)))
 if not ok:raise AssertionError((name,error))
def dist(a,b):return norm(sub(a,b))
for v in V:
 err=0;rise=0
 for i in range(181):
  t=i*pi/180;A,B,C=vfold(v['alpha'],v['gamma'],t)
  g=v['gamma']*pi/180
  err=max(err,abs(norm(A)-L),abs(norm(B)-L),abs(norm(C)-H),
          abs(dot(A,C)/(L*H)-cos(g)),abs(dot(B,C)/(L*H)-cos(g)))
  if i==180:rise=C[2]
 check(v['name']+' rigid face lengths and angles',err<1e-7,err)
 check(v['name']+' rises at 180 degrees',rise>0)
for r in ROOFS:
 err=0
 for i in range(181):
  A,B,C=roof(r['a'],r['b'],r['c'],r['d'],i*pi/180)
  err=max(err,abs(dist(A,C)-r['c']),abs(dist(B,C)-r['d']))
 check(r['name']+' roof lengths',err<1e-7,err)
 check(r['name']+' roof closes flat',abs(roof(r['a'],r['b'],r['c'],r['d'],0)[2][1])<1e-8)
err=0
for i in range(181):
 A,B,C,D,R,(k,m)=box(i*pi/180)
 err=max(err,abs(dist(A,C)-44),abs(dist(B,D)-44),abs(dist(C,D)-20),
         abs(dist(R,C)-44),abs(k*k+m*m-1))
check('Box walls, deck and driver preserve length',err<1e-7,err)
check('Box flat stack fits front leaf',12+44+20+6<=90)
check('V tab endpoints inside base', all(0<=90+cos(v['alpha']*pi/180)*s<=245 and
       abs(sin(v['alpha']*pi/180)*s)+T<70 for v in V for s in (START,END)))
# A wrong tab placement changes the required driver length.
A,B,C,D,R,_=box(pi);bad=dist((R[0]+3,R[1]),C)
check('Reject 3 mm displaced driver',abs(bad-44)>.1)
out=dict(passed=True,checks=checks,limits=['Zero-thickness idealization','No physical build or collision certification'])
Path(__file__).with_name('Checks.json').write_text(json.dumps(out,indent=2)+'\n')
print(len(checks),'checks passed')
