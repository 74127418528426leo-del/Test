"""Render the same coloured triangles and lift with the viewer's GLSL, headless."""
from pose import *
p=root
import subprocess,sys,moderngl as gl,ast
from scipy.spatial import ConvexHull
from PIL import Image
from math import pi
source=(p/'shaders.js').read_text()
def shader(tag):
 start=source.index('const '+tag+'=');end=source.index("';",start)
 s=ast.literal_eval(source[start+len('const '+tag+'='):end+1].replace("'+\n'",""))
 return s.replace('#version 300 es','#version 330').replace('precision highp float;','').replace('precision highp sampler2DShadow;','').replace('highp ','')
ctx=gl.create_standalone_context(backend='egl')
W,H=(1440,900)if 'big'in sys.argv else((1280,800)if 'run'in sys.argv else (1008,630))
ctx.enable(gl.DEPTH_TEST);ctx.depth_func='<='
prog=ctx.program(vertex_shader=shader('vert'),fragment_shader=shader('frag'));shade=ctx.program(vertex_shader=shader('vert'),fragment_shader='#version 330\nvoid main(){}')
zmap=ctx.depth_texture((2048,2048));zmap.compare_func='<=';zmap.repeat_x=False;zmap.repeat_y=False
depth=ctx.framebuffer(depth_attachment=zmap)
ms=ctx.framebuffer([ctx.renderbuffer((W,H),components=3,samples=4)],ctx.depth_renderbuffer((W,H),samples=4))
dest=ctx.simple_framebuffer((W,H),components=3)
textures={};shapes=[]

def load(q,c,kind,tex):
 if tex not in textures:
  im=Image.open(p/'art'/((tex if tex not in ['Edge','Table'] else 'Jacket')+'.jpg')).convert('RGB')
  t=ctx.texture(im.size,3,im.tobytes());t.build_mipmaps();t.anisotropy=4;t.repeat_x=t.repeat_y=False;textures[tex]=t
 v=ctx.buffer(np.asarray(np.c_[q,c],dtype='f').tobytes())
 va=ctx.vertex_array(prog,[(v,'3f 4f','p','al')]);sh=ctx.vertex_array(shade,[(v,'3f 16x','p')])
 shapes.append((va,sh,kind,textures[tex]))
def mat(A,x,y,w,h):
 a=np.eye(4);a[:3,:3]=A*np.array([2/w,2/h,-1/1600])[:,None];a[:2,3]=[-2*x/w,-2*y/h];return np.asarray(a.T,'f').tobytes()
vv=list(pieces());v=np.vstack([q for k,j,t,q,u in vv]);u=np.vstack([u for k,j,t,q,u in vv]);load(v,np.c_[u,np.zeros_like(u)],0,'Forms')
cap,extra=silk();load(cap,extra,3,'Spire')
bk=list(boards())
for kind in (5,6):
 bank=[(v,u)for tag,k,tex,v,u in lively()if k==kind]
 geo=np.vstack([v for v,u in bank]);coord=np.vstack([u for v,u in bank])
 load(geo,np.c_[coord,np.zeros_like(coord)],kind,'Flora')
for k,j,t,q,u in bk:load(q,np.c_[u,np.ones_like(u)if t=='Edge'else np.zeros_like(u)],j,t)
q=np.array([[-1,-1],[1,-1],[1,1],[-1,-1],[1,1],[-1,1]])*1600
load(np.c_[q,np.full(6,-1.37)],np.zeros((6,4)),4,'Table')
P=v[ConvexHull(v).vertices]
# Fit the moving banks as well as the central lattice and covers.
limits={kind:np.vstack([a for k,j,t,a,u in lively()if j==kind])for kind in (5,6)}
limits={j:a[ConvexHull(a).vertices]for j,a in limits.items()}
lamp=mat(basis(-math.atan2(.48,.58),math.atan2(1,math.hypot(.48,.58))),-27,43,540,550)
prog['picked'].value=0;prog['lamp'].write(lamp);prog['spread'].value=0;prog['depth'].value=1
last=None
def draw(angle,yaw,pitch,zoom=1,detail=None):
 global last
 A=basis(yaw,pitch)
 pts=np.vstack([pose(P,angle),top(cap,extra,angle)]+[pose(q,angle,j)for k,j,t,q,u in bk]+[pose(a,angle,j)for j,a in limits.items()])@A.T
 hi,lo=pts.max(0),pts.min(0);cx,cy,_=(hi+lo)*.5;w,h,_=hi-lo
 mm=max(w/W,h/H)*1.09/zoom
 if detail:
  tx,ty,_=A@detail[0];mix=detail[2] if len(detail)>2 else 1
  cx+=(tx-cx)*mix;cy+=(ty-cy)*mix;mm+=(detail[1]/W-mm)*mix
 for shadow in [True,False]:
  if shadow and last==angle:continue
  a=shade if shadow else prog;b=depth if shadow else ms;b.use();b.clear(.91,.88,.82,1)
  a['cam'].write(lamp if shadow else mat(A,cx,cy,W*mm,H*mm));a['sc'].value=(sin(radians(angle/2)),cos(radians(angle/2)))
  if not shadow:prog['eye'].value=tuple(A[2]);zmap.use(1)
  for va,ds,j,t in shapes:
   if j==4 and (shadow or pitch<0):continue  # No tabletop in the underside inspection.
   a['kind'].value=j
   if not shadow:t.use(0)
   (ds if shadow else va).render()
 last=angle;ctx.copy_framebuffer(dest,ms)
 return dest.read(components=3,alignment=1)
def preview(k,*args):
 im=Image.frombytes('RGB',(W,H),draw(*args)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
 im.save(p/'tmp'/(k+'.jpg'),quality=96)
if __name__=='__main__':
 preview('hero',180,.198,.52)
 Image.open(p/'tmp'/'hero.jpg').save(p/'Card.png')
 preview('underside',175,2.2,-.4)
 preview('closing',22,-.6,.72)
 preview('wing',180,.255,.61,1,([111,2,31],101))
 preview('ray',180,3.52,.33,1,([0,12,55],183))
 preview('reveal',150,-.32,.58)
 preview('flutter',180,.25,.56,1,([117,-14,27],162))
 preview('pond',180,.38,.82,1,([-118,-19,19],158))
 preview('side',180,-math.pi/2,.21,1.01)
 preview('roof',180,0,1.571)
 preview('half',86,-.86,.32)
 preview('flat',0,.23,.89)
 preview('birds',180,.16,.28,1,([0,-50,17],111))
 preview('back',180,math.pi+.49,.42)
 preview('rising',132,-.59,.41)
 preview('spires',180,-.49,.38,1,([80,28,36],173))
 preview('full',180,0,.26,1,([0,4,40],336))

 if 'run' in sys.argv:
  out=p/'Card.mp4'
  f=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-vcodec','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','24','-i','-','-vf','vflip','-an','-c:v','libx264','-pix_fmt','yuv420p','-threads','2','-preset','veryfast','-crf','18','-movflags','+faststart','-metadata','comment=FoldScript Atelier '+key,str(out)],stdin=subprocess.PIPE)
  def ease(t):return .5-.5*cos(pi*min(1.,max(0.,t)))
  def mix(a,b,u):return a+(b-a)*u
  for i in range(745):
   s=i/24
   def ramp(t,l):return ease((s-t)/l)
   a=180*(ramp(.65,4.7)-ramp(25.7,4.6))
   yaw=-.33-.55*ramp(.35,2.24)+1.11*ramp(2.5,3.32)+2*pi*ramp(5.9,13.45)-.72*ramp(19.26,3.42)+.81*ramp(22.5,3.23)-1.1*ramp(25.5,2.61)+1.0*ramp(28.1,2.51)
   pitch=1.12-.64*ramp(1.0,4.21)-.17*ramp(6,2.3)+.30*ramp(8.68,1.95)-.3*ramp(11,2.5)+.5*ramp(13.5,2.14)-.32*ramp(16.5,2.54)-.21*ramp(19.65,2.1)+.34*ramp(21,2.25)-.13*ramp(24,1.84)+.61*ramp(26.15,4.11)
   detail=None
   if 19<=s<25.66:
    tr=ramp(21.2,2.36);focus=ramp(19,1.98)-ramp(23.94,1.72)
    target=[111*tr,-44+41*tr,21+9*tr]
    detail=(target,154+21*tr,focus)
   frame=draw(a,yaw,pitch,1,detail)
   if i in (0,72,146,292,460,528,600,671,744):
    image=Image.frombytes('RGB',(W,H),frame).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    image.resize((320,200),Image.Resampling.BOX).save(p/'tmp'/('frame%03d.png'%i))
   f.stdin.write(frame)
   if i%48==0:print(i,flush=True)
  f.stdin.close();assert f.wait()==0
