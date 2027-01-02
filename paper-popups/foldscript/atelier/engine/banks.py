"""Banks of articulated irises and butterflies. Local x is along the rail, local y is height."""
from river import *
from shapely import affinity
from shapely.ops import nearest_points
from shapely import set_precision
# For each channel, connect the two adjacent rails at (station, height).
# A letter names an upright bed. Numbers name the links to it in order.
reach=[(28,190),(44,191),(61,192),(81,181),(99,164)]
links=[[(42,12,'pad'),(78,11,'pad'),(108,8,'pad'),(153,16,'pad'),(186,10,'pad')],
 [(65,19,'azure'),(97,10,'pad'),(128,12,'pad'),(163,34,'amber')],
 [(72,9,'pad'),(119,35,'rose'),(151,12,'pad'),(181,10,'pad')],
 [(90,17,'amber'),(122,8,'pad'),(148,22,'azure'),(172,8,'pad')],
 [(116,18,'rose'),(149,8,'pad')]]
# x, calyx, width, height, palette
flowers=[
 [(33,4,12,9,1),(49,5,21,17,3),(88,8,26,22,0),(110,5,21,16,4),(137,11,29,25,1),(180,5,20,15,3)],
 [(51,6,15,10,2),(79,7,24,19,0),(97,4,18,12,2),(111,5,14,10,1),(136,7,25,20,3),(160,10,24,22,4),(181,6,20,12,1)],
 [(69,4,14,11,0),(104,4,17,14,1),(123,13,29,23,2),(166,7,24,17,0),(185,4,13,9,1)],
 [(92,6,19,13,4),(137,6,22,17,0),(163,5,22,13,1)],
 [(107,5,16,9,0),(122,6,22,14,3),(141,4,17,12,1),(155,4,15,8,0)]]
pal=[('971043','df2154','ff5c7d','ffb679','fff4cc'),('a6372b','f56838','ffab3f','ffdf6f','fffbd3'),
 ('5d1b71','9f368a','e460ab','feb2da','ffedda'),('98446f','de6576','ffab9c','ffe6bc','ffffec'),
 ('35226c','6541b8','9771e9','edb5f0','fff5e9')]
def ring(a,q,color,edge,th=.53):
 a.paint(q,edge);inside=q.buffer(-th,quad_segs=2)
 if not inside.is_empty:a.paint(inside,color,False)
class Ink:
 def __init__(self):self.paints=[];self.cut=[]
 paint=Art.paint
 def outline(self,limits):
  shape=union_all(self.cut,grid_size=.00001).intersection(limits)
  g=shape.buffer(.30,quad_segs=2).buffer(-.30,quad_segs=2).simplify(.053)
  big=sorted(pick(g),key=lambda x:-x.area);q=big[0]
  for b in big[1:]:
   if b.area<1:continue
   u,v=nearest_points(q,b)
   if u.distance(v)>5:raise ValueError(('unattached detail',b.bounds))
   q=union_all([q,b,LineString([u,v]).buffer(.81)])
  q=Polygon(q.exterior,[r for r in q.interiors if Polygon(r).area>8]).intersection(limits)
  return q
def bloom(a,x,z,w,h,p):
 dark,mid,clr,hi,lt=pal[p]
 if cfg['border']!='lotus':
  # Keep the flower's supporting neck continuous in each cut silhouette.
  icy=cfg['border']=='crystal'
  d=5 if icy else 4
  for k in range(-d,d+1):
   v=k/d
   dx=v*w*.47
   high=h*(1-abs(v)*.59)
   g=poly((x-1.4,z-.9),(x+.68*dx-w*.135,z+.55*high),(x+dx,z+high),
          (x+.68*dx+w*.135,z+.55*high),(x+1.4,z-.9)).buffer(0)
   if icy: base=[teal,blue,jade,navy,teal,blue][abs(k)]
   else: base=[dark,mid,clr,mid,navy][abs(k)]
   ring(a,g,base,white if icy else gold,.43)
   a.paint(poly((x,z),(x+.68*dx+w*.10,z+.55*high),(x+dx,z+high-.38)),light if icy else hi,False)
   a.paint(line([(x,z),(x+dx,z+high-.5)],.22),lemon,False)
  r=min(w*.31,h*.45)
  a.paint(oval(x,z+r*.83,r*.92,r*.92,n=8),navy)
  a.paint(star(x,z+r*.83,r*.90,6 if icy else 8,.4),white if icy else lemon,False)
  a.paint(star(x,z+r*.83,r*.45,6,.51),light if icy else clr,False)
  return
 for j in [-1,1]:
  g=leaf(x,z-1.3,w*.38,w*.53,j*68)
  ring(a,g,'048c71','03434e',.58);a.paint(leaf(x,z-.62,w*.132,w*.50,j*68),light,False)
 for j,phi in enumerate([-.98,.98,-.70,.70,-.36,.36,0]):
  u=w*(.33 if j<4 else .39);h1=h*(1-.52*abs(phi));b=x+w*.325*phi;v=z+h1
  g=poly((x,z-1.8),(b-u*.5,z+.33*h1),(b-u*.4,z+.62*h1),(b+phi*u*.43,v),(b+u*.4,z+.70*h1),(b+u*.5,z+.35*h1))
  if not g.is_valid:g=g.buffer(0)
  a.paint(g,dark if j<4 else mid)
  a.paint(g.buffer(-.53,quad_segs=2),[mid,mid,clr,clr,hi,hi,lt][j],False)
  a.paint(poly((x,z-.4),(b-u*.19,z+.39*h1),(b+u*phi*.33,v-1.12),(b+u*.1,z+.44*h1)),clr if j>3 else hi,False)
 for j,phi in enumerate([-1,1,-.46,.46,0]):
  e=leaf(x,z-.8,w*.39,h*(.61 if j<2 else .56),phi*56)
  ring(a,e,[clr,clr,hi,hi,lt][j],mid,.54)
  a.paint(leaf(x,z-1,w*.18,h*.45,phi*56),clr,False)
 for i in range(-3,4):
  u=x+w*i*.048;v=z+h*(.31-.031*abs(i))
  a.paint(line([(x,z),(u,v)],.49),gold,False);a.paint(oval(u,v,.65,.87,-i*10,n=4),lemon,False)
 a.paint(star(x,z+h*.24,1.36),white,False)
def wing(a,x,z,t):
 # The deep split between the eyespots is painted across a continuous load-bearing web.
 c1,c2,c3={'azure':('144ba9','15bade','92f9f5'),'amber':('ae2131','ff772d','ffda60'),'rose':('8c1267','f93d85','ffcebe')}[t]
 def pt(v):return [(x+u,z+y)for u,y in v]
 g=Polygon(pt([(-5,0),(-10,2),(-12.1,5),(-11.2,8.6),(-9.5,10.7),(-6.7,11),(-3.9,10.7),(-3.2,13.6),(.7,16.8),(3.2,18),(10.6,18),(12.9,16.1),(12.1,13.9),(10,10.2),(5.3,4),(4.4,0)]))
 ring(a,g,ink,lemon,.38)
 for j,p in enumerate([[(-1,2),(1.4,13.7),(4.5,16.45),(8.6,16.39),(2.1,9.7)],[(1,2),(10.8,15.9),(10.3,12.7),(8.5,9.8)],[(0,4),(-2,12),(.2,14.1)], [(-1.4,1.3),(-8.8,3.1),(-10.5,5.6),(-8.6,9.1),(-5,9.8),(-1,8.4)]]):
  a.paint(Polygon(pt(p)),[c2,c1,c3,c1][j],False)
 for u,y,r in [(-6.5,6.5,3.08),(4.6,13,2.02)]:
  for mult,col in [(1.0,c2),(.81,c3),(.59,ink),(.28,gold)]:a.paint(oval(x+u,z+y,r*mult,r*mult,n=7),col,False)
  a.paint(oval(x+u+.56,z+y+.51,.45,.45,n=5),white,False)
 for u,y in [(-8.9,2.7),(-10.6,5.3),(-10.2,8.2),(-8.4,9.9),(-5,10),(-2.1,12.6),(-.6,14.4),(1.7,16.2),(9.8,16.6),(11.1,14.7),(9.3,10.8),(7.5,8.6)]:
  a.paint(oval(x+u,z+y,.42,.47,n=4),white,False)
 for j,c in enumerate([gold,lemon,ink,gold,lemon]):
  a.paint(oval(x+1.69*(j-2),z+.56,1.31,.48,n=6),c,False)
def pad(a):
 if cfg['border']!='lotus':
  # Both tips retain the six-millimetre hinge lands.
  g=poly((-4.1,0),(4.1,0),(7.8,5),(9.8,9),(7.8,13),(4.1,18),(-4.1,18),(-7.8,13),(-9.8,9),(-7.8,5))
  ring(a,g,blue,lemon,.47)
  for n in (7.8,6.9,5.5):
   a.paint(oval(0,9,n,n,n=12),gold if n>7 else navy if n>6 else teal,False)
  a.paint(star(0,9,7.2,6 if cfg['border']=='crystal'else 8,.39),white,False)
  a.paint(star(0,9,4.8,6,.43),light,False)
  a.paint(oval(0,9,1.8,1.8),gold,False)
  return
 g=Polygon([(-4.2,0),(-8,2),(-10.1,6.6),(-9.7,11),(-6,15.5),(-3.7,18),(3.7,18),(6,15.5),(10.2,11),(10,6.6),(7.4,1.9),(4.2,0)])
 ring(a,g,'006c64','ffdb77',.42)
 for s in (-1,1):
  for j in range(4):
   t=2+3.37*j;w=[7,9.1,8.7,5.7][j]*s
   a.paint(poly((0,t-1),(w,t+1.1),(w*.44,t+1.65),(0,t+1.6)),['069779','61d2a0','1eb38c','066956'][j],False)
   a.paint(line([(0,t-1),(w,t+1.1)],.18),lemon,False)
 a.paint(line([(0,0),(0,18)],.49),gold,False)
 flower(a,0,9,4.4,1);a.paint(star(0,9,2.18),white,False)
def boundary(k):return box(reach[k-1][0],0,reach[k-1][1],70)
def strip(k):
 x0,x1=reach[k-1];a=Ink()
 a.paint(box(x0,0,x1,5.75),deep)
 for i,c in enumerate([navy,gold,teal,light]):
  a.paint(box(x0,i,x1,i+.41),c,False)
 # Evergreen scrolls on the waterline.
 for j,x in enumerate(np.arange(x0+2,x1,5.6)):
  phi=(1 if j%2 else -1)*(16+22*cos(x*.7))
  h=6.7+5*(.5+.5*sin(x*.4+k))
  a.paint(leaf(x,1,7.4,h,phi),['107454','008381','014059'][j%3])
  a.paint(leaf(x,1,2.5,h-.45,phi),['61c799','06b296','1ba4a1'][j%3],False)
  a.paint(star(x,2.5,1),lemon,False)
 # Narrow landings on the inside and outside of each crossing.
 for j in (k-1,k):
  if j>=len(links):continue
  for x,h,t in links[j]:
   if t!='pad' and j==k-1:x+=6.9
   a.paint(poly((x-2.8,3),(x+2.8,3),(x+2.4,h-5),(x+4.15,h-4),(x+4.15,h+.25),(x-4.15,h+.25),(x-4.15,h-4),(x-2.4,h-5)),deep)
   a.paint(line([(x-.5,3),(x-.5,h-.48)],.64),gold,False)
   for y in range(7,h-3,6):
    side=1 if y%4==1 else -1
    a.paint(leaf(x,y,6,10,side*49),jade)
    a.paint(leaf(x,y,1.42,8.5,side*49),light,False)
 for x,y,w,h,col in flowers[k-1]:
  if y>5:a.paint(box(x-2,2,x+2,y+.45),jade)
  bloom(a,x,y,w,h,col)
 if k<len(links):
  for x,h,t in links[k]:
   if t!='pad':wing(a,x,h,t)
 for j in (k-1,k):
  if j>=len(links):continue
  for x,h,t in links[j]:
   if t!='pad' and j==k-1:x+=6.9
   reg(a,x,h)
 return a
def reg(a,x,h):
 a.paint(line([(x-3.18,h),(x+3.18,h)],.27),lemon,False)
 for t in [-1,1]:a.paint(star(x+t*3.35,h-1.47,.63),gold,False)
def plan(art):
 from model import repairs
 rail=art[0]
 original=rail.shape()
 for i,(x,h,_) in enumerate(links[0],1):
  pad=box(x-3.1,h-3.35,x+3.1,h)
  if not original.buffer(.00001).covers(pad):
   repairs.append(dict(cause="missing anchor paper",supports=["DA"+str(i),"GA"+str(i)],
                       station_mm=x,height_mm=h,missing_mm2=round(pad.difference(original).area,4)))
   # A stem tied to the root rail. The back and the front use one silhouette.
   rail.paint(box(x-3.95,3,x+3.95,h+.48),teal)
   rail.paint(box(x-2.9,4,x+2.9,h-1),navy,False)
   rail.paint(star(x,h-2.2,1.55),gold,False)
  reg(rail,x,h)
def terraces():
 from model import strengthen,stream,rgb,path,artpath,fitz
 rows=[];parts=[];doc=fitz.open();pg=doc.new_page(width=500,height=500)
 def emit(a,g,k,j,code,tabs,offset,fields):
  g=strengthen(g,fields['limit']);fields.pop('limit')
  assert g.geom_type=='Polygon'and g.is_valid,(code,g.geom_type)
  q=artpath(a);index=len(rows);rows.append(dict(art=q))
  x,z=offset
  stream(pg,'q 1 0 0 1 %.6f %.6f cm '%(x,z)+path(g)+' W* n '+rgb(deep)+' rg -30 -1 250 75 re f '+q+' Q')
  for label,sign in [('D',1),('G',-1)]:
   grooves=[];flaps=[]
   for x0,x1,z0,f in tabs:
    delta=3.85 if k=='bed'else 3.35
    shape=poly((x0,z0),(x1,z0),(x1-.65,z0+f*delta),(x0+.65,z0+f*delta))
    flaps.append(shape)
    grooves.append([[[x0,z0],[x1,z0]],'V'if (sign==1)==(k=='bed')else'M'])
   net=union_all([g,*flaps],grid_size=.00001)
   assert net.geom_type=='Polygon'and net.is_valid,(code,net.geom_type)
   r=dict(id=label+code,kind=k,row=index,body=loops(g),net=loops(net),scores=grooves,tabs=[loops(t)for t in flaps],side=sign,ch=j,uv=[x,z],extra=[],**fields)
   assert face(r['net']).is_valid
   parts.append(r)
 for k in range(1,6):
  l,r=reach[k-1];a=strip(k);lim=boundary(k);g=a.outline(lim);tabs=[]
  for i in range(3):
   tabs.append((l+i*(r-l)/3+1.6,l+(i+1)*(r-l)/3-1.6,0,-1))
  emit(a,g,'bed',k,chr(64+k),tabs,[4,3+65*(k-1)],dict(limit=lim,start=l,end=r))
 for j,group in enumerate(links):
  for i,(x,h,t)in enumerate(group):
   a=Ink();t1=0 if t=='pad'else 6.9
   if t=='pad':pad(a)
   else:wing(a,0,0,t)
   lim=box(-16,0,16,18);g=a.outline(lim)
   a.paints=[(c,affinity.scale(g0,1,-1,origin=(0,9)))for c,g0 in a.paints]
   g=affinity.scale(g,1,-1,origin=(0,9))
   g=union_all([g,box(-3.72,17.36,3.72,18),box(t1-3.63,0,t1+3.63,.86)])
   emit(a,g,'tie',j+1,chr(65+j)+str(i+1),[(-3.1,3.1,18,1),(t1-3.1,t1+3.1,0,-1)],[232+i*44,12+38*j],dict(limit=lim,x=x,h=h,motif=t,shift=t1))
 pg.get_pixmap(matrix=fitz.Matrix(8,8)).save(root/'art'/'Flora.jpg',jpg_quality=96)
 return dict(parts=parts,rows=rows,pitch=18)
if __name__=='__main__':
 D=terraces()
 for r in D['parts'][::2]:
  print(r['id'], np.round(face(r['body']).bounds,2),len(r['net']),face(r['net']).buffer(-.15).geom_type)
