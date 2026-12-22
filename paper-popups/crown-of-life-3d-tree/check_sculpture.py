"""Check open sculpture faces against the other tree faces, in the ideal model."""
import os
os.environ.setdefault('OPENBLAS_NUM_THREADS','1')
from model import *
from validate import PatchAudit,inside
import json

def clip(poly,value):
 out=[]
 for a,b in zip(poly,poly[1:]+poly[:1]):
  va,vb=value(a),value(b)
  if va>=-1e-8:out.append(a)
  if (va>0)!=(vb>0):
   out.append(tuple(np.array(a)+(np.array(b)-a)*va/(va-vb)))
 return out

def face(fn,outline,holes=()):
 o=fn(0,0);u=fn(1,0)-o;v=fn(0,1)-o;n=unit(np.cross(u,v))
 def solid(q):
  d=q-o;uv=(float(np.dot(d,u)/np.dot(u,u)),float(np.dot(d,v)/np.dot(v,v)))
  return inside(uv,outline) and not any(inside(uv,h) for h in holes)
 return [fn(*q) for q in outline],o,n,solid

def crosses(A,B):
 av,ao,an,ain=A;bv,bo,bn,bin=B
 for vs,o,n,test in [(av,bo,bn,bin),(bv,ao,an,ain)]:
  for a,b in zip(vs,vs[1:]+vs[:1]):
   da,db=np.dot(a-o,n),np.dot(b-o,n)
   if da*db< -1e-8 and test(a+(b-a)*da/(da-db)):return True
 return False

def check():
 data=prepare();patch=build_mesh(data,PatchAudit(),math.pi);targets=[]
 for p,coords,root,s in data[-3]:
  for side,fn in enumerate(patch[p.name][:2]):
   poly=clip(p.out,lambda q:(q[0]-60*s)*(1 if side==0 else -1))
   poly=clip(poly,lambda q:q[1]-(8*s+abs(q[0]-60*s)/math.tan(math.radians(65))))
   holes=[h for h in p.holes if (h[0][0]-60*s)*(1 if side==0 else -1)>0]
   targets.append((p.name,face(fn,poly,holes)))
 for p,ti,sign,site in data[-1]:
  f,g,tab=patch[p.name];s=data[-3][ti][3]
  for fn,poly in [(f,clip(clip(p.out,lambda q:11*s-q[0]),lambda q:25*s-q[1])),
                  (g,clip(clip(p.out,lambda q:q[0]-11*s),lambda q:25*s-q[1]))]:
   targets.append((p.name,face(fn,poly)))
 for p,net in data[-2]:
  apex,cs,tabs,seam=net
  for j in range(4):targets.append((p.name,face(patch[p.name][2*j],[apex,cs[j],cs[j+1]])))
 hits=set()
 for p in data[0][-2:]:
  A=face(patch[p.name][0],p.out,p.holes)
  for name,B in targets:
   if crosses(A,B):hits.add((p.name,name))
 result={'opening_degrees':180,'profile_face_crossings':sorted(hits),
         'scope':'Ideal face crossings against canopy, boughs and fruit. Excludes tabs, coplanar contact and paper thickness.',
         'physical_tested':False}
 (ROOT/'output'/'Sculpture_Check.json').write_text(json.dumps(result,indent=2)+'\n')
 print(json.dumps(result,indent=2));assert not hits
if __name__=='__main__':check()
