"""Check shader compilation/linking with a local EGL ES 3 context and validate packed data."""
import ctypes as C,os,re,json,base64,subprocess,gzip
from pathlib import Path
R=Path(__file__).resolve().parent
os.environ.setdefault('EGL_PLATFORM','surfaceless')
egl=C.CDLL('libEGL.so.1');gl=C.CDLL('libGLESv2.so.2')
I=C.c_int;P=C.c_void_p;U=C.c_uint
def fn(lib,n,res,args):
 f=getattr(lib,n);f.restype=res;f.argtypes=args;return f
get=fn(egl,'eglGetDisplay',P,[P]);init=fn(egl,'eglInitialize',U,[P,C.POINTER(I),C.POINTER(I)])
choose=fn(egl,'eglChooseConfig',U,[P,C.POINTER(I),C.POINTER(P),I,C.POINTER(I)])
bind=fn(egl,'eglBindAPI',U,[U]);ctx=fn(egl,'eglCreateContext',P,[P,P,P,C.POINTER(I)])
surf=fn(egl,'eglCreatePbufferSurface',P,[P,P,C.POINTER(I)]);current=fn(egl,'eglMakeCurrent',U,[P,P,P,P])
d=get(None);a=I();b=I();assert init(d,C.byref(a),C.byref(b))
attrs=(I*7)(0x3033,1,0x3040,0x40,0x3024,8,0x3038);conf=P();num=I()
assert choose(d,attrs,C.byref(conf),1,C.byref(num)) and num.value
assert bind(0x30A0)
cx=ctx(d,conf,None,(I*3)(0x3098,3,0x3038));assert cx
sf=surf(d,conf,(I*5)(0x3057,16,0x3056,16,0x3038));assert sf and current(d,sf,sf,cx)
create=fn(gl,'glCreateShader',U,[U]);source=fn(gl,'glShaderSource',None,[U,I,C.POINTER(C.c_char_p),C.POINTER(I)])
compile=fn(gl,'glCompileShader',None,[U]);status=fn(gl,'glGetShaderiv',None,[U,U,C.POINTER(I)])
log=fn(gl,'glGetShaderInfoLog',None,[U,I,C.POINTER(I),C.c_char_p])
src=(R/'viewer_template.html').read_text()
shaders=[]
for typ,code in zip((0x8B31,0x8B30),re.findall(r'shader\(gl\.(?:VERTEX|FRAGMENT)_SHADER,`(.*?)`\)',src,re.S)):
 s=create(typ);v=C.c_char_p(code.encode());source(s,1,C.byref(v),None);compile(s);ok=I();status(s,0x8B81,C.byref(ok))
 buf=C.create_string_buffer(4096);log(s,4096,None,buf);assert ok.value,buf.value;shaders.append(s)
assert len(shaders)==2
pr=fn(gl,'glCreateProgram',U,[])();attach=fn(gl,'glAttachShader',None,[U,U]);link=fn(gl,'glLinkProgram',None,[U])
for s in shaders:attach(pr,s)
link(pr);ok=I();fn(gl,'glGetProgramiv',None,[U,U,C.POINTER(I)])(pr,0x8B82,C.byref(ok))
buf=C.create_string_buffer(4096);fn(gl,'glGetProgramInfoLog',None,[U,I,C.POINTER(I),C.c_char_p])(pr,4096,None,buf);assert ok.value,buf.value
html=(R/'output/Aurelia_Viewer.html').read_text()
packed=json.loads(re.search(r'const PACK=(.*?);',html).group(1))
inst=json.loads(gzip.decompress(base64.b64decode(packed)))['inst']
assert sum(len(base64.b64decode(v))//24 for v in inst.values())==50974
js=html.split('<script>',1)[1].split('</script>',1)[0]
temp=Path('/tmp/aurelia-viewer-check.js');temp.write_text(js)
subprocess.run(['node','--check',str(temp)],check=True)
print('EGL ES 3 shader compile and link passed. JavaScript syntax and 50,974 instances verified.')
