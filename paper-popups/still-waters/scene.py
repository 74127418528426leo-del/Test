"""Still Waters. Flat nets and their ideal hinged positions in millimetres."""
from art import *
from dataclasses import dataclass, field
import copy
def circle(x,y,r,n=32):return [(x+r*math.cos(t),y+r*math.sin(t)) for t in np.linspace(0,2*math.pi,n,endpoint=False)]
PHI0,PHI1=math.radians(80),math.radians(20)
def slider_y(phi):return 64+8*math.cos(phi)+math.sqrt(30**2-8**2*math.sin(phi)**2)
Y0,Y1=slider_y(PHI0),slider_y(PHI1)
def slot():
 return [( -27+1.4*math.cos(t),Y1+1.4*math.sin(t)) for t in np.linspace(0,math.pi,17)]+[(-27+1.4*math.cos(t),Y0+1.4*math.sin(t)) for t in np.linspace(math.pi,2*math.pi,17)]
def rect(x,y,w,h):return [(x,y),(x+w,y),(x+w,y+h),(x,y+h)]
def arch(cx,bottom,w,h,n=32):
 r=w/2;spring=bottom+h-r
 return [(cx-r,bottom),(cx+r,bottom),(cx+r,spring)]+[(cx+r*math.cos(t),spring+r*math.sin(t)) for t in np.linspace(0,math.pi,n+1)]
class Piece:
 def __init__(self,name,w,h):
  self.name=name;self.a=Art(w,h);self.outer=rect(0,0,w,h);self.holes=[];self.folds=[]
 def finish(self):self.a.mask(self.outer,self.holes)
@dataclass
class Face:
 art:Art
 src:list
 dst:list
 poly:list
 holes:list=field(default_factory=list)
 name:str=''
def face(p,src,dst,poly=None,holes=None):
 return Face(p.a if isinstance(p,Piece) else p,src,dst,poly or src,holes or [],p.name if isinstance(p,Piece) else 'base')
def quad(p,x0,y0,x1,y1,pts,holes=None):
 # pts correspond to top left, top right, bottom left, in net coordinates
 return face(p,[(x0,y0),(x1,y0),(x0,y1)],pts,rect(x0,y0,x1-x0,y1-y0),holes)
def vgeom(t,alpha=32,gamma=55,L=54,H=60):
 a,g=np.radians([alpha,gamma])
 A=np.array([math.cos(a),math.sin(a),0]);B=np.array([math.cos(a),math.sin(a)*math.cos(t),math.sin(a)*math.sin(t)])
 n=np.cross(A,B);nn=np.linalg.norm(n)
 n=n/nn if nn>1e-10 else np.array([math.sin(a),-math.cos(a),0])
 w=(A+B)*math.cos(g)/(1+np.dot(A,B));U=w-n*math.sqrt(max(0,1-np.dot(w,w)))
 return L*A,L*B,H*U
def roofgeom(t,a=12,b=18,c=36,d=30):
 A=np.array([a,0.]);B=np.array([b*math.cos(t),b*math.sin(t)])
 v=B-A;l=np.linalg.norm(v)
 if l<1e-10:return A,B,np.array([a+c,0.])
 e=v/l;s=(c*c-d*d+l*l)/(2*l);h=math.sqrt(max(0,c*c-s*s))
 C=A+e*s+np.array([e[1],-e[0]])*h
 return A,B,C
def boxgeom(t):
 s,c=math.sin(t/2),math.cos(t/2);ny=-28/46*s;nz=math.sqrt(1-ny*ny)
 k=s*ny+c*nz;m=s*nz-c*ny
 return k,m
def draw_v(name,variant):
 p=Piece(name,120,76);O=np.array([60.,8.]);g=math.radians(55)
 A=O+54*np.array([math.sin(g),math.cos(g)]);B=O+54*np.array([-math.sin(g),math.cos(g)]);C=O+[0,60]
 tabs=[]
 for sign in [1,-1]:
  d=np.array([sign*math.sin(g),math.cos(g)]);n=np.array([sign*math.cos(g),-math.sin(g)])
  q=[O+5*d,O+51*d,O+51*d+6*n,O+5*d+6*n];tabs.append(q)
  p.a.poly(q,GOLD);p.folds.append([tuple(q[0]),tuple(q[1])])
 mountain(p.a,O,C,A,B,variant)
 def serrate(P,Q,sign):
  # Inset notches keep the ridge and both tab hinges intact.
  out=[]
  for t,depth in [(.14,0),(.25,.12),(.34,0),(.48,.15),(.59,0),(.73,.10),(.83,0)]:
   z=(1-t)*P+t*Q
   out.append(z*(1-depth)+O*depth)
  return out
 p.outer=[tuple(x) for x in [O,tabs[0][0],tabs[0][3],tabs[0][2],tabs[0][1],A,*serrate(A,C,1),C,*serrate(C,B,-1),B,tabs[1][1],tabs[1][2],tabs[1][3],tabs[1][0]]]
 p.folds.append([tuple(O),tuple(C)]);p.finish()
 return p,[O,A,B,C]
def draw_box(name,w,wall,depth,inner=False):
 tab=6;h=2*tab+2*wall+depth;p=Piece(name,w,h)
 p.folds=[[(0,v),(w,v)] for v in [tab,tab+wall,tab+wall+depth,tab+2*wall+depth]]
 p.a.poly(rect(0,0,w,h),'#a58a65')
 for v in [0,h-tab]:p.a.poly(rect(0,v,w,tab),GOLD)
 holes=[]
 for front,y0 in [(True,tab),(False,tab+wall+depth)]:
  if front: local=arch(w/2,5 if not inner else 3,30 if not inner else 20,28 if not inner else 12)
  else: local=arch(w/2,5 if not inner else 3,30 if not inner else 20,28 if not inner else 12)
  hole=[(x,y0+(v if front else wall-v)) for x,v in local]
  holes.append(hole)
  masonry(p.a,(0,y0,w,y0+wall),hole)
  for x in np.arange(2,w-1,4):
   p.a.line([(x,y0+.7),(x+1.5,y0+.7)],'#f6e3ba',.28)
 deck=tab+wall;p.a.poly(rect(0,deck,w,depth),'#b99764')
 for x in np.arange(1,w,3.5):
  p.a.line([(x,deck),(x,deck+depth)],'#72563b',.25)
  p.a.ellipse((x+.55,deck+2,x+1.05,deck+2.5),GOLD)
 p.holes=holes;p.finish();return p
def draw_roof():
 p=Piece('R · Verse shelter',48,78);p.folds=[[(0,v),(48,v)] for v in [6,42,72]]
 p.a.poly(rect(0,0,48,78),GOLD)
 for y0,height in [(6,36),(42,30)]:
  p.a.poly(rect(0,y0,48,height),'#234e50')
  for x in np.arange(1,48,2.3):
   p.a.line([(x,y0),(x+1,y0+height)],'#416e68',.14)
  for off in [1.0,1.7]:
   p.a.line(rect(off,y0+off,48-2*off,height-2*off)+[(off,y0+off)],GOLD,.22)
 for y,t in [(34,'He maketh me to'),(24,'lie down in green'),(14,'pastures:')]:
  p.a.text((24,y),t,3.1,CREAM,'italic',180,True)
 for y,t in [(47,'he leadeth me'),(54,'beside the still'),(61,'waters.'),(68,'PSALM 23:2 · KJV')]:
  p.a.text((24,y),t,2.7 if y!=68 else 1.7,CREAM,'italic' if y!=68 else 'sans',0,True)
 p.finish();return p
def strip(name,w,length,folds,col='#547e58'):
 p=Piece(name,w,length);p.a.poly(rect(0,0,w,length),col);p.folds=[[(0,v),(w,v)] for v in folds]
 for v in np.arange(.7,length,1.4):p.a.line([(0,v),(w,v+.4)],'#89a878',.18)
 p.finish();return p
def draw_accordion():
 p=strip('A · Reed concertina',10,48,[4,14,24,34,44])
 for v in [4,44]:p.a.poly(rect(0,0 if v==4 else 44,10,4),GOLD)
 for v in [4,14,24,34]:
  for x in np.arange(1,10,1.4):
   p.a.line([(x,v+9),(x+.3,v+2),(x-.3,v+.8)],'#d8c982',.25)
   p.a.ellipse((x-.45,v+.7,x+.15,v+2.1),'#d29c50')
 return p
def basepads(a,rear=False):
 def pad(poly,label=None):
  a.poly(poly,'#c6aa71');a.line(poly+[poly[0]],'#6c593e',.23)
  if label:
   c=np.mean(poly,axis=0);a.text(tuple(c),label,1.3,INK,'sans',center=True)
 def P(poly):return [(x+127,-y if rear else y) for x,y in poly]
 if rear:
  pad(P(rect(-31,-34,8,6)),'K')
  pad(P(rect(16,-24,48,6)),'R')
 else:
  for x,y,w,h,lab in [(-62,22,70,6,'F'),(-62,54,70,6,'B'),(-50,28,46,6,'f'),(-50,48,46,6,'b'),(16,12,48,6,'r'),(-62,4,10,4,'A')]:
   pad(P(rect(x,y,w,h)),lab)
  for y in [80,105]:
   for x in [-39,-19]:pad(P(rect(x,y,4,4)))
  a.line(P([(-33,Y0-24),(-21,Y0-24),(-21,Y1+18),(-33,Y1+18),(-33,Y0-24)]),'#c0a770',.25)
  for y in [Y0-24,Y1+18]:a.line(P([(-35,y),(-19,y)]),GOLD,.35)
  a.line(P(circle(-27,64,1.15)), '#ae5045',.25)
  a.line(P(slot()+[slot()[0]]),'#ae5045',.25)
  a.line(P(rect(-112,72,20,20)+[(-112,72)]),GOLD,.3)
  a.text((20,82),'P',1.8,INK,'sans',center=True)
 if not rear:pass
 for x,y in BLOOMS:
  pad(P(rect(x,y,22,5)),'W')
 for ox,_ in TREES:
  al=math.radians(20);d=np.array([math.cos(al),math.sin(al)]);n=np.array([-math.sin(al),math.cos(al)])
  poly=[np.array([ox,0])+d*t+n*v for t,v in [(2,0),(14,0),(14,3.5),(2,3.5)]]
  pad([(q[0]+127,q[1]) for q in poly],'t')
 for ox in [-122,68]:
  al=math.radians(32);d=np.array([math.cos(al),math.sin(al)]);n=np.array([-math.sin(al),math.cos(al)])
  poly=[np.array([ox,0])+d*t+n*v for t,v in [(5,0),(51,0),(51,6),(5,6)]]
  # Leaf-local distance is positive for both leaves
  pad([(q[0]+127,q[1]) for q in poly], 'V')
TREES=[(-49,26),(-30,28),(-11,26)]
def draw_tree(name,H):
 p=Piece(name,50,36);O=np.array([25.,4.]);g=math.radians(40);L=16
 A=O+L*np.array([math.sin(g),math.cos(g)])
 B=O+L*np.array([-math.sin(g),math.cos(g)]);C=O+[0,H]
 tabs=[]
 for sign in [1,-1]:
  d=np.array([sign*math.sin(g),math.cos(g)]);n=np.array([sign*math.cos(g),-math.sin(g)])
  q=[O+2*d,O+14*d,O+14*d+3.5*n,O+2*d+3.5*n];tabs.append(q)
  p.a.poly(q,GOLD);p.folds.append([tuple(q[0]),tuple(q[1])])
 for foot,col in [(A,'#255949'),(B,'#366f54')]:
  p.a.poly([O,foot,C],col)
  for k in range(1,14):
   t=k/15;v=O*(1-t)+C*t;w=foot*(1-t)+C*t
   p.a.line([v,w],['#79a468','#b0b873','#5c956e'][k%3],.18)
  p.a.line([O,C],GOLD,.22)
 def teeth(P,Q):
  out=[]
  for j in range(1,8):
   t=j/8;v=P*(1-t)+Q*t
   if j%2:v=v*.78+O*.22
   out.append(v)
  return out
 p.outer=[tuple(v) for v in [O,tabs[0][0],tabs[0][3],tabs[0][2],tabs[0][1],A,*teeth(A,C),C,*teeth(C,B),B,tabs[1][1],tabs[1][2],tabs[1][3],tabs[1][0]]]
 p.folds.append([tuple(O),tuple(C)]);p.finish();return p
def reverse_v(p,tree=False):
 # Mirror the artwork and cut contour for a separate reverse-side lining.
 q=Piece(p.name+' reverse',p.a.w,p.a.h)
 q.a.im=p.a.im.transpose(Image.Transpose.FLIP_LEFT_RIGHT);q.a.d=ImageDraw.Draw(q.a.im)
 edge=[p.outer[0]]+p.outer[5:22 if tree else 20]
 q.outer=[(p.a.w-x,y) for x,y in edge]
 q.folds=[[(p.a.w-x,y) for x,y in p.folds[-1]]]
 q.finish();return q
def wall_liner(name,w,h,aw,ah,bottom):
 p=Piece(name,w,h);hole=arch(w/2,bottom,aw,ah)
 p.a.poly(rect(0,0,w,h),'#b89a72');masonry(p.a,(0,0,w,h),hole)
 p.holes=[hole];p.finish();return p
BLOOMS=[(-118,42),(-91,64),(-118,104)]
def bouquet(name,palette):
 p=Piece(name,22,20)
 p.outer=[(0,15),(0,11),(1,10),(0,8),(0,5),(1,3.5),(3,3),(5,4),(6,7),
          (8,6),(8,3),(9.5,1),(12,0.7),(14,2),(14.5,5.5),(16,5),
          (18,4),(20,4.5),(22,6),(22,9),(21,10),(22,12),(22,20),(0,20)]
 p.a.poly(p.outer,'#3d7350')
 for x,y,c in [(3,6,palette[0]),(11.5,3.8,palette[1]),(18.8,7,palette[2])]:
  p.a.line([(11,15),(x,y)],'#a4af65',.55)
  p.a.poly([(x+1,11),(x-2,9),(x-.7,12),(x+2,13)],'#739451')
  for j in range(7):
   t=math.tau*j/7;cx=x+math.cos(t)*1.25;cy=y+math.sin(t)*1.25
   p.a.ellipse((cx-.8,cy-.8,cx+.8,cy+.8),c,'#f1d5aa',.13)
  p.a.ellipse((x-.65,y-.65,x+.65,y+.65),'#e5b856')
 for j in range(8):
  x=1+j*2.7;p.a.line([(x,14),(x+1,12)],'#9cab62',.25)
 p.a.poly(rect(0,15,22,5),GOLD);p.folds=[[(0,15),(22,15)]]
 p.finish();return p
def build():
 bases=[base(False),base(True)]
 for i,a in enumerate(bases):basepads(a,bool(i))
 v1,vs=draw_v('V1 · Western peaks',0);v2,_=draw_v('V2 · Eastern peaks',1)
 outer=draw_box('B · Outer bridge',70,46,26)
 inner=draw_box('b · Inner bridge',46,20,14,True)
 roofp=draw_roof();acc=draw_accordion()
 driver=strip('K · Rear driver',8,58,[6,52]);driver.a.poly(rect(0,0,8,6),GOLD);driver.a.poly(rect(0,52,8,6),GOLD)
 link=strip('L · Inner link',6,14,[4,10]);link.a.poly(rect(0,0,6,4),GOLD);link.a.poly(rect(0,10,6,4),GOLD)
 slider=Piece('S · Boat slider',12,42);slider.a.poly(rect(0,0,12,42),'#72b6b1')
 for v in np.arange(1,42,2):slider.a.line([(1,v),(11,v)],'#bad3b3',.2)
 slider.holes=[circle(6,24,1.15)];slider.finish()
 guide=Piece('G · Slider guides',27,4);guide.a.poly(rect(0,0,27,4),GOLD)
 guide.a.poly(rect(5.5,0,16,4),'#b79764');guide.folds=[[(v,0),(v,4)] for v in [4,5.5,21.5,23]]
 guide.finish()
 boat=Piece('T · Boat',20,17)
 boat.outer=[(0,11),(7,11),(9,1),(10,1),(10,11),(19,8),(17,14),(16,14),(16,17),(4,17),(4,14),(2,14)]
 boat.a.poly(boat.outer,'#f0db9b')
 boat.a.poly([(9,2),(8,10),(3,10)],'#fff2cd');boat.a.poly([(10,3),(16,10),(10,10)],'#e5bb74')
 boat.a.poly([(0,11),(19,8),(17,14),(2,14)],'#a76542')
 boat.folds=[[(4,14),(16,14)]];boat.finish()
 pyr=Piece('P · Removable stone cairn',60,60)
 # Separate square pyramid net centered on a 20 mm square, slant height 16
 pyr.outer=[(20,20),(30,4),(40,20),(56,30),(40,40),(30,56),(20,40),(4,30)]
 pyr.a.poly(pyr.outer,'#b39b7c')
 for tr,col in [([(20,20),(30,4),(40,20)],'#c6b699'),([(40,20),(56,30),(40,40)],'#99836b'),([(40,40),(30,56),(20,40)],'#82735f'),([(20,40),(4,30),(20,20)],'#d1c4a4')]:
  pyr.a.poly(tr,col)
 pyr.a.poly(rect(20,20,20,20),'#9b8c70')
 pyr.folds=[rect(20,20,20,20)+[(20,20)]]
 pyr.finish()
 pieces=[v1,v2,outer,inner,roofp,acc,driver,link,slider,guide,boat,pyr]
 pieces.extend(draw_tree('Grove %d'%(i+1),h) for i,(_,h) in enumerate(TREES))
 crank=Piece('C · Underside crank',16,8);crank.a.poly(rect(0,0,16,8),'#b6905c')
 crank.holes=[circle(4,4,1.15),circle(12,4,1.15)];crank.finish()
 rod=Piece('D · Connecting rod',38,8);rod.a.poly(rect(0,0,38,8),'#8aa799')
 rod.holes=[circle(4,4,1.15),circle(34,4,1.15)];rod.finish()
 pieces.extend([crank,rod])
 pieces.extend([wall_liner('B reverse',68,44,31,29,4),
                wall_liner('b reverse',44,18,21,13,2)])
 pieces.extend([reverse_v(v1),reverse_v(v2)])
 pieces.extend(reverse_v(p,True) for p in pieces[12:15])
 pieces.extend(bouquet('Flowers %d'%(i+1),pal) for i,pal in enumerate([
  ['#e6a78e','#f4dcaa','#bca8da'],['#b9a2d4','#eacb8c','#e9a6a0'],['#f3d8a3','#e8a49a','#bca6d7']]))
 return bases,pieces
