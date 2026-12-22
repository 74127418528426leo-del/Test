"""Rigid panels, folding tabs and their exact hinge positions."""
from parts import *
from functools import lru_cache
T=.14
def unit(v):return v/np.linalg.norm(v)
def clip_segment(a,b,domain):
 a=np.array(a,float);b=np.array(b,float);d=b-a
 D=np.array(domain,float);area=sum(np.cross(D[(i+1)%len(D)]-D[i],D[(i+2)%len(D)]-D[(i+1)%len(D)]) for i in range(len(D)))
 sg=1 if area>0 else -1;lo=0.;hi=1.
 for p,q in zip(D,np.roll(D,-1,axis=0)):
  e=q-p;v=sg*(e[0]*(a[1]-p[1])-e[1]*(a[0]-p[0]));w=sg*(e[0]*d[1]-e[1]*d[0])
  if abs(w)<1e-10:
   if v< -1e-7:return None
  elif w>0:lo=max(lo,-v/w)
  else:hi=min(hi,-v/w)
  if hi-lo<1e-8:return None
 return a+lo*d,a+hi*d
class Mesh:
 def __init__(self,parts):
  self.parts=parts;self.cache={};self.v=[];self.uv=[];self.ids=[];self.flags=[]
 def local(self,p,domain,double):
  key=(id(p),tuple(map(tuple,domain)),double)
  if key in self.cache:return self.cache[key]
  vv=[];uv=[];ids=[];fl=[];idx=self.parts.index(p)
  def tri(a,b,c,tid,flag):
   vv.extend([a,b,c]);uv.extend([[q[0]*S,q[1]*S] for q in [a,b,c]]);ids.append(tid);fl.append(flag)
  def vertex(q,z):return [q[0],q[1],z]
  for z,flag in [(T,0),(-T,3)]:
   for i in range(1,len(domain)-1):
    tri(vertex(domain[0],z),vertex(domain[i],z),vertex(domain[i+1],z),idx+(len(self.parts) if flag==3 else 0),flag)
  for contour in [p.out]+p.holes:
   for a,b in zip(contour,contour[1:]+contour[:1]):
    seg=clip_segment(a,b,domain)
    if seg is None:continue
    a,b=seg;a0=vertex(a,-T);a1=vertex(a,T);b0=vertex(b,-T);b1=vertex(b,T)
    tri(a0,b0,b1,-1,0);tri(a0,b1,a1,-1,0)
  out=(np.array(vv,float).reshape(-1,3,3),np.array(uv,np.float32).reshape(-1,3,2),
       np.array(ids,np.int32),np.array(fl,np.int32))
  self.cache[key]=out;return out
 def add(self,p,domain,origin,du,dv,double=False,flip=False):
  v,uv,ids,flags=self.local(p,domain,double)
  du=np.array(du);dv=np.array(dv);n=unit(np.cross(du,dv))
  if flip:n=-n
  M=np.array([du,dv,n]);world=v@M+np.array(origin)
  normals=np.cross(world[:,1]-world[:,0],world[:,2]-world[:,0])
  length=np.linalg.norm(normals,axis=1);normals/=np.maximum(length,1e-12)[:,None]
  # For faces, use the chosen printed-side orientation, independent of winding.
  face=ids>=0
  normals[face]=n
  back=face&(flags==3)
  normals[back]=-n
  # The second printed face of a double-sided tree is on the negative side.
  if double:
   localz=v[:,0,2];normals[face&(localz<0)]=-n
  self.v.append(world.astype('float32'));self.uv.append(uv);self.ids.append(ids)
  self.flags.append(flags);self.normals.append(normals.astype('float32'))
 def start(self):self.v=[];self.uv=[];self.ids=[];self.flags=[];self.normals=[]
 def finish(self):
  return tuple(np.concatenate(a) for a in [self.v,self.uv,self.ids,self.flags,self.normals])
def prepare():
 floors=[floor(False),floor(True)]
 walls=[[wall(g,r) for r in range(6)] for g in range(12)]
 decks=[deck(g) for g in range(12)];drivers=[driver(g) for g in range(12)]
 skies=[skywalk(i) for i in range(24)]
 accs=[accordion(i) for i in range(12)]
 tr,tn=tree()
 parts=floors+[p for row in walls for p in row]+decks+drivers+[tr]+skies+accs
 return parts,floors,walls,decks,drivers,tr,tn,skies,accs
def build_mesh(data,mesh,theta):
 parts,floors,walls,decks,drivers,tr,tn,skies,accs=data;mesh.start()
 co,si=math.cos(theta),math.sin(theta)
 E=[np.array([0.,1,0]),np.array([0.,co,si])]
 N=[np.array([0.,0,1]),np.array([0.,si,-co])]
 X=np.array([1.,0,0]);s=math.sin(theta/2);c=math.cos(theta/2)
 n=-12/40*s;z=math.sqrt(1-n*n);k=s*n+c*z;m=s*z-c*n
 def add_rect(p,box,org,du,dv,**kw):
  # org is the physical position of this patch's upper-left corner.
  # The UV domain can begin partway down the complete printed net.
  x,y,_,_=box
  mesh.add(p,rect(*box),np.array(org)-x*np.array(du)-y*np.array(dv),du,dv,**kw)
 for side,p in enumerate(floors):
  add_rect(p,(0,0,480,180),-240*X,X,E[side],flip=bool(side))
 for g,xc in enumerate(CENTERS):
  side=int(g>=6);sg=1 if side==0 else -1;e=E[side];nn=N[side];other=1-side
  xx=sg*X
  def loc(u,y,zz):return (xc+sg*(u-28))*X+y*e+zz*nn
  for r,b in enumerate(BAYS):
   p=walls[g][r];H=80 if r==5 else 40;top=0 if r==5 else 5
   # Main wall includes the driver ear on the first wall.
   w=62 if r==0 else 56
   add_rect(p,(0,top,w,H),loc(0,b+H*k,H*m),xx,-k*e-m*nn)
   # The gold foot lies on the leaf.
   add_rect(p,(0,top+H,56,6),loc(0,b,0)+.28*nn,xx,-e)
   if r<5:
    add_rect(p,(0,0,56,5),loc(0,b+40*k+5,40*m)-.28*nn,xx,-e)
  p=decks[g]
  add_rect(p,(0,0,56,85),loc(0,12+40*k,40*m),xx,e)
  # Deck's final tab is folded down the last wall.
  add_rect(p,(0,85,56,6),loc(0,97+40*k,40*m)+.28*np.cross(xx,-k*e-m*nn),xx,-k*e-m*nn)
  p=drivers[g];x=xc+sg*28
  def dx(u):return (x+sg*u)*X
  anchor=12*E[other];target=(12+40*k)*e+40*m*nn
  free=(target-anchor)/40
  add_rect(p,(0,0,6,6),dx(0)+18*E[other],sg*X,-E[other])
  add_rect(p,(0,6,6,40),dx(0)+anchor,sg*X,free)
  add_rect(p,(0,46,6,6),dx(0)+target,sg*X,-k*e-m*nn)
  # A four-panel pleated link joins the first wall to its leaf.
  p=accs[g];P0=np.array([4.,0.]);Q=np.array([12+20*k,20*m])
  d=Q-P0;dist=np.linalg.norm(d);perp=np.array([-d[1],d[0]])/dist
  amp=math.sqrt(max(0,49-(dist/4)**2))
  pts=[P0+d*i/4+(perp*amp if i%2 else 0) for i in range(5)]
  def accorg(yz):return (xc+sg*(16.5-28))*X+yz[0]*e+yz[1]*nn
  add_rect(p,(0,0,3.2,3),accorg(np.array([1.,0.])),xx,e)
  for i in range(4):
   add_rect(p,(0,3+7*i,3.2,7),accorg(pts[i]),xx,
            ((pts[i+1]-pts[i])[0]*e+(pts[i+1]-pts[i])[1]*nn)/7)
  add_rect(p,(0,31,3.2,3),accorg(Q),xx,k*e+m*nn)
 # Twenty-four equal-height skywalks connect adjacent terrace decks.
 index=0
 for side in [0,1]:
  sg=1 if side==0 else -1;e=E[side];nn=N[side]
  for left in [0,1,3,4]:
   xc=CENTERS[(0 if side==0 else 6)+left]
   for yy in [0,34,68]:
    p=skies[index];index+=1
    org=(xc+sg*(28-4))*X+(12+40*k+yy)*e+(40*m+.30)*nn
    mesh.add(p,rect(0,0,22,5),org,sg*X,e)
 # One continuous V-fold tree crosses the spine.
 O,A,B,C=tn;root=-34*X
 aa,gg=np.radians([18,65]);A3=np.array([math.cos(aa),math.sin(aa),0.])
 B3=np.array([math.cos(aa),math.sin(aa)*co,math.sin(aa)*si])
 norm=np.cross(A3,B3);l=np.linalg.norm(norm)
 norm=norm/l if l>1e-10 else np.array([math.sin(aa),-math.cos(aa),0.])
 w=(A3+B3)*math.cos(gg)/(1+np.dot(A3,B3));U=w-norm*math.sqrt(max(0,1-np.dot(w,w)))
 dest=[root,root+52*A3,root+52*B3,root+110*U]
 p=tr
 for src,dst,domain in [
  ([O,A,C],[dest[0],dest[1],dest[3]],[O,(120,8+60/math.tan(gg)),(120,124),(60,124)]),
  ([O,C,B],[dest[0],dest[3],dest[2]],[O,(60,124),(0,124),(0,8+60/math.tan(gg))])]:
  mat=np.linalg.solve(np.array([[q[0],q[1],1] for q in src]),np.array(dst))
  mesh.add(p,domain,mat[2],mat[0],mat[1],double=True)
 # Glue tabs are on the corresponding leaves.
 O=np.array(O);a=np.radians(18);ga=np.radians(65)
 for sign,side in [(1,0),(-1,1)]:
  d=np.array([sign*math.sin(ga),math.cos(ga)]);n=np.array([sign*math.cos(ga),-math.sin(ga)])
  poly=[O+3*d,O+26*d,O+26*d+6*n,O+3*d+6*n]
  # The physical leaf pad is rotated to the base-ray angle.
  leafdir=math.cos(a)*X+math.sin(a)*E[side]
  leafout=-math.sin(a)*X+math.cos(a)*E[side]
  dst=[root+3*leafdir,root+26*leafdir,root+26*leafdir+6*leafout]
  src=poly[:3];mat=np.linalg.solve(np.array([[q[0],q[1],1] for q in src]),np.array(dst))
  mesh.add(p,poly,mat[2],mat[0],mat[1])
 return mesh.finish()
