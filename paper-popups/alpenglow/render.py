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

 for i,(a,d,k) in enumerate(legs):
  qp=[(a,-12*sa,12*ca),(d,-12*sa,12*ca),pos(d,12,45),pos(a,12,45)]
  quad('leg'+str(i),qp,'#2e4658')
  quad('legfoot'+str(i),[(x,-u*sa,u*ca+.06) for x,u in [(a,12),(d,12),(d,20),(a,20)]],'#daece4')
 for n,k,f,a,d,h,l,skin in ties:
  flat('strap'+n,a,d-a,off[k],l,h,skin,True)
  wall('tab'+n,a,d-a,off[k],h-6,6,'#fff7e8',.042)
 quad('table',[(-3000,3000,-.49),(3254,3000,-.49),(3254,-3000,-.49),(-3000,-3000,-.49)],'#41445d')
def frame(name,op=180,az=-13,el=23,target=(0,-.22,.53),length=4.20):
 model(op);a=radians(az);e=radians(el)
 camera.lens=57;cam.location=Vector(target)+Vector((cos(e)*sin(a),-cos(e)*cos(a),sin(e)))*length*camera.lens/36
 cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler()
 s.render.filepath=os.path.abspath('out/'+name+'.png');b.ops.render.render(write_still=True)
floorcam=True
shots={
 'hero':(180,16,20,(.00,-.30,.64),3.47),
 'full':(180,-15,24,(0,-.22,.4),4.68),
 'dashboard':(180,37,35,(.50,-.68,.38),1.85),
 'wheel':(180,-25,15,(-.46,-.82,.27),1.56),
 'bay':(180,-5,14,(.08,.06,.95),2.15),
 'leg':(180,151,20,(0,0,.52),4.34),
 'side':(180,61,32,(0,-.38,.58),4.17),
 'first':(104,48,37,(0,-.61,.62),5.35),
 'front':(180,-1,13,(0,-.15,.62),3.54)}
for nm in A[3:]:
 if nm=='movie':
  for i in range(97):
   t=i/96; u=min(t/.76,1.);v=(1-cos(pi*u))/2
   frame('v%03d'%i,3+177*v,43-68*(1-cos(pi*t))*.5,41-22*v+5*sin(t*pi),(0,-.88+.56*v,.05+.644*sin(pi*v*.71)),4.94-1.36*v)
 else:frame(nm,*shots[nm])
