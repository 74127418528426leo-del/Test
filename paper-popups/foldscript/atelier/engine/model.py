import sys
sys.modules.setdefault("model",sys.modules[__name__])
from river import *
import fitz
from shapely.ops import nearest_points
from shapely import set_precision
from itertools import chain
from functools import lru_cache
PX=9
def path(g):
 def pts(r):return ' '.join('%.4f %.4f '%(x,z)+('m'if i==0 else'l') for i,(x,z)in enumerate(r.coords[:-1]))+' h'
 return ' '.join(map(pts,[g.exterior,*g.interiors]))
def rgb(c):
 c=tints.get(c,c)
 return ' '.join('%.4f'%(b/255)for b in bytes.fromhex(c))
def stream(pg,t):
 doc=pg.parent;n=doc.get_new_xref();doc.update_object(n,'<<>>');doc.update_stream(n,t.encode('ascii'))
 doc.xref_set_key(pg.xref,'Contents','['+' '.join(str(i)+' 0 R'for i in pg.get_contents()+[n])+']')
def artpath(r):
 return ' '.join(rgb(c)+' rg '+path(g)+' f*' for c,g in r.paints)
def cuts(g):
 return [(k-1,t-1)for k,t in []]
def unify(q):
 return set_precision(q,.0001).simplify(.018)
def bridge_gaps(g,x,z,b,i):
 parts=sorted(pick(g),key=lambda x:x.bounds[1]);q=parts.pop(0);rods=[]
 for a in parts:
  if a.area<10:continue
  # A slender gilt stem joins any higher contour to the nearest lower region.
  low=a.bounds[0]+.86;high=a.bounds[2]-.86
  if low>high:continue
  cen=(low+high)*.5
  u=max(min(nearest_points(q,a)[1].x,high),low)
  u=(u+cen)*.5
  points=LineString([(u,0),(u,112)])
  fromZ=max(h.bounds[3]for h in get_parts(q.intersection(points))if h.bounds[3]<a.bounds[1]+.1) if q.bounds[3]<a.bounds[1] else height-1
  y=points.intersection(a).bounds[1]
  if not math.isfinite(y):continue
  k=box(u-1.06,fromZ-.84,u+1.06,y+1.4)
  both=union_all([q,a,k])
  if both.geom_type=='Polygon':
   q=both;rods.append((k.intersection(z).difference(g),u))
 return q,rods
def sections(s):
 return sorted([(h.bounds[1],h.bounds[3])for h in get_parts(s)if h.length>.001])
repairs=[]
def strengthen(g,bounds):
 # Widen narrow cut bridges without extending past station edges.
 # Each pass repairs a separated section of the eroded core.
 grid=[i/40. for i in range(1,22)]
 xmin,zmin,xmax,zmax=bounds.bounds
 for i in range(30):
  a=[]
  for gap in grid:
   a=sorted(get_parts(g.buffer(-gap)),key=lambda t:-t.area)
   if len(a)>1:break
  if len(a)<2:break
  s,t=nearest_points(a[0],a[1])
  # Include a backing web on the inward side even for a cut tip at the rail boundary.
  def inner(p):return (min(xmax-.67,max(xmin+.67,p.x)),min(zmax-.67,max(zmin+.67,p.y)))
  joint=LineString([s,inner(s),inner(t),t]).buffer(.88,quad_segs=4).intersection(bounds)
  old=g.area
  g=union_all([g,joint],grid_size=.00001).simplify(.006)
  repairs.append(dict(cause="separated core",offset_mm=gap,location_mm=[s.x,s.y],area_change_mm2=round(g.area-old,5)))
 return g
def matter():
 from banks import plan,terraces
 t=[build(i)for i in range(18)]
 plan(t)
 A=[a.shape().union(box(0,0,a.w,height))for a in t];out=[];bridge=[];sheets=[]
 for row in ([7] if cfg['subject']=='garden' and cfg['density']=='selective' and cfg['foreground']=='swans' else range(len(A))):
  A[row]=strengthen(A[row],box(0,0,N[row]*L,111)).union(box(0,0,N[row]*L,height))
 def piece(k,kind,b,i,g,rods=[],aliases=None):
  b0=g.bounds[0]
  folds=[];flaps=[];joins=[]
  def tab(edge,zlo,zhi,direction,target,m,typ,span=3.65):
   # Output coordinate runs along the slat. On links the blue tabs point to the preceding station, the purple tabs to the next.
   e=edge+direction*span
   q=poly((edge,zlo),(edge,zhi),(e,zhi-.47),(e,zlo+.47))
   flaps.append(q);folds.append([[[edge,zlo],[edge,zhi]],typ])
   joins.append([target,m,round(zlo,3),round(zhi,3),span])
  if kind=='B':
   for j,edge in enumerate([i*L,(i+1)*L]):
    m=i+j;name='R%02d'%m
    rev=(j==0 and b<N[m])
    tab(edge,.59,5.1,2*j-1,name,b,'V' if rev else 'M')
    # Second hinge high enough to take a bending load only if there is solid paper behind it.
    low,high=(b*L,b*L+3.65)if rev else(b*L-3.65,b*L)
    trial=sections(g.intersection(LineString([(edge+(.009 if not j else -.009),0),(edge+(.009 if not j else -.009),108)])))
    found=False
    for zlo,zhi in trial[::-1]:
     for zz in np.arange(int(zhi-1),max(12,zlo+4),-1):
      if A[m].buffer(.0003).covers(box(low,zz-5,high,zz)) and g.buffer(.0003).covers(box(min(edge,edge+(.08 if not j else -.08)),zz-5,max(edge,edge+(.08 if not j else -.08)),zz)):
       tab(edge,zz-5,zz,2*j-1,name,b,'V' if rev else 'M');found=True;break
     if found:break
  elif b>0:tab(0,.59,5.1,-1,'L00',b,'V')
  else:
   for x,u in [(2,53),(56,105),(108,157),(160,17*L-2)]:
    flaps.append(poly((x,0),(x+2,-5.8),(u-2,-5.8),(u,0)))
    folds.append([[[x,0],[u,0]],'V'if kind=='U'else 'M'])
  g1=union_all([set_precision(g,.0001),*flaps],grid_size=.0001)
  if g1.geom_type!="Polygon" and sum(q.area for q in get_parts(g1))-max(q.area for q in get_parts(g1))<.001:g1=max(get_parts(g1),key=lambda q:q.area)
  assert g1.geom_type=='Polygon' and g1.is_valid,(k,g1.geom_type,[(q.bounds,q.area) for q in get_parts(g1)])
  obj=dict(id=k,kind=kind,row=b,i=i,body=loops(g),net=loops(g1),tabs=[loops(q)for q in flaps],scores=folds,joins=joins,extra=[])
  for h,x in rods:
   for f in pick(h):obj['extra'].append((loops(f),x))
  assert face(obj['net']).is_valid
  out.append(obj)
 piece('L00','V',0,0,A[0])
 for b,g in enumerate(A):piece('R%02d'%b,'U',b,0,g)
 for i in range(17):
  for b in range(1,min(N[i],N[i+1])+1):
   z=box(i*L,0,(i+1)*L,111)
   raw=A[b].intersection(z)
   if raw.area<height*L+4 and b not in (1,min(N[i],N[i+1])) and cfg['density']=='selective':continue
   g,rods=bridge_gaps(raw,i*L,z,b,i)
   if g.area<height*L+4 and b not in (1,min(N[i],N[i+1])) and cfg['density']=='selective':continue
   # Snap the two cut ends to the pitch to remove sub-micron clipping artefacts.
   def snap(v):return [(i*L if abs(a-i*L)<.002 else (i+1)*L if abs(a-(i+1)*L)<.002 else a,0 if abs(z)<.002 else z)for a,z in v.coords[:-1]]
   g=Polygon(snap(g.exterior),[snap(h)for h in g.interiors if h.area or Polygon(h).area>2]).buffer(0)
   g=strengthen(g,z).union(box(i*L,0,(i+1)*L,height)).intersection(z)
   g=Polygon(snap(g.exterior),[snap(h)for h in g.interiors]).buffer(0)
   piece('B%02d-%02d'%(i,b),'B',b,i,g,rods)
 def pack(k):
  bins=[]
  for obj in sorted(k,key=lambda o:face(o['net']).bounds[3],reverse=True):
   x,y,r,t=face(obj['net']).bounds;w,h=math.ceil(r-x+3),math.ceil(t-y+3);best=None
   for i,a in enumerate(bins):
    for j,(left,btm,wi,hi)in enumerate(a['free']):
     for u,v,rot in [(w,h,0),(h,w,1)]:
      if u<=wi and v<=hi:
       cost=(i,min(wi-u,hi-v),max(wi-u,hi-v),left,btm,u,v,rot)
       best=cost if best is None or cost<best else best
    if best:break
   if not best:
    a=dict(free=[(0,0,600,600)]);bins.append(a)
    best=len(bins)-1,0,0,0,0,w,h,0
   ix,_,_,x0,y0,a1,b1,rot=best;assert ix==0
   # Position on the texture, y points up.
   if rot:obj['uv']=[x0+1.5+t,y0+1.5-x,1]
   else:obj['uv']=[x0+1.5-x,y0+1.5-y,0]
   free=[]
   for l,b,w,h in bins[ix]['free']:
    if l>=x0+a1 or b>=y0+b1 or l+w<=x0 or b+h<=y0:free.append((l,b,w,h));continue
    if l<x0:free.append((l,b,x0-l,h))
    if b<y0:free.append((l,b,w,y0-b))
    if l+w>x0+a1:free.append((x0+a1,b,l+w-x0-a1,h))
    if b+h>y0+b1:free.append((l,y0+b1,w,b+h-y0-b1))
   bins[ix]['free']=[v for v in set(free)if not any(v!=w and v[0]>=w[0]and v[1]>=w[1]and v[0]+v[2]<=w[0]+w[2]and v[1]+v[3]<=w[1]+w[3] for w in free)]
 # Share a texture per full diagonal. Transverse fillers are drawn on the same atlas.
 levels=[max(f.bounds[3]for f in [A[b]])for b in range(18)]
 cells=[dict(net=loops(box(0,0,N[b]*L,h)))for b,h in enumerate(levels)]
 pack(cells)
 doc=fitz.open();pg=doc.new_page(width=600,height=600)
 for b,e in enumerate(cells):
  x,y,k=e['uv'];mat=('0 1 -1 0' if k else '1 0 0 1')+' '+str(x)+' '+str(y)+' cm'
  u=N[b]*L;h=levels[b]
  text=['q',mat,path(box(-.25,-.25,u+.25,h+.25)),'W n',rgb(teal)+' rg -1 -1 200 110 re f']
  for r in out:
   if r['row']!=b:continue
   r['uv']=e['uv']
   for q,a in r['extra']:
    text.extend([rgb(copper)+' rg '+path(face(q))+' f*',rgb(lemon)+' rg '+path(face(q).intersection(box(a-.29,0,a+.29,110)))+' f*' if face(q).intersection(box(a-.29,0,a+.29,110)).geom_type=='Polygon' and not face(q).intersection(box(a-.29,0,a+.29,110)).is_empty else ''])
  text+=[artpath(t[b]),'Q']
  stream(pg,'\n'.join(text))
 pg.get_pixmap(matrix=fitz.Matrix(PX,PX)).save(root/'art/Forms.jpg',jpg_quality=96)
 panels=dict(banks=terraces(),roofs=list(spires()),rows=[dict(art=artpath(q),uv=cells[i]['uv'])for i,q in enumerate(t)],parts=out)
 return panels
if __name__=='__main__':
 data=json.loads(json.dumps(matter(),default=int))
 (root/'repairs.json').write_text(json.dumps(repairs,indent=2))
 reference_geometry=hashlib.sha256(json.dumps(data,sort_keys=True).encode()).hexdigest()
 data['geometry_key']=reference_geometry
 data['design']=cfg
 data['skins']={t:hashlib.sha256((root/'art'/(t+'.jpg')).read_bytes()).hexdigest() for t in ('Spread','Colophon','Jacket')}
 data['key']=hashlib.sha256(json.dumps(data,sort_keys=True).encode()).hexdigest()
 (root/'garden.json').write_text(json.dumps(data,separators=(',',':')))
 print(data['key'],len(data['parts']),Counter(q['kind']for q in data['parts']))
