import bpy as b,os,sys,math,json,time
from math import *
from mathutils import Vector
from pathlib import Path
A=sys.argv[sys.argv.index('--')+1:]
bounds,feet,off,ties,legs=json.load(open('model.json'))
b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene
s.render.engine='CYCLES'
s.cycles.samples=int(A[0]);s.cycles.use_denoising=False;s.cycles.max_bounces=3;s.cycles.diffuse_bounces=2;s.cycles.transparent_max_bounces=28
s.render.resolution_x=int(A[1]);s.render.resolution_y=int(A[2]);s.render.resolution_percentage=100
s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
s.render.image_settings.file_format='PNG';s.render.image_settings.compression=12;s.render.use_persistent_data=True
s.world=b.data.worlds.new('Softbox');s.world.use_nodes=True
s.world.node_tree.nodes['Background'].inputs[0].default_value=(1,.965,.93,1);s.world.node_tree.nodes['Background'].inputs[1].default_value=.58
def light(x,y,z,w,p,c):
 ob=b.data.lights.new('Soft','AREA');ob.energy=p;ob.shape='DISK';ob.size=w;ob.color=c
 k=b.data.objects.new('Soft',ob);s.collection.objects.link(k);k.location=(x,y,z);k.rotation_euler=(Vector((0,0,.44))-k.location).to_track_quat('-Z','Y').to_euler()
light(-2.8,-3.4,4.4,1.82,340,(1,.89,.77));light(2.2,1.7,3.1,2.3,120,(1,.97,.95))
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
  link(g.outputs['Backfacing'],mx.inputs[0]);link(im.outputs[0],mx.inputs[1]);mx.inputs[2].default_value=rgb('#fff7e8')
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
   if key[:1] in feet and key[1:].isdigit():V=1-V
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
 aa=radians(op/2);sa=sin(aa);ca=cos(aa);ny=-12/45*sa;zn=sqrt(1-ny**2)
 flat('front',0,254,0,184,0,'front',True)
 quad('back',[(0,0,0),(254,0,0),(254,-184*sa,184*ca),(0,-184*sa,184*ca)],'back')
 for k in feet:
  x,_,w,h=bounds[k];wall(k,x,w,off[k],0,h,k)
  for j,(a,d) in enumerate(feet[k]):flat(k+str(j),a,d-a,off[k],8,.08,k+str(j),True)
 wall('pendant',48,22,38,68,36,'J',-.12)
 for i,(a,d,k) in enumerate(legs):
  qp=[(a,-12*sa,12*ca),(d,-12*sa,12*ca),pos(d,12,45),pos(a,12,45)]
  quad('leg'+str(i),qp,'#a36644')
  quad('legfoot'+str(i),[(x,-u*sa,u*ca+.06) for x,u in [(a,12),(d,12),(d,20),(a,20)]],'#daece4')
 for n,k,f,a,d,h,l in ties:
  flat('strap'+n,a,d-a,off[k],l,h,('twig' if int(n)>7 else ['#975339','#557762','#557762','#996243','#3f6945','#487357','deck'][int(n)-1]),True)
  tall=5 if n in ('5','6','7') else 7
  wall('tab'+n,a,d-a,off[k],h-tall,tall,'#fff7e8',.055)
 # Folded relief on the outer face of the front crown
 places=[(11,78,29),(14,95,24),(23,103,23),(35,107,-6),(48,102,-27),(68,101,23),(79,108,20),(94,102,-21),(102,94,-37),(105,79,-31),(96,66,-19),(86,58,-15),(26,62,26),(35,55,13),(50,49,12),(69,51,-21),(20,87,-35),(25,72,8),(98,77,18),(92,91,16),(57,97,-14)]
 for i,(x,z,an) in enumerate(places):
  a=radians(an)
  for side in [-1,1]:
   bta=radians(36 if i%2==0 else 42)*sa if (side>0)==(i%3!=0) else 0.
   def pet(u,v):
    u,v=u*.86,v*.86
    dx=cos(bta)*u
    return pos(x+dx*cos(a)-v*sin(a),38,z+dx*sin(a)+v*cos(a),abs(u)*sin(bta)+(.17+i*.019)*sa)
   a1=-7.5 if side<0 else 0
   quad('petal'+str(i)+('l' if side<0 else 'r'),[pet(a1,0),pet(a1+7.5,0),pet(a1+7.5,16),pet(a1,16)],'leaf'+str((i*3)%4))
 quad('table',[(-3000,3000,-.49),(3254,3000,-.49),(3254,-3000,-.49),(-3000,-3000,-.49)],'#d1b698')
def frame(name,op=180,az=-13,el=23,target=(0,-.22,.53),length=4.20):
 model(op);a=radians(az);e=radians(el)
 camera.lens=57;cam.location=Vector(target)+Vector((cos(e)*sin(a),-cos(e)*cos(a),sin(e)))*length*camera.lens/36
 cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler()
 s.render.filepath=os.path.abspath('out/'+name+'.png');b.ops.render.render(write_still=True)
floorcam=True
shots={'hero':(180,-16,19,(-.012,-.19,.54),3.13),'tree':(180,-21,18,(-.67,-.03,.72),2.17),'bridge':(180,26,34,(0,-.49,.26),1.68),'house':(180,24,18,(.78,-.28,.46),1.95),'over':(180,-24,40,(0,-.18,.20),5.60),'mechanics':(150,139,24,(0,0,.64),4.53),'side':(180,-62,27,(-.09,-.02,.54),4.9)}
shots.update({'reveal':(114,-47,34,(0,-.54,.64),4.9),'rear':(180,150,19,(0,0,.49),3.95),'display':(180,-18,21,(0,-.21,.31),4.65),'frontview':(180,-3,15,(0,-.22,.53),3.28)})
for nm in A[3:]:
 if nm=='movie':
  for i in range(84):
   t=i/83
   v=(1-cos(pi*t))/2
   frame('v%03d'%i,3+177*v,-49+31*t,36-16*t,(0,-.88+.75*v,.08+.58*sin(pi*v*.79)),4.72-1.22*v)
 else:frame(nm,*shots[nm])
