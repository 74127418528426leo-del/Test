"""Compare browser geometry with Python at every degree of opening."""
from model import *
import subprocess,json
from pathlib import Path
root=Path(__file__).resolve().parent
js="""const g=require('./viewer.js');let o={};for(let [m,n] of [['v',4],['roof',2],['box',1]])for(let j=0;j<n;j++){let a=[];for(let k=0;k<=180;k++)a.push(g.points(m,j,k*Math.PI/180));o[m+j]=a}process.stdout.write(JSON.stringify(o));"""
data=json.loads(subprocess.check_output(['node','-e',js],cwd=root))
err=0
def compare(actual,expected):
 global err
 for k,v in expected.items():
  err=max(err,max(abs(a-b) for a,b in zip(actual[k],v)))
for j,v in enumerate(V):
 for i in range(181):
  a,b,c=vfold(v['alpha'],v['gamma'],i*pi/180)
  compare(data['v'+str(j)][i],dict(O=(0,0,0),A=a,B=b,C=c))
for j,v in enumerate(ROOFS):
 for i in range(181):
  a,b,c=roof(v['a'],v['b'],v['c'],v['d'],i*pi/180)
  compare(data['roof'+str(j)][i],dict(A=a,B=b,C=c))
for i in range(181):
 a,b,c,d,r,_=box(i*pi/180)
 compare(data['box0'][i],dict(A=a,B=b,C=c,D=d,R=r))
assert err<1e-7,err
print('1,267 browser poses match Python. Maximum coordinate error',err,'mm')
