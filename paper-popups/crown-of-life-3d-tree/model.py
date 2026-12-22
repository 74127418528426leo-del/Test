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
 trees=tree_layers();tr,tn,_,_=trees[0]
 fruits=[fruit(i) for i in range(12)]
 boughs=[]
 for ti,(_,_,_,scale) in enumerate(trees):
  for sign in [1,-1]:
   for site in BOUGH_SITES[ti]:
    boughs.append((bough(len(boughs),scale),ti,sign,site))
 parts=floors+[p for row in walls for p in row]+decks+drivers+[t[0] for t in trees]+skies+accs+[f[0] for f in fruits]+[b[0] for b in boughs]+[sculpture(False),sculpture(True)]
 return parts,floors,walls,decks,drivers,tr,tn,skies,accs,trees,fruits,boughs
def build_mesh(data,mesh,theta,fit=1.):
 parts,floors,walls,decks,drivers,tr,tn,skies,accs,trees,fruits,boughs=data;mesh.start()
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
  add_rect(p,(0,0,520,180),-260*X,X,E[side],flip=bool(side))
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
 # Three parallel, nested V-folds rise from separate spine roots.
 aa,gg=np.radians([25,65]);A3=np.array([math.cos(aa),math.sin(aa),0.])
 B3=np.array([math.cos(aa),math.sin(aa)*co,math.sin(aa)*si])
 norm=np.cross(A3,B3);l=np.linalg.norm(norm)
 norm=norm/l if l>1e-10 else np.array([math.sin(aa),-math.cos(aa),0.])
 w=(A3+B3)*math.cos(gg)/(1+np.dot(A3,B3));U=w-norm*math.sqrt(max(0,1-np.dot(w,w)))
 main_mats=[];layer_mats=[]
 for ti,(p,coords,rootx,scale) in enumerate(trees):
  O,A,B,C=coords;root=rootx*X
  dest=[root,root+52*scale*A3,root+52*scale*B3,root+110*scale*U]
  lm=[]
  for src,dst,domain in [
   ([O,A,C],[dest[0],dest[1],dest[3]],[O,(120*scale,(8+60/math.tan(gg))*scale),(120*scale,124*scale),(60*scale,124*scale)]),
   ([O,C,B],[dest[0],dest[3],dest[2]],[O,(60*scale,124*scale),(0,124*scale),(0,(8+60/math.tan(gg))*scale)])]:
   mat=np.linalg.solve(np.array([[q[0],q[1],1] for q in src]),np.array(dst))
   mesh.add(p,domain,mat[2],mat[0],mat[1],double=True)
   lm.append(mat)
   if ti==0:main_mats.append(mat)
  layer_mats.append(lm)
  for sign,side in [(1,0),(-1,1)]:
   d=np.array([sign*math.sin(gg),math.cos(gg)]);n=np.array([sign*math.cos(gg),-math.sin(gg)])
   poly=[O+3*scale*d,O+8*scale*d,O+8*scale*d+4*scale*n,O+3*scale*d+4*scale*n]
   leafdir=math.cos(aa)*X+math.sin(aa)*E[side]
   leafout=-math.sin(aa)*X+math.cos(aa)*E[side]
   dst=[root+3*scale*leafdir,root+8*scale*leafdir,root+8*scale*leafdir+4*scale*leafout]
   mat=np.linalg.solve(np.array([[q[0],q[1],1] for q in poly[:3]]),np.array(dst))
   mesh.add(p,poly,mat[2],mat[0],mat[1])
 # Removable boughs and fruit are fitted with the card fully open.
 # The three V-folds themselves move continuously with the leaves.
 if theta<math.pi-1e-7:return mesh.finish()
 # Two slotted upright profiles form a hand-fitted cross sculpture.
 # It is installed only at 180 degrees and removed before closing.
 for p,cross in [(parts[-2],False),(parts[-1],True)]:
  if not cross:
   origin=np.array([-48.,30.,100.]);du=np.array([1.,0,0]);dv=np.array([0.,0,-1.])
   footdir=np.array([0.,1.,0.])
   tabs=[(40,5),(51,5)]
  else:
   origin=np.array([0.,30.-48,100.]);du=np.array([0.,1.,0]);dv=np.array([0.,0,-1.])
   footdir=np.array([1.,0.,0.]);tabs=[(48-7*.85,4*.85)]
  if fit<=0:continue
  origin=origin+np.array([0.,0.,75*(1-min(1.,fit))])
  mesh.add(p,rect(0,0,96,100),origin,du,dv,double=True)
  for x,w in tabs:
   o=origin+x*du+100*dv
   mesh.add(p,rect(x,100,w,6),o-x*du-100*footdir,du,footdir)
 # The twelve fruit pyramids are hand-fitted to the open tree faces.
 for i,(p,net) in enumerate(fruits):
  sign=1 if i<6 else -1;cx,cy=FRUIT_POS[i%6];cx=60+sign*cx
  mat=main_mats[0 if sign==1 else 1]
  u,v=mat[0],mat[1];normal=unit(np.cross(u,v))
  center=mat[2]+cx*u+cy*v
  corners=[center+u*x+v*y for x,y in [(-4,-4),(4,-4),(4,4),(-4,4)]]
  tip=center+4*normal;apex,cs,tabs,seam=net
  def mapped(src,dst,domain):
   M=np.linalg.solve(np.array([[q[0],q[1],1] for q in src]),np.array(dst))
   mesh.add(p,domain,M[2],M[0],M[1],double=True)
  for j in range(4):
   A,B=cs[j:j+2];a,b=corners[j],corners[(j+1)%4]
   mapped([apex,A,B],[tip,a,b],[apex,A,B])
   d=unit(B-A);n=unit((A+B)/2-apex);edge=unit(b-a);out=unit((a+b)/2-center)
   mapped([A,B,A+n],[a,b,a+out],tabs[j])
  A=cs[4];n=unit(seam[1]-seam[0]);edge=unit(tip-corners[0])
  toward=corners[1]-corners[0];toward=unit(toward-edge*np.dot(toward,edge))
  mapped([A,apex,A+n],[corners[0],tip,corners[0]+toward],seam)
 # Raised, creased boughs attach by a single flat tab to each canopy.
 for p,ti,sign,site in boughs:
  dx,y,vx,vy=site;scale=trees[ti][3];M=layer_mats[ti][0 if sign==1 else 1]
  anchor=M[2]+(60+sign*dx)*scale*M[0]+y*scale*M[1]
  v=unit2(np.array([sign*vx,vy]));u=np.array([sign*v[1],-abs(v[0])])
  V=unit(v[0]*M[0]+v[1]*M[1]);U=unit(u[0]*M[0]+u[1]*M[1])
  N=unit(np.cross(M[0],M[1]))
  ga,be=np.radians([35,40] if ti==0 else [8,10])
  D=V*math.cos(ga)+N*math.sin(ga);Nt=N*math.cos(ga)-V*math.sin(ga)
  U2=U*math.cos(be)+Nt*math.sin(be)
  mesh.add(p,rect(0,0,11*scale,25*scale),anchor-11*scale*U+25*scale*D,U,-D,double=True)
  mesh.add(p,rect(11*scale,0,11*scale,25*scale),anchor-11*scale*U2+25*scale*D,U2,-D,double=True)
  mesh.add(p,rect(6*scale,25*scale,5*scale,5*scale),anchor-11*scale*U+25*scale*V,U,-V)
 return mesh.finish()
