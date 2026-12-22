"""Render the same cut patterns as a thin-paper scene and a true camera orbit."""
import os
os.environ.setdefault('OPENBLAS_NUM_THREADS','1')
os.environ.setdefault('OMP_NUM_THREADS','1')
from model import *
import ctypes as ct, subprocess, argparse, time
from PIL import ImageDraw, ImageFilter
P=ct.POINTER
F=P(ct.c_float);I=P(ct.c_int);B=P(ct.c_uint8);L=P(ct.c_int64)
def ptr(a,t):return a.ctypes.data_as(t)
def compile_raster():
 lib=ROOT/'tmp'/'raster.so';src=ROOT/'raster.cpp';lib.parent.mkdir(exist_ok=True)
 if not lib.exists() or lib.stat().st_mtime<src.stat().st_mtime:
  subprocess.run(['g++','-O3','-std=c++17','-shared','-fPIC',str(src),'-o',str(lib)],check=True)
 c=ct.CDLL(str(lib));c.raster.argtypes=[ct.c_int]*4+[F,F,F,F,I,I,B,L,I,I,F,B,F,ct.c_int,ct.c_int]
 return c
class Render:
 def __init__(self):
  self.data=prepare();self.mesh=Mesh(self.data[0]);self.lib=compile_raster()
  def texture(im):
   smooth=im.convert('RGB').filter(ImageFilter.GaussianBlur(.85)).convert('RGBA')
   smooth.putalpha(im.getchannel('A'))
   return np.asarray(smooth,dtype=np.uint8).copy()
  imgs=[texture(p.im) for p in self.data[0]]+[texture(reverse_art(p)) for p in self.data[0]]
  self.tw=np.array([a.shape[1] for a in imgs],np.int32);self.th=np.array([a.shape[0] for a in imgs],np.int32)
  sizes=np.array([a.size for a in imgs],np.int64);self.offset=np.r_[0,np.cumsum(sizes[:-1])].astype(np.int64)
  self.tex=np.concatenate([a.ravel() for a in imgs])
  self.light=unit(np.array([-.42,.52,1.]));self.SW=2048
  self.lightproj=self.basis(self.light)
 def basis(self,view):
  right=unit(np.cross(view,[0,0,1]));up=np.cross(right,view)
  return np.array([right,-up,view]).T
 def shadow_coords(self,V):
  q=V@self.lightproj
  out=q.copy();out[...,0]=q[...,0]*(self.SW/760)+self.SW/2
  out[...,1]=q[...,1]*(self.SW/760)+self.SW/2
  return out.astype('float32')
 def call(self,mode,W,H,V,uv,sh,shade,ids,flags,depth,rgb,shadow):
  n=len(ids)
  self.lib.raster(mode,W,H,n,ptr(V,F),ptr(uv,F),ptr(sh,F),ptr(shade,F),ptr(ids,I),ptr(flags,I),
   ptr(self.tex,B),ptr(self.offset,L),ptr(self.tw,I),ptr(self.th,I),ptr(depth,F),ptr(rgb,B),
   ptr(shadow,F) if shadow is not None else F(),self.SW if shadow is not None else 0,self.SW)
 def frame(self,theta,az=22,el=34,W=1280,H=800,hero=False,focus=False,caption=None,fit=1.):
  V,uv,ids,flags,normals=build_mesh(self.data,self.mesh,theta,fit)
  if focus:
   names=[p.name for p in self.data[0]]
   chosen=[i for i,n in enumerate(names) if n.startswith(('TREE','FRUIT','BOUGH','SCULPTURE'))]
   keep=np.isin(ids,chosen+[i+len(names) for i in chosen])
   V,uv,ids,flags,normals=[a[keep] for a in (V,uv,ids,flags,normals)]
  V=np.ascontiguousarray(V,np.float32);uv=np.ascontiguousarray(uv,np.float32)
  ids=np.ascontiguousarray(ids,np.int32);flags=np.ascontiguousarray(flags,np.int32)
  sh=np.ascontiguousarray(self.shadow_coords(V))
  shade=np.ascontiguousarray(.69+.31*np.maximum(0,normals@self.light),np.float32)
  S=self.SW;sd=np.full((S,S),-1e8,np.float32);dummy=np.zeros(3,np.uint8)
  self.call(0,S,S,sh,uv,sh,shade,ids,flags,sd,dummy,None)
  a,e=np.radians([az,el]);view=unit(np.array([math.sin(a)*math.cos(e),math.cos(a)*math.cos(e),math.sin(e)]))
  basis=self.basis(view);q=V@basis
  if hero or focus:
   region=q
   if focus:
    names=[p.name for p in self.data[0]]
    chosen=[i for i,n in enumerate(names) if n.startswith(('TREE','FRUIT','BOUGH','SCULPTURE'))]
    region=q[np.isin(ids,chosen+ [i+len(names) for i in chosen])]
   lo=region[:,:,:2].min(axis=(0,1));hi=region[:,:,:2].max(axis=(0,1))
   scale=min((W-100)/(hi[0]-lo[0]),(H-170)/(hi[1]-lo[1]))
   if focus and not hero:scale=min(W/155,H/140)
   off=np.array([(W-scale*(hi[0]+lo[0]))/2,85+(H-150-scale*(hi[1]+lo[1]))/2])
  else:
   scale=min(W/630,H/400);off=np.array([W/2,H/2+7])
  scr=q.copy();scr[:,:,0]=q[:,:,0]*scale+off[0];scr[:,:,1]=q[:,:,1]*scale+off[1]
  scr=np.ascontiguousarray(scr,np.float32)
  # A large studio floor receives the card's shadow.
  g=np.array([[[-1300,-1300,-.6],[1300,-1300,-.6],[1300,1300,-.6]],
              [[-1300,-1300,-.6],[1300,1300,-.6],[-1300,1300,-.6]]],np.float32)
  gq=g@basis;gq[:,:,0]=gq[:,:,0]*scale+off[0];gq[:,:,1]=gq[:,:,1]*scale+off[1]
  gq=np.ascontiguousarray(gq,np.float32);gsh=np.ascontiguousarray(self.shadow_coords(g))
  guv=np.zeros((2,3,2),np.float32);gi=np.full(2,-2,np.int32);gf=np.zeros(2,np.int32);gs=np.ones(2,np.float32)
  depth=np.full((H,W),-1e8,np.float32);rgb=np.zeros((H,W,3),np.uint8)
  self.call(1,W,H,gq,guv,gsh,gs,gi,gf,depth,rgb,sd)
  self.call(1,W,H,scr,uv,sh,shade,ids,flags,depth,rgb,sd)
  im=Image.fromarray(rgb,'RGB')
  if hero:
   d=ImageDraw.Draw(im)
   f=ImageFont.truetype(str(FONT),max(24,W//35));sm=ImageFont.truetype(str(FONT),max(12,W//95))
   d.text((32,12),'Tree of Life' if focus else 'Crown of Life',font=f,fill='#23443f')
   d.text((35,20+W//32),'TREE DETAIL  /  CITY STRUCTURES HIDDEN' if focus else 'REVELATION 22:2  /  FOLDED PAPER STUDY',font=sm,fill='#4f6052')
   d.text((35,H-28),'REVELATION 22:2  ·  TREE DETAIL' if focus else 'TWELVE GATES  ·  ONE RIVER  ·  THE TREE OF LIFE',font=sm,fill='#4f6052')
  if caption:
   d=ImageDraw.Draw(im);f=ImageFont.truetype(str(FONT),18)
   d.text((24,18),caption,font=f,fill='#23443f',stroke_width=1,stroke_fill='#e4d4b5')
  return im
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--movie',action='store_true');ap.add_argument('--test',action='store_true');args=ap.parse_args()
 out=ROOT/'output';out.mkdir(exist_ok=True);r=Render()
 if args.test:
  r.frame(math.pi,22,34,1200,760,True).save(out/'Test.jpg',quality=93);return
 r.frame(math.pi,22,34,1800,1100,True).save(out/'Crown_of_Life_Hero.jpg',quality=94,subsampling=0)
 r.frame(math.pi,202,34,1600,1000,True).save(out/'Crown_of_Life_Reverse.jpg',quality=94,subsampling=0)
 r.frame(math.pi,22,25,1600,1100,True,True).save(out/'Tree_Detail.jpg',quality=94,subsampling=0)
 r.frame(math.pi,135,25,1600,1100,True,True).save(out/'Tree_Side.jpg',quality=94,subsampling=0)
 if args.movie:
  W,H=1280,800
  proc=subprocess.Popen(['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24',
   '-s',f'{W}x{H}','-r','20','-i','-','-an','-c:v','libx264','-preset','fast','-crf','26',
   '-pix_fmt','yuv420p','-movflags','+faststart',str(out/'Crown_of_Life_360.mp4')],stdin=subprocess.PIPE)
  shots=[(t,22) for t in np.linspace(math.radians(5),math.radians(179.9),41)]
  shots += [(math.pi,22)]*24
  shots += [(math.pi,22+360*i/240) for i in range(1,241)]
  shots += [(math.pi,382)]*12
  start=__import__('time').time()
  for i,(t,az) in enumerate(shots):
   im=r.frame(float(t),float(az),34,W,H,caption=('Opening · canopy folds' if i<41 else 'Open · fitting the slotted sculpture' if i<65 else 'Fully open · hand-fitted sculpture, boughs and fruit'),fit=(0. if i<41 else min(1.,(i-40)/24)))
   proc.stdin.write(im.tobytes())
   if i%40==0:print('frame',i,'of',len(shots),'seconds',round(__import__('time').time()-start,1),flush=True)
  proc.stdin.close();assert proc.wait()==0
  proc=subprocess.Popen(['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24',
   '-s',f'{W}x{H}','-r','20','-i','-','-an','-c:v','libx264','-preset','fast','-crf','25',
   '-pix_fmt','yuv420p','-movflags','+faststart',str(out/'Tree_360.mp4')],stdin=subprocess.PIPE)
  for i in range(161):
   im=r.frame(math.pi,22+360*i/160,25,W,H,False,True,'Tree detail · hand-fitted boughs and fruit');proc.stdin.write(im.tobytes())
  proc.stdin.close();assert proc.wait()==0
if __name__=='__main__':main()
