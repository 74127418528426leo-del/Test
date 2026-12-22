"""The print nets and ideal rigid-paper linkage share these dimensions."""
from parts import *
T=.14
X=np.array([1.,0,0])
def unit(v):return v/np.linalg.norm(v)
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
# name, center x, width, upright height, distance from spine, leaf, driver height, x of links
CONFIG=[
 ('B',0,236,115,28,1,95,[-116,116]),
 ('H',0,130,85,40,0,40,[-26,26]),
 ('S',-94,46,60,55,0,33,[-94]),
 ('M',94,46,33,69,0,18,[94]),
 ('V',0,220,24,112,0,10,[-68,68])]
def motion(theta,b,d):
 a=d*b/(d+2*b);L=d+b-a
 A=b-a*math.cos(theta);D=a*math.sin(theta)
 C=(b-a)-(b*a/d)*(1-math.cos(theta))
 al=math.acos(max(-1,min(1,C/math.hypot(A,D))))-math.atan2(D,A)
 return a,L,al
def prepare():
 panels={}
 panels['B']=backdrop()
 panels['H']=silhouette('H Holy Family',130,85,'Holy_Family.png',FEET['H'],((80,70,1490,990),FAMILY_POINTS))
 panels['S']=silhouette('S Shepherds',46,60,'Shepherds.png',FEET['S'])
 panels['M']=silhouette('M Manger',46,33,'Manger.png',FEET['M'])
 panels['V']=verse_panel()
 floors=[floor(i,CONFIG) for i in range(2)]
 links={}
 for name,cx,w,H,b,s,d,xs in CONFIG:
  a,L,_=motion(math.pi,b,d)
  for j,x in enumerate(xs):links[(name,j)]=link('L'+name+str(j+1),L)
 st=star();pillars=[pillar('P Left'),pillar('P Right')];scrolls=[scroll_end('C Left'),scroll_end('C Right')]
 parts=floors+list(panels.values())+list(links.values())+[st]+pillars+scrolls
 return parts,floors,panels,links,st,pillars,scrolls
def build_mesh(data,mesh,theta,fit=1):
 parts,floors,panels,links,st,pillars,scrolls=data;mesh.start()
 co,si=math.cos(theta),math.sin(theta)
 E=[np.array([0.,1,0]),np.array([0.,co,si])]
 N=[np.array([0.,0,1]),np.array([0.,si,-co])]
 def patch(p,box,org,du,dv,**kw):
  x,y,_,_=box;mesh.add(p,rect(*box),np.array(org)-x*np.array(du)-y*np.array(dv),du,dv,**kw)
 for s,p in enumerate(floors):
  patch(p,(0,0,260,170),-130*X,X,E[s],flip=bool(s))
 for name,cx,w,H,b,s,d,xs in CONFIG:
  p=panels[name];e=E[s];nn=N[s];other=E[1-s]
  a,L,al=motion(theta,b,d)
  W=math.cos(al)*e+math.sin(al)*nn
  B=b*e
  front=unit(np.cross(X,-W))
  patch(p,(0,0,w,H),(cx-w/2)*X+B+H*W,X,-W)
  patch(p,(0,H,w,6),(cx-w/2)*X+B+.28*nn,X,e)
  for j,x in enumerate(xs):
   q=links[(name,j)];anchor=a*other;target=B+d*W
   v=(target-anchor)/L
   patch(q,(0,0,4,5),(x-2)*X+anchor+5*other,X,-other)
   patch(q,(0,5,4,L),(x-2)*X+anchor,X,v)
   patch(q,(0,L+5,4,5),(x-2)*X+target+(.28 if name=='B' else -.28)*front,X,W)
  if name=='V':
   beta=math.radians(20);c=math.cos(beta);sn=math.sin(beta);down=-W
   for pc,xx in zip(scrolls,[6,214]):
    cc=(cx-w/2+xx)*X+B+(H-2)*W+.31*front
    l=cc-3.5*c*X;r=cc+3.5*c*X
    patch(pc,(0,0,1.5,20),l-1.5*X,X,down)
    patch(pc,(1.5,0,3.5,20),l,c*X+sn*front,down)
    patch(pc,(5,0,3.5,20),cc+3.5*sn*front,c*X-sn*front,down)
    patch(pc,(8.5,0,1.5,20),r,X,down)
  if name=='B':
   # Two rigid star wings meet at a raised vertical ridge.
   C=(cx-w/2+125.1)*X+B+(H-20.4)*W+.31*front
   beta=math.radians(20);c=math.cos(beta);sn=math.sin(beta);down=-W
   left=C-9*c*X;right=C+9*c*X
   patch(st,(0,0,3,18),left-3*X-9*down,X,down)
   patch(st,(3,0,9,18),left-9*down,c*X+sn*front,down)
   patch(st,(12,0,9,18),C+9*sn*front-9*down,c*X-sn*front,down)
   patch(st,(21,0,3,18),right-9*down,X,down)
   for pc,xx in zip(pillars,[14,222]):
    cc=(cx-w/2+xx)*X+B+(H-16)*W+.31*front
    l=cc-4*c*X;r=cc+4*c*X
    patch(pc,(0,0,2,93),l-2*X,X,down)
    patch(pc,(2,0,4,93),l,c*X+sn*front,down)
    patch(pc,(6,0,4,93),cc+4*sn*front,c*X-sn*front,down)
    patch(pc,(10,0,2,93),r,X,down)

 return mesh.finish()
