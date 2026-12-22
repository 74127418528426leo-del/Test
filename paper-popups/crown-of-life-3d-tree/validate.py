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
  es=edges(p.out)
  for i,(a,b) in enumerate(es):
   for j in range(i+2,len(es)):
    if i==0 and j==len(es)-1:continue
    if intersect(a,b,*es[j]):errors.append(p.name+' self-intersecting outline')
  for q in p.out:
   if not (-.001<=q[0]<=p.w+.001 and -.001<=q[1]<=p.h+.001):errors.append(p.name+' outside sheet')
  for i,h in enumerate(p.holes):
   if any(not inside(q,p.out) for q in h):errors.append(p.name+' hole outside '+str(i))
   for j in range(i):
    h2=p.holes[j]
    if overlap(bbox(h),bbox(h2)) and (inside(h[0],h2) or inside(h2[0],h) or any(intersect(a,b,c,d) for a,b in edges(h) for c,d in edges(h2))):
     errors.append(p.name+' overlapping holes '+str((i,j)))
 # Slot widths and their complementary ends are dimensioned in the same net.
 for p in parts[-2:]:
  ends=[q for q in p.out if abs(q[1]-55)<1e-7]
  if len(ends)!=2 or abs(abs(ends[0][0]-ends[1][0])-.8)>1e-7:
   errors.append(p.name+' invalid half-lap slot')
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
  aa,gg=np.radians([25,65]);A=np.array([math.cos(aa),math.sin(aa),0])
  B=np.array([math.cos(aa),math.sin(aa)*math.cos(theta),math.sin(aa)*math.sin(theta)])
  norm=np.cross(A,B);l=np.linalg.norm(norm)
  norm=norm/l if l>1e-10 else np.array([math.sin(aa),-math.cos(aa),0.])
  w=(A+B)*math.cos(gg)/(1+np.dot(A,B));U=w-norm*math.sqrt(max(0,1-np.dot(w,w)))
  maxerr=max(maxerr,abs(np.linalg.norm(U)-1),abs(np.dot(A,U)-math.cos(gg)),abs(np.dot(B,U)-math.cos(gg)))
 # All added footprints must lie on solid canopy paper.
 def clash(a,b):
  return any(inside(x,b) for x in a) or any(inside(x,a) for x in b) or any(intersect(w,x,y,z) for w,x in edges(a) for y,z in edges(b))
 for ti,(p,coords,root,scale) in enumerate(data[-3]):
  occupied=[]
  if ti==0:
   core=tree()[0]
   for sign in [1,-1]:
    for dx,y in FRUIT_POS:
     q=rect(60+sign*dx-5.5,y-5.5,11,11)
     if not all(inside(v,core.out) for v in q) or any(clash(q,h) for h in core.holes+occupied):errors.append('Fruit footprint overlaps or leaves canopy')
     occupied.append(q)
  original=tree(False,ti)[0]
  for sign in [1,-1]:
   for dx,y,vx,vy in BOUGH_SITES[ti]:
    a=np.array([60+sign*dx,y]);v=unit2(np.array([sign*vx,vy]));u=np.array([sign*v[1],-abs(v[0])])
    q=[tuple(a-u*t-v*w) for t,w in [(0,0),(5,0),(5,5),(0,5)]]
    if not all(inside(vv,original.out) for vv in q) or any(clash(q,h) for h in original.holes+occupied):
     errors.append('Bough tab overlaps or leaves canopy '+str((ti,sign,dx,y)))
    occupied.append(q)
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
  for p,coords,root,scale in data[-3]:
   f,g,*_=patches[p.name];O,A,B,C=coords
   for q in [O,C]:joinerr=max(joinerr,np.linalg.norm(f(*q)-g(*q)))
  for p,net in (data[-2] if theta>=math.pi-1e-7 else []):
   apex,cs,tabs,seam=net;seq=patches[p.name]
   for j in range(4):
    face,tab=seq[2*j:2*j+2]
    joinerr=max(joinerr,np.linalg.norm(face(*cs[j])-tab(*cs[j])),
                np.linalg.norm(face(*cs[j+1])-tab(*cs[j+1])))
   joinerr=max(joinerr,np.linalg.norm(seq[0](*apex)-seq[6](*apex)))
  for p,ti,sign,site in (data[-1] if theta>=math.pi-1e-7 else []):
   f,g,tab=patches[p.name];scale=data[-3][ti][3]
   for y in [0,25*scale]:joinerr=max(joinerr,np.linalg.norm(f(11*scale,y)-g(11*scale,y)))
   joinerr=max(joinerr,np.linalg.norm(f(11*scale,25*scale)-tab(11*scale,25*scale)))
 if maxerr>1e-6 or minrad< -1e-6 or joinerr>1e-6:errors.append('Link length, patch join or V-fold constraint failed')
 result={'structural_pieces':len(parts)-2,'base_leaves':2,'gate_walls':72,'terrace_decks':12,
 'driving_links':12,'four_panel_accordions':12,'skywalks':24,'tree_layers':3,'slotted_sculpture_profiles':2,'raised_boughs':24,'faceted_fruits':12,
 'cut_openings':sum(len(p.holes) for p in parts),'sampled_angles':361,
 'maximum_link_constraint_error':float(maxerr),'maximum_patch_join_error':float(joinerr),'minimum_accordion_radicand':float(minrad),
 'errors':errors,'physical_build_tested':False,
 'scope':'Checks net bounds, hole containment and overlap, and ideal hinge lengths. Does not establish collision-free closure or material strength.'}
 (ROOT/'output'/'Checks.json').write_text(json.dumps(result,indent=2)+'\n')
 print(json.dumps(result,indent=2));assert not errors
if __name__=='__main__':check()
