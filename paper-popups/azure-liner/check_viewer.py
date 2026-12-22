"""Compile and link the viewer's actual shaders with a surfaceless GLES 3 context."""
import ctypes as C,re,sys
from pathlib import Path
from ctypes.util import find_library
R=Path(__file__).resolve().parent
E=C.CDLL(find_library('EGL'));G=C.CDLL(find_library('GLESv2'))
I=C.c_int;U=C.c_uint;P=C.c_void_p;S=C.c_char_p
def fn(lib,name,ret,*args):
 f=getattr(lib,name);f.restype=ret;f.argtypes=list(args);return f
def ints(*a):return (I*len(a))(*a)
display=fn(E,'eglGetPlatformDisplay',P,U,P,C.POINTER(I))(0x31DD,None,None)
init=fn(E,'eglInitialize',U,P,C.POINTER(I),C.POINTER(I))
major=I();minor=I()
if not init(display,C.byref(major),C.byref(minor)):raise RuntimeError('Surfaceless EGL is unavailable')
fn(E,'eglBindAPI',U,U)(0x30A0)
config=P();count=I()
choose=fn(E,'eglChooseConfig',U,P,C.POINTER(I),C.POINTER(P),I,C.POINTER(I))
assert choose(display,ints(0x3033,1,0x3040,0x40,0x3024,8,0x3023,8,0x3022,8,0x3025,24,0x3038),C.byref(config),1,C.byref(count)) and count.value
ctx=fn(E,'eglCreateContext',P,P,P,P,C.POINTER(I))(display,config,None,ints(0x3098,3,0x3038))
surf=fn(E,'eglCreatePbufferSurface',P,P,P,C.POINTER(I))(display,config,ints(0x3057,1100,0x3056,680,0x3038))
assert ctx and surf and fn(E,'eglMakeCurrent',U,P,P,P,P)(display,surf,surf,ctx)
create=fn(G,'glCreateShader',U,U)
source=fn(G,'glShaderSource',None,U,I,C.POINTER(S),C.POINTER(I))
compile=fn(G,'glCompileShader',None,U)
get=fn(G,'glGetShaderiv',None,U,U,C.POINTER(I))
log=fn(G,'glGetShaderInfoLog',None,U,I,C.POINTER(I),P)
template=(R/'viewer_template.html').read_text()
def shader(kind,code):
 obj=create(kind);b=S(code.encode());source(obj,1,C.byref(b),None);compile(obj)
 ok=I();get(obj,0x8B81,C.byref(ok))
 if not ok.value:
  buf=C.create_string_buffer(8192);log(obj,8192,None,buf);raise RuntimeError(buf.value.decode())
 return obj
vs=shader(0x8B31,re.search(r'shader\(gl.VERTEX_SHADER,`(.*?)`\)',template,re.S).group(1))
fs=shader(0x8B30,re.search(r'shader\(gl.FRAGMENT_SHADER,`(.*?)`\)',template,re.S).group(1))
prog=fn(G,'glCreateProgram',U)()
attach=fn(G,'glAttachShader',None,U,U);attach(prog,vs);attach(prog,fs)
fn(G,'glLinkProgram',None,U)(prog)
ok=I();fn(G,'glGetProgramiv',None,U,U,C.POINTER(I))(prog,0x8B82,C.byref(ok))
if not ok.value:
 buf=C.create_string_buffer(8192);fn(G,'glGetProgramInfoLog',None,U,I,C.POINTER(I),P)(prog,8192,None,buf);raise RuntimeError(buf.value.decode())
print('PASS: WebGL 2 compatible GLSL ES 3 shaders compiled and linked on surfaceless EGL.')

# Optional offscreen rendering of the same buffers used by Viewer.html.
if '--image' in sys.argv:
 import json,base64,io,math
 import numpy as np
 from PIL import Image
 html=(R/'output/Viewer.html').read_text()
 data=json.loads(re.search(r'const DATA=(.*);',html).group(1))
 textures=json.loads(re.search(r'const TEX=(.*);',html).group(1))
 fn(G,'glUseProgram',None,U)(prog)
 loc=fn(G,'glGetUniformLocation',I,U,S)
 u=lambda s:loc(prog,s.encode())
 fn(G,'glUniform1f',None,I,C.c_float)(u('angle'),math.pi)
 def look(eye,at):
  z=np.array(eye)-at;z=z/np.linalg.norm(z)
  x=np.cross([0,1,0],z);x=x/np.linalg.norm(x);y=np.cross(z,x)
  a=np.eye(4);a[:3,:3]=[x,y,z];a[:3,3]=-a[:3,:3]@eye;return a
 az,el=map(math.radians,[19,19]);at=np.array([0,.31,0]);dist=4.2
 eye=at+dist*np.array([math.sin(az)*math.cos(el),math.sin(el),-math.cos(az)*math.cos(el)])
 f=1/math.tan(math.radians(43)/2);n=.03;far=100
 proj=np.array([[f/(1100/680),0,0,0],[0,f,0,0],[0,0,(far+n)/(n-far),2*far*n/(n-far)],[0,0,-1,0]])
 vp=np.ascontiguousarray((proj@look(eye,at)).T,dtype='float32')
 fn(G,'glUniformMatrix4fv',None,I,I,U,P)(u('vp'),1,0,vp.ctypes.data)
 genva=fn(G,'glGenVertexArrays',None,I,C.POINTER(U));bindva=fn(G,'glBindVertexArray',None,U)
 genbuf=fn(G,'glGenBuffers',None,I,C.POINTER(U));bindbuf=fn(G,'glBindBuffer',None,U,U)
 bufdata=fn(G,'glBufferData',None,U,C.c_ssize_t,P,U)
 enable=fn(G,'glEnableVertexAttribArray',None,U)
 attrib=fn(G,'glVertexAttribPointer',None,U,I,U,U,I,P)
 gentex=fn(G,'glGenTextures',None,I,C.POINTER(U));bindtex=fn(G,'glBindTexture',None,U,U)
 teximage=fn(G,'glTexImage2D',None,U,I,I,I,I,I,U,U,P)
 param=fn(G,'glTexParameteri',None,U,U,I);uni=fn(G,'glUniform1i',None,I,I)
 fn(G,'glViewport',None,I,I,I,I)(0,0,1100,680)
 fn(G,'glClearColor',None,C.c_float,C.c_float,C.c_float,C.c_float)(.92,.90,.86,1)
 fn(G,'glClear',None,U)(0x4000|0x0100);fn(G,'glEnable',None,U)(0x0B71)
 draw=fn(G,'glDrawArrays',None,U,I,I)
 for key,encoded in data.items():
  a=np.frombuffer(base64.b64decode(encoded),dtype='<f4')
  va=U();buf=U();tex=U();genva(1,C.byref(va));bindva(va);genbuf(1,C.byref(buf));bindbuf(0x8892,buf)
  bufdata(0x8892,a.nbytes,a.ctypes.data,0x88E4)
  enable(0);attrib(0,4,0x1406,0,24,None);enable(1);attrib(1,2,0x1406,0,24,16)
  gentex(1,C.byref(tex));bindtex(0x0DE1,tex)
  if key in textures:
   im=Image.open(io.BytesIO(base64.b64decode(textures[key]))).convert('RGBA').transpose(Image.Transpose.FLIP_TOP_BOTTOM)
  else:im=Image.new('RGBA',(1,1),(234,228,212,255))
  raw=C.create_string_buffer(im.tobytes())
  teximage(0x0DE1,0,0x1908,im.width,im.height,0,0x1908,0x1401,raw)
  param(0x0DE1,0x2801,0x2601);param(0x0DE1,0x2800,0x2601)
  param(0x0DE1,0x2802,0x812F);param(0x0DE1,0x2803,0x812F)
  uni(u('paper'),int(key.startswith('wall') or key in ('rail','boat')));uni(u('solid'),int(key=='drive'))
  draw(4,0,len(a)//6)
 pixels=(C.c_ubyte*(1100*680*4))()
 fn(G,'glReadPixels',None,I,I,I,I,U,U,P)(0,0,1100,680,0x1908,0x1401,pixels)
 Image.frombytes('RGBA',(1100,680),bytes(pixels)).transpose(Image.Transpose.FLIP_TOP_BOTTOM).save('/tmp/azure-viewer-check.png')
 print('Rendered /tmp/azure-viewer-check.png')
