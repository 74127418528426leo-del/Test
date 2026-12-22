"""Map each printed face to the corresponding hinged position."""
from scene import *
def poses(bases,parts,t,show_pyramid=False,travel=4):
 v1,v2,outer,inner,roofp,acc,driver,link,slider,guide,boat,pyr=parts[:12]
 F=[]
 def q(p,x0,y0,x1,y1,a,b,c,holes=None):
  F.append(quad(p,x0,y0,x1,y1,[a,b,c],holes))
 def V(x,y,z=0):return np.array([x,y,z],float)
 q(bases[0],0,0,254,120,V(-127,0),V(127,0),V(-127,120))
 q(bases[1],0,0,254,120,V(-127,0),V(127,0),V(-127,120*math.cos(t),120*math.sin(t)))
 for p,ox in [(v1,-122),(v2,68)]:
  a,g=np.radians([32,55]);O=V(ox,0)
  A,B,C=vgeom(t);A+=O;B+=O;C+=O
  o=np.array([60.,8.]);na=o+54*np.array([math.sin(g),math.cos(g)])
  nb=o+54*np.array([-math.sin(g),math.cos(g)]);nc=o+[0,60]
  for s,d in [([o,na,nc],[O,A,C]),([o,nc,nb],[O,C,B])]:
   F.append(face(p,list(map(tuple,s)),d,list(map(tuple,s))))
 for p,(ox,hh) in zip(parts[12:],TREES):
  O=V(ox,0);A,B,C=vgeom(t,20,40,16,hh);A+=O;B+=O;C+=O
  o=np.array([25.,4.]);g=math.radians(40)
  a=o+16*np.array([math.sin(g),math.cos(g)]);b=o+16*np.array([-math.sin(g),math.cos(g)]);c=o+[0,hh]
  for src,dst in [([o,a,c],[O,A,C]),([o,c,b],[O,C,B])]:
   F.append(face(p,list(map(tuple,src)),dst,list(map(tuple,src))))
 k,m=boxgeom(t)
 for p,x,w,b,d,h in [(outer,-62,70,28,26,46),(inner,-50,46,34,14,20)]:
  def pt(u,y,z=0):return V(x+u,y,z)
  def wall(u,hh,back=False):return pt(u,b+(d if back else 0)+hh*k,hh*m)
  q(p,0,6,w,6+h,wall(0,0),wall(w,0),wall(0,h),[p.holes[0]])
  q(p,0,6+h,w,6+h+d,wall(0,h),wall(w,h),wall(0,h,True))
  q(p,0,6+h+d,w,6+2*h+d,wall(0,h,True),wall(w,h,True),wall(0,0,True),[p.holes[1]])
  q(p,0,0,w,6,pt(0,b-6),pt(w,b-6),pt(0,b))
  q(p,0,6+2*h+d,w,12+2*h+d,pt(0,b+d),pt(w,b+d),pt(0,b+d+6))
 # Rear leaf driver, with glue tabs on rear leaf and front wall
 r=V(0,28*math.cos(t),28*math.sin(t));c=V(0,28+46*k,46*m)
 def shift(p,x):return p+V(x,0)
 q(driver,0,6,8,52,shift(r,-31),shift(r,-23),shift(c,-31))
 q(driver,0,0,8,6,shift(V(0,34*math.cos(t),34*math.sin(t)),-31),shift(V(0,34*math.cos(t),34*math.sin(t)),-23),shift(r,-31))
 q(driver,0,52,8,58,shift(c,-31),shift(c,-23),V(-31,28+40*k,40*m))
 # Inner link at equal height on the two front walls
 def wp(x,b,h):return V(x,b+h*k,h*m)
 q(link,0,0,6,4,wp(-50,28,16),wp(-44,28,16),wp(-50,28,20))
 q(link,0,4,6,10,wp(-50,28,20),wp(-44,28,20),wp(-50,34,20))
 q(link,0,10,6,14,wp(-50,34,20),wp(-44,34,20),wp(-50,34,16))
 # Four equal reed panels between front leaf and bridge wall
 P=np.array([8.,0.]);Q=np.array([28+20*k,20*m]);D=Q-P;dist=np.linalg.norm(D)
 n=np.array([-D[1],D[0]])/dist;am=math.sqrt(max(0,100-(dist/4)**2))
 ps=[P+D*i/4+(n*am if i%2 else 0) for i in range(5)]
 def ac(x,p):return V(x,p[0],p[1])
 q(acc,0,0,10,4,V(-62,4),V(-52,4),ac(-62,P))
 for i in range(4):
  q(acc,0,4+10*i,10,14+10*i,ac(-62,ps[i]),ac(-52,ps[i]),ac(-62,ps[i+1]))
 q(acc,0,44,10,48,ac(-62,Q),ac(-52,Q),wp(-62,28,16))
 # Roof slopes and feet
 A,B,C=roofgeom(t)
 def rf(x,p):return V(x,p[0],p[1])
 q(roofp,0,6,48,42,rf(64,A),rf(16,A),rf(64,C))
 q(roofp,0,42,48,72,rf(64,C),rf(16,C),rf(64,B))
 q(roofp,0,0,48,6,V(64,18),V(16,18),rf(64,A))
 q(roofp,0,72,48,78,rf(64,B),rf(16,B),V(64,24*math.cos(t),24*math.sin(t)))
 # Hand-operated boat and two fixed guides
 y=Y0-24+travel
 q(slider,0,0,12,42,V(-33,y,.35),V(-21,y,.35),V(-33,y+42,.35),slider.holes)
 for gy in [80,105]:
  xs=[-39,-35,-35,-19,-19,-15];zs=[.05,.05,1.55,1.55,.05,.05]
  vs=[0,4,5.5,21.5,23,27]
  for i in range(5):
   q(guide,vs[i],0,vs[i+1],4,V(xs[i],gy,zs[i]),V(xs[i+1],gy,zs[i+1]),V(xs[i],gy+4,zs[i]))
 yy=Y0+18+travel
 F.append(face(boat,[(0,0),(20,0),(0,14)],[V(-37,yy,14),V(-17,yy,14),V(-37,yy,0)],[(0,0),(20,0),(20,14),(0,14)]))
 q(boat,4,14,16,17,V(-33,yy,.45),V(-21,yy,.45),V(-33,yy-3,.45))
 if show_pyramid:
  # Removable four-sided cairn, placed only after opening
  base=[V(-112,72,.5),V(-92,72,.5),V(-92,92,.5),V(-112,92,.5)]
  tip=V(-102,82,math.sqrt(16**2-10**2)+.5)
  srcs=[[(20,20),(40,20),(30,4)],[(40,20),(40,40),(56,30)],[(40,40),(20,40),(30,56)],[(20,40),(20,20),(4,30)]]
  for s,a,b in zip(srcs,base,base[1:]+base[:1]):
   F.append(face(pyr,s,[a,b,tip],s))
 if show_pyramid:
  # Hand-set flower panels are raised only for the fully open display.
  for p,(x,y) in zip(parts[24:27],BLOOMS):
   q(p,0,0,22,15,V(x,y,15),V(x+22,y,15),V(x,y,0))
   # The fold foot lies toward the viewer.
   q(p,0,15,22,20,V(x,y,0),V(x+22,y,0),V(x,y+5,0))
 return F
