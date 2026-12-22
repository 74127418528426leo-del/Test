"""Orthographic, textured, depth-buffered view of the exact printed faces."""
from motion import *
from PIL import ImageFilter,ImageEnhance
import os
VIEW=np.array([.045,.70,.71]);VIEW=VIEW/np.linalg.norm(VIEW)
RIGHT=np.cross(VIEW,[0,0,1]);RIGHT=RIGHT/np.linalg.norm(RIGHT)
UP=np.cross(RIGHT,VIEW)
def proj(p):return np.array([np.dot(p,RIGHT),-np.dot(p,UP),np.dot(p,VIEW)])
def mapping(f):
 M=np.array([[x,y,1] for x,y in f.src]);return np.linalg.solve(M,np.array(f.dst))
def convert(m,p):return np.array([p[0],p[1],1])@m
def bounds(allfaces):
 p=np.array([proj(convert(mapping(f),v))[:2] for f in allfaces for v in f.poly])
 return p.min(0),p.max(0)
def render(fs,size,extent,caption=False):
 W,H=size; pad=70 if caption else 25; top=110 if caption else 25; bottom=75 if caption else 25
 lo,hi=extent;scale=min((W-2*pad)/(hi[0]-lo[0]),(H-top-bottom)/(hi[1]-lo[1]))
 off=np.array([(W-scale*(hi[0]+lo[0]))/2,top+(H-top-bottom-scale*(hi[1]-lo[1]))/2-scale*lo[1]])
 off[1]=top+(H-top-bottom-scale*(hi[1]-lo[1]))/2-scale*lo[1]
 def screen(p):
  q=proj(p);return np.array([q[0]*scale+off[0],q[1]*scale+off[1],q[2]])
 rng=np.random.default_rng(7);yy=np.arange(H)[:,None];noise=rng.normal(0,.65,(H,W))
 bg=np.empty((H,W,4),np.uint8)
 for i,c in enumerate([237,225,205]):bg[:,:,i]=np.clip(c+7*(1-yy/H)+noise,0,255)
 bg[:,:,3]=255;img=Image.fromarray(bg,'RGBA')
 # soft tabletop shadow from base perimeter
 sh=Image.new('L',(W,H));d=ImageDraw.Draw(sh)
 for f in fs[:2]:
  M=mapping(f);d.polygon([tuple(screen(convert(M,p))[:2]+[5,9]) for p in f.poly],fill=100)
 sh=sh.filter(ImageFilter.GaussianBlur(15));layer=Image.new('RGBA',(W,H),(53,41,28,0));layer.putalpha(sh);img=Image.alpha_composite(img,layer)
 Z=np.full((H,W),-np.inf,np.float32)
 def draw(f):
  nonlocal img,Z
  M=mapping(f);P=np.array([screen(convert(M,p)) for p in f.poly])
  x0=max(0,int(np.floor(P[:,0].min()))-2);x1=min(W,int(np.ceil(P[:,0].max()))+3)
  y0=max(0,int(np.floor(P[:,1].min()))-2);y1=min(H,int(np.ceil(P[:,1].max()))+3)
  if x1<=x0 or y1<=y0:return
  # A source-to-screen affine map, inverted for the texture sampler
  T=np.array([screen(convert(M,p)) for p in [(0,0),(1,0),(0,1)]])
  origin=T[0,:2];U=T[1,:2]-origin;Vv=T[2,:2]-origin
  A=np.column_stack([U,Vv])
  if abs(np.linalg.det(A))<1e-7:return
  inv=np.linalg.inv(A)
  # PIL coefficients map local output pixels to source texture pixels
  v=inv@(np.array([x0,y0])-origin)
  coeff=(inv[0,0]*S,inv[0,1]*S,v[0]*S,inv[1,0]*S,inv[1,1]*S,v[1]*S)
  tex=f.art.im.transform((x1-x0,y1-y0),Image.Transform.AFFINE,coeff,Image.Resampling.BILINEAR)
  mask=Image.new('L',tex.size);md=ImageDraw.Draw(mask)
  def sp(p):return tuple(screen(convert(M,p))[:2]-[x0,y0])
  md.polygon([sp(p) for p in f.poly],fill=255)
  for hole in f.holes:md.polygon([sp(p) for p in hole],fill=0)
  alpha=np.minimum(np.array(mask),np.array(tex.getchannel('A')))
  ys,xs=np.mgrid[y0:y1,x0:x1]
  uv=inv@np.stack([(xs-origin[0]).ravel(),(ys-origin[1]).ravel()])
  depth=(T[0,2]+(T[1,2]-T[0,2])*uv[0]+(T[2,2]-T[0,2])*uv[1]).reshape(xs.shape)
  sub=Z[y0:y1,x0:x1];ok=(alpha>20)&(depth>=sub-1e-4)
  if not np.any(ok):return
  arr=np.array(tex);n=np.cross(M[0],M[1]);nn=np.linalg.norm(n)
  n=n/nn if nn>1e-8 else np.array([0,0,1])
  light=np.array([-.35,-.25,.90]);shade=.77+.23*abs(np.dot(n,light))
  arr[:,:,:3]=np.clip(arr[:,:,:3]*shade,0,255).astype(np.uint8)
  dst=np.array(img.crop((x0,y0,x1,y1)));dst[ok,:3]=arr[ok,:3];dst[ok,3]=255
  img.paste(Image.fromarray(dst),(x0,y0));sub[ok]=depth[ok]
 for f in fs[:2]:draw(f)
 # Project lifted pieces onto the base with soft, restrained contact shadows
 shadow=Image.new('L',(W,H));d=ImageDraw.Draw(shadow)
 for f in fs[2:]:
  M=mapping(f)
  def sh(p):
   q=convert(M,p);q=np.array([q[0]+q[2]*.32,q[1]+q[2]*.20,0])
   return tuple(screen(q)[:2])
  d.polygon([sh(p) for p in f.poly],fill=42)
  for hole in f.holes:d.polygon([sh(p) for p in hole],fill=0)
 shadow=shadow.filter(ImageFilter.GaussianBlur(float(max(1,scale*.35))))
 layer=Image.new('RGBA',(W,H),(42,43,26,0));layer.putalpha(shadow);img=Image.alpha_composite(img,layer)
 for f in fs[2:]:draw(f)
 if caption:
  d=ImageDraw.Draw(img);f=ImageFont.truetype(FONTS['serif'],42);sm=ImageFont.truetype(FONTS['sans'],17)
  d.text((48,19),'Still Waters',font=f,fill=INK)
  d.text((51,74),'PSALM 23:2  /  PAPER ENGINEERING STUDY',font=sm,fill='#536654')
  d.text((48,H-35),'Ideal paper geometry  ·  Removable cairn and hand-operated boat',font=sm,fill='#536654')
 return img.convert('RGB')
if __name__=='__main__':
 import sys
 bases,parts=build();ts=np.linspace(0,math.pi,25)
 ex=bounds([f for t in ts for f in poses(bases,parts,t)])
 out='output';os.makedirs(out,exist_ok=True)
 for angle in [90,135,180]:
  fs=poses(bases,parts,math.radians(angle),angle==180)
  render(fs,(1800,1250),bounds(fs),True).save(out+'/Still_Waters_'+str(angle)+'.jpg',quality=94,subsampling=0,optimize=True)
 # A second camera shows raised scenery with a partly open rear leaf.
 VIEW=np.array([.18,.84,.53]);VIEW/=np.linalg.norm(VIEW)
 RIGHT=np.cross(VIEW,[0,0,1]);RIGHT/=np.linalg.norm(RIGHT)
 UP=np.cross(RIGHT,VIEW)
 fs=poses(bases,parts,math.radians(155),True)
 render(fs,(1800,1250),bounds(fs),True).save(out+'/Still_Waters_Hero.jpg',quality=94,subsampling=0,optimize=True)
 # Restore the animation camera.
 VIEW=np.array([.045,.70,.71]);VIEW/=np.linalg.norm(VIEW)
 RIGHT=np.cross(VIEW,[0,0,1]);RIGHT/=np.linalg.norm(RIGHT)
 UP=np.cross(RIGHT,VIEW)
 if '--movie' in sys.argv:
  os.makedirs('tmp/frames',exist_ok=True)
  for i,t in enumerate(np.linspace(math.radians(2),math.pi,61)):
   render(poses(bases,parts,t),(1100,760),ex).save('tmp/frames/%03d.png'%i)
