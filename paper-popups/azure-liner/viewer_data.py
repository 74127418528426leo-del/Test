"""Pack the same cut geometry into a self-contained WebGL viewer."""
from design import *
import base64,struct,collections,math,json
m=json.loads((ROOT/'scene.json').read_text())
groups=collections.defaultdict(list)
def signed(p):return sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(p,p[1:]+p[:1]))/2
def cross(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
def triangles(p):
 ids=list(range(len(p)));out=[]
 if signed(p)<0:ids.reverse()
 while len(ids)>3:
  found=False
  for j,i in enumerate(ids):
   a,b,c=ids[j-1],i,ids[(j+1)%len(ids)]
   if cross(p[a],p[b],p[c])<=1e-8:continue
   if any(cross(p[a],p[b],p[t])>=-1e-8 and cross(p[b],p[c],p[t])>=-1e-8 and cross(p[c],p[a],p[t])>=-1e-8 for t in ids if t not in (a,b,c)):continue
   out.append((a,b,c));ids.pop(j);found=True;break
  if not found:raise ValueError(('triangulation',p,ids))
 if len(ids)==3:out.append(tuple(ids))
 return out
def add(key,coords,uv,inds=None,reverse=False):
 if inds is None:inds=[(0,j,j+1) for j in range(1,len(coords)-1)]
 for tri in inds:
  for i in (tri[::-1] if reverse else tri):
   kind,x,b,h=coords[i];u,v=uv[i];groups[key].extend([x,b,h,kind,u,v])
uv4=[(0,0),(1,0),(1,1),(0,1)]
def F(x,b,h):return (0,x,b,h)
add('water',[F(0,0,0),F(L,0,0),F(L,D,0),F(0,D,0)],uv4)
add('rear',[(1,0,0,0),(1,L,0,0),(1,L,D,0),(1,0,D,0)],uv4,reverse=True)
for q in m['wallfaces']:
 b=q['b'];p=q['poly']
 add('wall'+str(b),[F(x,b,h) for x,h in p],[(x/L,h/H) for x,h in p],triangles(p),b>=102)
for q in m['decks']:
 p=q['poly'];h=q['h']
 add('decktop' if h in (40,360) else 'deck',[F(x,b,h) for x,b in p],[(x/L,b/204) for x,b in p])
for q in m['galleries']+m['boats']:
 x,w,b,h,sg=q['x'],q['w'],q['b'],q['h'],q['sign'];r=b+sg*6
 for z,key in [(h,'floor'),(h+11,'canopy')]:
  add(key,[F(x,b,z),F(x+w,b,z),F(x+w,r,z),F(x,r,z)],uv4,reverse=sg<0)
 add('boat' if q['id'].startswith('L') else 'rail',[F(x,r,h),F(x+w,r,h),F(x+w,r,h+11),F(x,r,h+11)],uv4,reverse=sg>0)
for q in m['drives']:
 x,w=q['x'],q['w']
 add('drive',[(1,x,2,0),(1,x+w,2,0),F(x+w,2,28),F(x,2,28)],uv4)
for q in m['caps']:
 add('cap'+('tier' if q['kind'].startswith('tier') else q['kind']),[(3,x,b,h) for x,b,h in q['points']],uv4)
def enc(a):
 from array import array
 ar=array('f',a)
 if sys.byteorder!='little':ar.byteswap()
 return base64.b64encode(ar.tobytes()).decode()
data={k:enc(v) for k,v in groups.items()}
from PIL import Image
import io
def texture(k):
 im=Image.open(ROOT/'art'/(k+'.png')).convert('RGB')
 if max(im.size)>2048:im.thumbnail((2048,2048),Image.Resampling.LANCZOS)
 buf=io.BytesIO();im.save(buf,format='PNG',optimize=True)
 return base64.b64encode(buf.getvalue()).decode()
textures={k:texture(k) for k in groups if k!='drive'}
template=(ROOT/'viewer_template.html').read_text()
(ROOT/'output/Viewer.html').write_text(template.replace('/*DATA*/',json.dumps(data,separators=(',',':'))).replace('/*TEXTURES*/',json.dumps(textures,separators=(',',':'))))
print('Viewer',len(groups),'batches',sum(len(a)//18 for a in groups.values()),'triangles')

