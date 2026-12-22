"""Check the issued nets, link lengths and the moving geometry in millimetres."""
import os
os.environ.setdefault('OPENBLAS_NUM_THREADS','1')
from model import *
import json,hashlib
def inside(q,poly):
 x,y=q;v=False
 for (a,b),(c,d) in zip(poly,poly[1:]+poly[:1]):
  cross=(c-a)*(y-b)-(d-b)*(x-a)
  if abs(cross)<1e-7 and min(a,c)-1e-7<=x<=max(a,c)+1e-7 and min(b,d)-1e-7<=y<=max(b,d)+1e-7:return True
  if (b>y)!=(d>y) and x<(c-a)*(y-b)/(d-b)+a:v=not v
 return v
def intersect(a,b,c,d):
 def cross(p,q,r):return (q[0]-p[0])*(r[1]-p[1])-(q[1]-p[1])*(r[0]-p[0])
 return cross(a,b,c)*cross(a,b,d)<-1e-9 and cross(c,d,a)*cross(c,d,b)<-1e-9
def edges(p):return list(zip(p,p[1:]+p[:1]))
def bbox(p):return min(x for x,y in p),min(y for x,y in p),max(x for x,y in p),max(y for x,y in p)
def overlap(a,b):return a[0]<b[2] and b[0]<a[2] and a[1]<b[3] and b[1]<a[3]
class PatchAudit:
 def __init__(self):self.patches={}
 def start(self):self.patches={}
 def add(self,p,domain,origin,du,dv,**kw):
  def point(u,v):return np.array(origin)+u*np.array(du)+v*np.array(dv)
  self.patches.setdefault(p.name,[]).append(point)
 def finish(self):return self.patches
def check():
 data=prepare();parts=data[0];errors=[]
 for p in parts:
  for q in p.out:
   if not (-.001<=q[0]<=p.w+.001 and -.001<=q[1]<=p.h+.001):errors.append(p.name+' outside sheet')
  for i,h in enumerate(p.holes):
   if any(not inside(q,p.out) for q in h):errors.append(p.name+' hole outside '+str(i))
   for j in range(i):
    h2=p.holes[j]
    if overlap(bbox(h),bbox(h2)) and (inside(h[0],h2) or inside(h2[0],h) or any(intersect(a,b,c,d) for a,b in edges(h) for c,d in edges(h2))):
     errors.append(p.name+' overlapping holes '+str((i,j)))
 maxerr=0.;minrad=1e9
 for theta in np.linspace(0,math.pi,361):
  s=math.sin(theta/2);c=math.cos(theta/2);n=-.3*s;z=math.sqrt(1-n*n)
  k=s*n+c*z;m=s*z-c*n
  E=np.array([0.,1.,0.]);N=np.array([0.,0.,1.])
  other=np.array([0.,math.cos(theta),math.sin(theta)])
  maxerr=max(maxerr,abs(np.linalg.norm((12+40*k)*E+40*m*N-12*other)-40))
  P=np.array([4.,0.]);Q=np.array([12+20*k,20*m]);d=Q-P;dist=np.linalg.norm(d)
  minrad=min(minrad,49-(dist/4)**2)
  amp=math.sqrt(max(0,49-(dist/4)**2));perp=np.array([-d[1],d[0]])/dist
  pts=[P+d*i/4+(perp*amp if i%2 else 0) for i in range(5)]
  maxerr=max(maxerr,max(abs(np.linalg.norm(pts[i+1]-pts[i])-7) for i in range(4)))
  aa,gg=np.radians([18,65]);A=np.array([math.cos(aa),math.sin(aa),0])
  B=np.array([math.cos(aa),math.sin(aa)*math.cos(theta),math.sin(aa)*math.sin(theta)])
  norm=np.cross(A,B);l=np.linalg.norm(norm)
  norm=norm/l if l>1e-10 else np.array([math.sin(aa),-math.cos(aa),0.])
  w=(A+B)*math.cos(gg)/(1+np.dot(A,B));U=w-norm*math.sqrt(max(0,1-np.dot(w,w)))
  maxerr=max(maxerr,abs(np.linalg.norm(U)-1),abs(np.dot(A,U)-math.cos(gg)),abs(np.dot(B,U)-math.cos(gg)))
 joinerr=0.
 for theta in np.radians([.1,30,60,90,120,150,180]):
  patches=build_mesh(data,PatchAudit(),theta)
  for g in range(1,13):
   for row in range(1,7):
    name=f'G{g:02d}-W{row}';face,foot,*top=patches[name]
    y=0 if row==6 else 5;h=80 if row==6 else 40
    joinerr=max(joinerr,abs(np.linalg.norm(face(28,y+h)-foot(28,y+h))-.28))
    if top:joinerr=max(joinerr,abs(np.linalg.norm(face(28,5)-top[0](28,5))-.28))
   deck,tab=patches[f'G{g:02d}-DECK']
   joinerr=max(joinerr,abs(np.linalg.norm(deck(28,85)-tab(28,85))-.28))
   a,b,c=patches[f'G{g:02d}-DRIVER']
   joinerr=max(joinerr,np.linalg.norm(a(3,6)-b(3,6)),np.linalg.norm(b(3,46)-c(3,46)))
   a,*rest=patches[f'G{g:02d}-ACCORDION'];seq=[a]+rest
   for j,v in enumerate([3,10,17,24,31]):
    joinerr=max(joinerr,np.linalg.norm(seq[j](1.6,v)-seq[j+1](1.6,v)))
 if maxerr>1e-6 or minrad< -1e-6 or joinerr>1e-6:errors.append('Link length, patch join or V-fold constraint failed')
 result={'structural_pieces':len(parts)-2,'base_leaves':2,'gate_walls':72,'terrace_decks':12,
 'driving_links':12,'four_panel_accordions':12,'skywalks':24,'tree':1,
 'cut_openings':sum(len(p.holes) for p in parts),'sampled_angles':361,
 'maximum_link_constraint_error':float(maxerr),'maximum_patch_join_error':float(joinerr),'minimum_accordion_radicand':float(minrad),
 'errors':errors,'physical_build_tested':False,
 'scope':'Checks net bounds, hole containment and overlap, and ideal hinge lengths. Does not establish collision-free closure or material strength.'}
 (ROOT/'output'/'Checks.json').write_text(json.dumps(result,indent=2)+'\n')
 print(json.dumps(result,indent=2));assert not errors
if __name__=='__main__':check()
