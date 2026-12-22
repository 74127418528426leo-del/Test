"""Driven tree: a hinged crown, two rotating half-crowns and pinned links."""
from parts import *
B=12.;H=55.;h=35.;L=15.
# Each wing's anchor is on the front leaf. Local x is measured in its signed direction.
ANCHORS=[(1,19.),(-1,5.)]
def anchor_x(sign,a):
 k=-B/H;m=math.sqrt(1-k*k)
 return -(B-a)*(h*(k-1)+sign*L*m)/L
def link_length(sign,a):
 x=anchor_x(sign,a)
 return math.hypot(L-x,B+h-a)
def axes(theta):
 s=math.sin(theta/2);c=math.cos(theta/2);n=-B/H*s;z=math.sqrt(1-n*n)
 k=s*n+c*z;m=s*z-c*n
 e=np.array([0.,1.,0.]);normal=np.array([0.,0.,1.]);X=np.array([1.,0.,0.])
 W=k*e+m*normal;V=m*e-k*normal
 return e,normal,X,W,V,k,m
def wing_angle(theta,sign,a):
 *_,k,m=axes(theta);x=anchor_x(sign,a)
 A=L*x;D=(B-a)*sign*L*m;C=A+(B-a)*h*(k-1)
 v=max(-1.,min(1.,C/math.hypot(A,D)))
 return (-math.acos(v) if A<0 else math.acos(v))-math.atan2(D,A)
RIGHT=[(8,100),(7,88),(6,81),(12,76),(19,71),(26,68),(29,63),
       (36,62),(39,57),(37,53),(43,49),(42,43),(38,41),(40,36),
       (36,31),(31,30),(30,25),(25,22),(20,23),(17,18),(12,16),
       (8,18),(5,13),(0,9)]
def foliage(p,transform,seed):
 rng=random.Random(seed)
 for sign in [-1,1]:
  for branch in [[(1,82),(7,73),(17,65),(28,61)],
                 [(1,73),(7,60),(18,51),(33,44)],
                 [(1,65),(5,48),(13,37),(22,25)],
                 [(0,55),(2,39),(6,25),(3,15)]]:
   p.line([transform(sign*x,y) for x,y in branch],'#78553a',1.35)
   p.line([transform(sign*x,y) for x,y in branch],GOLD,.37)
  for cx,cy in [(3,20),(10,26),(22,31),(32,40),(34,50),(24,57),(13,47),(6,39),(12,62)]:
   for j in range(35):
    x=sign*(cx+rng.gauss(0,2.5));y=cy+rng.gauss(0,2.4)
    u,v=transform(x,y);a=rng.uniform(-1.2,1.2);d=np.array([math.sin(a),math.cos(a)])
    n=np.array([-d[1],d[0]]);c=np.array([u,v]);r=rng.uniform(.75,1.55)
    p.poly([c-d*r,c+n*r*.38,c+d*r,c-n*r*.38],rng.choice(['#74a65e','#a1bd6e','#518c54','#8cb56b']))
    p.line([c-d*r*.75,c+d*r*.75],'#c1cc86',.13)
def main_tree():
 p=Part('TREE-CROWN',96,106);q=lambda x,y:(48+x,y)
 left=[(-x,y) for x,y in RIGHT]
 outline=[*left,*reversed(RIGHT[:-1])]
 outline += [(8,106),(3,106),(3,100),(-3,100),(-3,106),(-8,106)]
 p.out=[q(x,y) for x,y in outline];p.poly(p.out,'#286448')
 p.poly([q(x,y) for x,y in [(-8,100),(8,100),(5,82),(9,73),(2,71),(0,76),(-7,72),(-5,85)]],'#795536')
 foliage(p,q,618)
 for j in range(5):
  for sg in [-1,1]:
   p.line([q(sg*(1+j*1.2),99),q(sg*(.6+j*.8),88),q(sg*j*.6,78)],GOLD,.24)
 for sg in [-1,1]:
  for x,y,rx,ry in [(10,69,2,2.6),(20,60,2,2.5),(9,53,1.5,2.5)]:
   p.holes.append([q(sg*(x-rx),y),q(sg*x,y-ry),q(sg*(x+rx),y),q(sg*x,y+ry)])
 # Twelve distinct fruit marks in the crown.
 for j,(x,y) in enumerate([(-30,43),(-22,35),(-13,27),(-5,20),(6,25),(17,30),(29,39),
                           (33,51),(23,55),(14,43),(-15,48),(-28,56)]):
  u,v=q(x,y);p.ellipse(u,v,1.65,THEMES[j][1],PALE,.25);p.ellipse(u-.45,v-.5,.38,PALE)
 for x in [-8,3]:p.poly([q(x,100),q(x+5,100),q(x+5,106),q(x,106)],GOLD)
 p.folds=[[q(-8,100),q(-3,100)],[q(3,100),q(8,100)]]
 for y in [25,72]:p.line([q(0,y),q(0,y+6)],GOLD,.38)
 p.line([q(32,40),q(36,40),q(36,45),q(32,45),q(32,40)],GOLD,.35)
 return p.finish()
def wing(sign):
 p=Part('TREE-WING-'+('PLUS' if sign==1 else 'MINUS'),72,100)
 q=lambda x,y:(30+.8*x,y)
 edge=[(0,82),*( (x,y) for x,y in RIGHT if 18<=y<=81), (0,18)]
 p.out=[q(x,y) for x,y in edge];p.poly(p.out,'#34744d')
 # Paint only the right half of the branching crown.
 rng=random.Random(750)
 for branch in [[(0,79),(7,70),(17,63),(26,61)],[(0,70),(7,58),(18,49),(32,44)],
                [(0,60),(5,46),(13,34),(22,25)],[(0,48),(3,32),(5,21)]]:
  p.line([q(x,y) for x,y in branch],'#795335',1.15)
  p.line([q(x,y) for x,y in branch],GOLD,.34)
 for cx,cy in [(3,22),(12,27),(23,33),(33,43),(29,53),(16,49),(9,39),(14,60),(23,65)]:
  for j in range(28):
   u,v=q(cx+rng.gauss(0,2),cy+rng.gauss(0,2));c=np.array([u,v]);d=np.array([.5,1.]);n=np.array([1.,-.5])
   p.poly([c-d,c+n*.37,c+d,c-n*.37],rng.choice(['#7ca860','#a1ba6a','#559157']))
 # Pin hole and hinge locations.
 p.holes=[circ(45,65,.7,16)]
 for v in [25,72]:p.line([(30,v),(30,v+6)],GOLD,.6)
 p.ellipse(45,65,1.25,GOLD)
 return p.finish()
def tree_parts():
 p=Part('TREE-DRIVER',4,65);p.poly(rect(0,0,4,65),'#497d69')
 for y in [0,60]:p.poly(rect(0,y,4,5),GOLD)
 p.folds=[[(0,5),(4,5)],[(0,60),(4,60)]]
 result=[main_tree(),wing(1),wing(-1),p.finish()]
 for sign,a in ANCHORS:
  d=link_length(sign,a);p=Part('TREE-PIN-LINK-'+('PLUS' if sign==1 else 'MINUS'),4,d+4)
  p.poly(rect(0,0,4,d+4),'#537c65');p.line([(2,2),(2,d+2)],GOLD,.35)
  p.ellipse(2,2,1.25,GOLD);p.ellipse(2,d+2,1.25,GOLD)
  p.holes=[circ(2,2,.7,16),circ(2,d+2,.7,16)]
  result.append(p.finish())
 return result
def add_tree(mesh,parts,theta):
 crown,plus,minus,driver,*links=parts;e,n,X,W,V,k,m=axes(theta);other=np.array([0.,math.cos(theta),math.sin(theta)])
 base=B*e
 mesh.add(crown,rect(0,0,96,100),base+100*W-48*X,X,-W,double=True)
 for x in [40,51]:
  mesh.add(crown,rect(x,100,5,6),base-48*X-100*e,X,e)
 # Primary driver connects the far leaf to the crown at height H.
 anchor=12*other+32*X;target=base+H*W+32*X;D=(target-anchor)/H
 mesh.add(driver,rect(0,5,4,H),anchor-5*D,X,D)
 mesh.add(driver,rect(0,0,4,5),anchor+5*other,X,-other)
 mesh.add(driver,rect(0,60,4,5),target-60*W,X,W)
 for p,link,(sign,a) in zip([plus,minus],links,ANCHORS):
  phi=wing_angle(theta,sign,a);dir=sign*(math.cos(phi)*X+math.sin(phi)*V)
  origin=base+100*W-30*dir
  mesh.add(p,rect(0,0,72,100),origin,dir,-W,double=True)
  endpoint=base+h*W+L*dir
  anchor=np.array([sign*anchor_x(sign,a),a,0.])
  d=link_length(sign,a);along=(endpoint-anchor)/d
  across=unit2(np.cross(np.cross(W,dir),along))
  mesh.add(link,rect(0,0,4,d+4),anchor-2*along-2*across,across,along,double=True)
