from river import *
data=json.loads((root/'garden.json').read_text());parts=data['parts'];key=data['key']
def uv(r,xy):
 x,y,k=r['uv']
 return (np.array([x,y])+(np.stack([-xy[:,1],xy[:,0]],1)if k else xy))/600
def wpos(k,a,b,q):
 u,z=q.T;v=np.full(len(q),b*d);t=u/sqrt(2)
 return np.column_stack([(t-v)*(1 if k=='U'else -1),front+t+v,z])
def tris(g):
 return np.concatenate([np.array(v.exterior.coords[:3])for v in cdt(g).geoms if v.area>1e-8])
def pieces():
 for r in parts:
  xy=tris(face(r['body']));u=uv(r,xy)
  yield r['id'],0,'Forms',wpos(r['kind'],r['i'],r['row'],xy),u
  # Folded tabs lie against their receiving skins. Their printed faces match that artwork.
def boards():
 for j in [-1,1]:
  for h,t in [(-.1,'Spread'),(-1.32,'Jacket')]:
   v=np.array([[0,-D/2,h],[W*j,-D/2,h],[W*j,D/2,h],[0,D/2,h]])
   uv=np.c_[.5+v[:,0]/(2*W) if t=='Spread'else ((1 if j==1 else 0)-v[:,0]/W),.5+v[:,1]/D]
   seq=[0,1,2,0,2,3];name=('Right'if j>0 else'Left')+' '+t
   yield name,1 if j>0 else 2,'Colophon'if j<0 and t=='Jacket'else t,v[seq],uv[seq]
  for i in range(4):
   a=v[i].copy();b=v[(i+1)%4].copy()
   yield ('R'if j>0 else'L')+' edge '+str(i),1 if j>0 else 2,'Edge',np.array([a,b,b+[0,0,1.22],a,b+[0,0,1.22],a+[0,0,1.22]]),np.zeros((6,2))
def pose(v,angle,typ=0):
 a=radians(angle/2);s,c=sin(a),cos(a);x,y,z=v.T
 if typ==2 or typ==4:return v.copy()
 if typ in (5,6):
  X=(x+y)/sqrt(2);Y=front+(x-y)/sqrt(2);q=z/sqrt(1+c*c)
  return np.c_[(-1 if typ==5 else s*s-c*c)*X-c*q,Y-c*q,(0 if typ==5 else 2*s*c)*X+s*q]
 if typ==1:return np.stack([(s*s-c*c)*x-2*s*c*z,y,2*s*c*x+(s*s-c*c)*z],1)
 n=sqrt(1+c*c);q=x*s;h=(y-front)*c+z/n
 return np.stack([s*q-c*h, y-z*c/n, c*q+s*h],1)
def basis(y,t):return np.array([[cos(y),sin(y),0],[-sin(y)*sin(t),cos(y)*sin(t),cos(t)],[sin(y)*cos(t),-cos(y)*cos(t),sin(t)]])
def projected(q):return np.c_[q[:,0],q[:,1],q[:,2]]
def hull():
 from scipy.spatial import ConvexHull
 v=np.vstack([v for k,j,t,v,u in pieces()])
 return v[ConvexHull(v).vertices]


def hood(r):
 l=r['n']*L;h=r['h'];s=math.hypot(h,l/math.sqrt(2));t=l*l/(2*s);w=math.sqrt(l*l-t*t)
 return np.array([[0.,0.],[w,t],[0.,s],[0.,0.],[0.,s],[-w,t]])
def cape(r):
 a,b,h,n=r['a'],r['b'],r['wall'],r['n'];f=r['far'];t=1-2*f
 def v(x,y):return [8*(x-y),front+8*(x+y),h]
 corner=v(a+f*n,b+f*n);p=v(a+(1-f)*n,b+f*n);q=v(a+f*n,b+(1-f)*n)
 z=np.array([corner,p,corner,corner,corner,q]);v1=hood(r);uv=np.c_[.5+v1[:,0]/(abs(v1[1,0])*2),.98*v1[:,1]/v1[2,1]+.01]
 aux=np.c_[uv,np.zeros_like(uv)];aux[[2,4],2:]=[n*t,r['h']]
 return z,aux
def top(v,aux,ang):
 q=v.copy();c=cos(radians(ang/2));n=aux[:,2];h=aux[:,3];f=1+c*c
 q[:,1]+=8*n/f;q[:,2]+=np.sqrt(h*h+64*n*n*c*c/f)
 return pose(q,ang)
def silk():
 a,u=zip(*[cape(q)for q in data['roofs']]);return np.vstack(a),np.vstack(u)
def crests():
 import fitz
 from model import stream,path,rgb
 # Common artwork in barycentric coordinates for all hinged facets.
 doc=fitz.open();page=doc.new_page(width=200,height=200)
 page.draw_rect(page.rect,fill=(.013,.222,.306))
 for s in [-1,1]:
  def triangle(u,v):return [100+s*100*u,2+196*v]
  def draw(c,l):
   stream(page,rgb(c)+' rg '+path(Polygon([triangle(*j)for j in l]))+' f')
  draw(navy if s>0 else teal,[(-.01,-.05),(1.1,-.05),(1.1,1.04),(-.01,1.04)])
  for x in [.012,.58,.955]:
   draw(gold,[(x-.027,0),(x+.023,0),(.015,1),(-.012,1)])
  draw('04a388'if s<0 else '106289',[(.085,.11),(.43,.26),(.087,.77)])
  draw(lemon,[(.1,.23),(.23,.41),(.075,.64)])
  draw(gold,[(-.01,.827),(.43,.827),(.45,1.1),(-.01,1.1)])
  draw(lemon,[(0,.85),(.1,.85),(.026,1)])
 page.get_pixmap(matrix=fitz.Matrix(3,3)).save(root/'art/Spire.jpg',jpg_quality=98)
if __name__=='__main__':crests()

beds=data['banks']['parts']
def site(r,points):
 u,v=points.T
 if r['kind']=='bed':return np.c_[u,np.full(len(u),18.*r['ch']),v]
 return np.c_[u+r['x'],18.*r['ch']-v,np.full(len(u),r['h'])]
def lively():
 for r in beds:
  xy=tris(face(r['body']))
  yield r['id'],(5 if r['side']==-1 else 6),'Flora',site(r,xy),(np.array(r['uv'])+xy)/500
