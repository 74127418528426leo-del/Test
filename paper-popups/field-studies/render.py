import bpy as b,os,sys,math,json,time
from math import *
from mathutils import Vector
from pathlib import Path
A=sys.argv[sys.argv.index('--')+1:]
data=json.load(open('model.json'))
planes=data['panels'];feet={k:v['feet'] for k,v in planes.items()}
off={k:v['b'] for k,v in planes.items()}
card=data['key']
floorcam=True
b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene
s.render.engine='CYCLES'
s.cycles.samples=int(A[0]);s.cycles.use_denoising=False;s.cycles.max_bounces=3;s.cycles.diffuse_bounces=2;s.cycles.transparent_max_bounces=48
s.render.resolution_x=int(A[1]);s.render.resolution_y=int(A[2]);s.render.resolution_percentage=100
s.view_settings.view_transform='Standard';s.view_settings.look='None'
s.render.image_settings.file_format='PNG';s.render.image_settings.compression=12;s.render.use_persistent_data=True
s.world=b.data.worlds.new('Softbox');s.world.use_nodes=True
s.world.node_tree.nodes['Background'].inputs[0].default_value=(1,.965,.93,1);s.world.node_tree.nodes['Background'].inputs[1].default_value=.69
def light(x,y,z,w,p,c):
 ob=b.data.lights.new('Soft','AREA');ob.energy=p;ob.shape='DISK';ob.size=w;ob.color=c
 k=b.data.objects.new('Soft',ob);s.collection.objects.link(k);k.location=(x,y,z);k.rotation_euler=(Vector((0,0,.44))-k.location).to_track_quat('-Z','Y').to_euler()
light(-2.8,-3.4,4.4,2.2,213,(1,.89,.77));light(2.2,1.7,3.1,2.3,82,(1,.97,.95))
camera=b.data.cameras.new('Camera');cam=b.data.objects.new('Camera',camera);s.collection.objects.link(cam);s.camera=cam
def rgb(h):
 return tuple((int(h[i:i+2],16)/255)**2.2 for i in (1,3,5))+(1,)
mats={}
def mat(code):
 if code in mats:return mats[code]
 m=b.data.materials.new(code);m.use_nodes=True;nt=m.node_tree;link=nt.links.new;node=nt.nodes.new
 p=nt.nodes.get('Principled BSDF');p.inputs['Roughness'].default_value=.91;p.inputs['Specular IOR Level'].default_value=.14
 if code[0]=='#':p.inputs['Base Color'].default_value=rgb(code)
 else:
  im=node('ShaderNodeTexImage');im.image=b.data.images.load(str(Path('tex/'+code+'.png').resolve()));im.extension='CLIP'
  g=node('ShaderNodeNewGeometry');mx=node('ShaderNodeMixRGB')
  link(g.outputs['Backfacing'],mx.inputs[0]);link(im.outputs[0],mx.inputs[1]);mx.inputs[2].default_value=rgb('#fffbf5')
  link(mx.outputs[0],p.inputs[0]);link(im.outputs[1],p.inputs['Alpha'])
 mats[code]=m;return m
objects={}
def quad(key,pts,code,rev=False):
 verts=[((x-127)*.01,-y*.01,z*.01) for x,y,z in pts] if key=='table' or not floorcam else [((x-127)*.01,-(sa*y+ca*z)*.01,(sa*z-ca*y)*.01) for x,y,z in pts]
 if key not in objects:
  me=b.data.meshes.new(key);me.from_pydata(verts,[],[[3,2,1,0] if rev else [0,1,2,3]]);me.update()
  ob=b.data.objects.new(key,me);s.collection.objects.link(ob);me.materials.append(mat(code));uv=me.uv_layers.new()
  for l in me.loops:
   U,V=[(0,0),(1,0),(1,1),(0,1)][l.vertex_index]
   if key.startswith('petal'):U=U/2+(.5 if key.endswith('r') else 0)
   if key.startswith('link'):U=1-U
   if key=='front':V=1-V
   uv.data[l.index].uv=U,V
  objects[key]=me
 else:
  me=objects[key]
  for v,p in zip(me.vertices,verts):v.co=p
  me.update()
def flat(key,a,w,y,d,h,code,rev=False,bias=0):
 quad(key,[pos(x,u,h,bias) for x,u in [(a,y),(a+w,y),(a+w,y+d),(a,y+d)]],code,rev)
def pos(x,u,h,bias=0):
 return (x,u*sa+h*ny+bias*zn,u*ca+h*zn-bias*ny)
def wall(key,a,w,y,h,d,code,bias=0):
 quad(key,[pos(x,y,q,bias) for x,q in [(a,h),(a+w,h),(a+w,h+d),(a,h+d)]],code)
def model(op):
 global sa,ca,ny,zn
 aa=radians(op/2);sa=sin(aa);ca=cos(aa)
 d=data['offset'];L=data['arm'];ny=-d/L*sa;zn=sqrt(1-ny**2)
 flat('front',0,254,0,184,0,'front',True)
 quad('back',[(0,0,0),(254,0,0),(254,-184*sa,184*ca),(0,-184*sa,184*ca)],'back')
 for k,p in planes.items():
  x,w,h=p['box'];wall(k,x,w,p['b'],0,h,k)
  for j,(a,e) in enumerate(p['feet']):
   flat('foot'+k+str(j),a,e-a,p['b'],8,.075,p['footcolor'],True)
 for i,(k,a,e) in enumerate(data['legs']):
  quad('K'+str(i),[(a,-d*sa,d*ca),(e,-d*sa,d*ca),pos(e,d,L),pos(a,d,L)],planes[k]['footcolor'])
  quad('Kfoot'+str(i),[(x,-u*sa,u*ca+.06) for x,u in [(a,d),(e,d),(e,d+8),(a,d+8)]],planes[k]['footcolor'])
  wall('Ktop'+str(i),a,e-a,d,L,data['top'],'#fff8e9',-.05)
 for n,k,f,a,e,h,l,skin in data['links']:
  name='link'+str(n)
  flat(name,a,e-a,off[k],l,h,name,True)
  wall('A'+str(n),a,e-a,off[k],h-data['tab'],data['tab'],'#fffaf1',.045)
  wall('B'+str(n),a,e-a,off[f],h,data['tab'],'#fffaf1',-.045)
 for i,(k,x,y,u,v,w) in enumerate(data['threads']):
  a=atan2(v-y,u-x)
  dx,dy=sin(a)*w*.5,-cos(a)*w*.5
  quad('thread'+str(i),[pos(xx,off[k],yy,-.1) for xx,yy in [(x+dx,y+dy),(u+dx,v+dy),(u-dx,v-dy),(x-dx,y-dy)]],'#241b1b')
 for i,(x,z,an,n) in enumerate(data['petals']):
  a=radians(an)
  for side in [-1,1]:
   tilt=radians(39 if i%2==0 else 48)*sa if (side>0)==(i%3!=0) else 0.
   def pet(u,v):
    dx=cos(tilt)*u
    return pos(x+dx*cos(a)-v*sin(a),off['D'],z+dx*sin(a)+v*cos(a),abs(u)*sin(tilt)+(.1+i*.012)*sa)
   u=-6 if side<0 else 0
   quad('petal'+str(i)+('l' if side<0 else 'r'),[pet(u,0),pet(u+6,0),pet(u+6,10.4),pet(u,10.4)],'petal'+str(n%5))
 quad('table',[(-3000,3000,-.42),(3254,3000,-.42),(3254,-3000,-.42),(-3000,-3000,-.42)],'#d8ba9e' if card=='heart' else '#f3f2ef')
def frame(name,op,az,el,target,length):
 model(op);a=radians(az);e=radians(el)
 camera.lens=66;cam.location=Vector(target)+Vector((cos(e)*sin(a),-cos(e)*cos(a),sin(e)))*length*camera.lens/36
 cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler()
 s.render.filepath=os.path.abspath('out/'+name+'.png');b.ops.render.render(write_still=True)
hero={'summit':(180,32,20,(.005,-.33,.55),3.65),'heart':(180,16,21,(.0,-.45,.57),3.58),'clipper':(180,23,18,(0,-.24,.69),3.15)}[card]
detail={'summit':(180,25,17,(-.14,-.58,.30),2.14),'heart':(180,16,19,(-.27,-.29,.90),2.04),'clipper':(180,30,20,(.10,-.26,.43),2.13)}[card]
shots={'hero':hero,'detail':detail,'view':(180,36,30,(0,-.07,.31),4.38),'front':(180,1,14,(0,-.17,.66),3.41),'side':(180,66,23,(0,-.2,.54),4.05),'rear':(180,148,22,(0,-.12,.44),4.10),'first':(98,47,30,(0,-.66,.72),4.48),'near':(20,40,19,(0,-.89,.30),3.99)}
for nm in A[3:]:
 if nm=='movie':
  for i in range(81):
   t=i/80;v=(1-cos(pi*t))/2
   aim=tuple((1-v)*a+v*c for a,c in zip((0,-.84,.16),hero[3]))
   frame('v%03d'%i,2.4+177.6*v,56+(hero[1]-56)*v,33+(hero[2]-33)*v, (aim[0],aim[1],aim[2]+.31*sin(pi*v)),4.12+(hero[4]-4.12)*v+.90*sin(pi*v))
 else:frame(nm,*shots[nm])

