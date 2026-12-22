import bpy as b,os,sys,math,json,time
from math import *
from mathutils import Vector
from pathlib import Path
A=sys.argv[sys.argv.index('--')+1:]
data=json.load(open('model.json'))
floorcam=True
b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene
s.render.engine='CYCLES'
s.cycles.samples=int(A[0]);s.cycles.use_denoising=False;s.cycles.max_bounces=3;s.cycles.diffuse_bounces=2;s.cycles.transparent_max_bounces=80
s.render.resolution_x=int(A[1]);s.render.resolution_y=int(A[2]);s.render.resolution_percentage=100
s.view_settings.view_transform='Standard';s.view_settings.look='None'
s.render.image_settings.file_format='PNG';s.render.image_settings.compression=12;s.render.use_persistent_data=True
s.world=b.data.worlds.new('Softbox');s.world.use_nodes=True
s.world.node_tree.nodes['Background'].inputs[0].default_value=(1,.965,.93,1);s.world.node_tree.nodes['Background'].inputs[1].default_value=.76
def light(x,y,z,w,p,c):
 ob=b.data.lights.new('Soft','AREA');ob.energy=p;ob.shape='DISK';ob.size=w;ob.color=c
 k=b.data.objects.new('Soft',ob);s.collection.objects.link(k);k.location=(x,y,z);k.rotation_euler=(Vector((0,0,.44))-k.location).to_track_quat('-Z','Y').to_euler()
light(-2.8,-3.4,4.4,2.2,236,(1,.89,.77));light(2.2,1.7,3.1,2.3,122,(1,.97,.95))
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
  im=node('ShaderNodeTexImage');im.image=b.data.images.load(str(Path('plates/'+code+'.png').resolve()));im.extension='CLIP'
  g=node('ShaderNodeNewGeometry');mx=node('ShaderNodeMixRGB')
  link(g.outputs['Backfacing'],mx.inputs[0]);link(im.outputs[0],mx.inputs[1]);mx.inputs[2].default_value=rgb('#fffbf5')
  link(mx.outputs[0],p.inputs[0]);link(im.outputs[1],p.inputs['Alpha'])
 mats[code]=m;return m

atlas=json.load(open('plates/map.json'))
poses=[];uvs=[];polys=[];codes=[];indices=[]
W=data['width'];D=data['depth'];panels=data['panels']
def quad(pts,key,rv=False,mirror=False,flip=False):
    if key.startswith('#'):code=key;u0=v0=0;u1=v1=1
    else:
        n,x,y,w,h=atlas['parts'][key]
        code='p'+str(n);u0=x/atlas['W'];u1=(x+w)/atlas['W'];v0=y/atlas['H'];v1=(y+h)/atlas['H']
    if mirror:u0,u1=u1,u0
    if flip:v0,v1=v1,v0
    if code not in codes:codes.append(code)
    i=len(poses);poses.extend(pts);indices.append(codes.index(code))
    polys.append([i+3,i+2,i+1,i] if rv else [i,i+1,i+2,i+3])
    uvs.extend([(u0,v0),(u1,v0),(u1,v1),(u0,v1)])
def front(x,b,h=0,d=0):return (0,x,b,h,d)
def rear(x,b,d=0):return (1,x,b,0,d)
def panel(x,w,b,y,h,k,d=0):
    quad([front(a,b,z,d) for a,z in [(x,y),(x+w,y),(x+w,y+h),(x,y+h)]],k)
def flat(x,w,b,l,h,k,d=0,fl=False):
    quad([front(a,z,h,d) for a,z in [(x,b),(x+w,b),(x+w,b+l),(x,b+l)]],k,k=='front' or k.startswith('#'),k!='front',fl)
flat(0,W,0,D,0,'front',fl=True)
quad([rear(0,0),rear(W,0),rear(W,D),rear(0,D)],'back')
for k,p in panels.items():
    panel(p['x'],p['w'],p['b'],0,p['h'],k)
    for l,r in p['feet']:flat(p['x']+l,r-l,p['b'],data['foot'],.06,'#F0C987')
a=data['arm'];d=data['d']
for leg in data['legs']:
    x,w=leg['x'],leg['w']
    quad([rear(x,d),rear(x+w,d),front(x+w,d,a),front(x,d,a)],'leg',True)
    quad([rear(t,b,.05) for t,b in [(x,d),(x+w,d),(x+w,d+6),(x,d+6)]],'#F0C987')
    panel(x,w,d,a,data['top'],'#9ED6DD',-.065)
for l in data['links']:
    x,w,y,h=l['x'],l['w'],panels[l['src']]['b'],l['h'];tab=data['tab']
    key=f"{l['skin']}-{w}-{l['l']}"
    flat(x,w,y,l['l'],h,key)
    panel(x,w,y,h-tab,tab,'#FFF8E9',.075)
    panel(x,w,y+l['l'],h,tab,'#A9DEE4',-.075)
quad([(2,x,u,-.38,0) for x,u in [(-9000,8000),(9000,8000),(9000,-8000),(-9000,-8000)]],'#928785')
mesh=b.data.meshes.new('Fold')
mesh.from_pydata([(0,0,0)]*len(poses),[],polys)
ob=b.data.objects.new('Meridian',mesh);s.collection.objects.link(ob)
for name in codes:mesh.materials.append(mat(name))
uv=mesh.uv_layers.new()
for l in mesh.loops:uv.data[l.index].uv=uvs[l.vertex_index]
mesh.polygons.foreach_set('material_index',indices)
mesh.update()
def model(op):
    sa=sin(radians(op/2));ca=cos(radians(op/2));ny=-d/a*sa;nz=sqrt(1-ny**2)
    coords=[]
    for t,x,u,h,f in poses:
        if t==0:Y=u*sa+h*ny+f*nz;Z=u*ca+h*nz-f*ny
        if t==1:Y=-u*sa+f*ca;Z=u*ca+f*sa
        if t==2:coords.extend(((x-W/2)/300,-u/300,h/300));continue
        coords.extend(((x-W/2)/300,-(sa*Y+ca*Z)/300,(sa*Z-ca*Y)/300))
    mesh.vertices.foreach_set('co',coords);mesh.update()
def frame(name,op,az,el,target,length):
    model(op);ang=radians(az);e=radians(el)
    camera.lens=69;cam.location=Vector(target)+Vector((cos(e)*sin(ang),-cos(e)*cos(ang),sin(e)))*length*camera.lens/36
    cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler()
    s.render.filepath=os.path.abspath('out/'+name+'.png');b.ops.render.render(write_still=True)
hero=(180,17,18,(0,-.38,.36),3.92)
shots={'hero':hero,'clock':(180,-12,12,(0,-.13,.505),1.32),'port':(180,28,14,(.005,-.776,.287),1.53),
 'all':(180,25,31,(0,-.014,.24),4.68),'rear':(180,153,24,(0,0,.26),4.14),'sky':(180,-37,54,(0,-.32,.32),4.56),
 'first':(98,48,33,(0,-.57,.63),4.52),'near':(25,51,20,(0,-.75,.26),3.79),
 'side':(180,75,21,(0,-.38,.365),3.25),'canal':(180,-28,16,(-.98,-.61,.22),1.25)}
for view in A[3:]:
    if view=='movie':
        for i in range(101):
            t=i/100;v=(1-cos(pi*t))/2
            aim=tuple((1-v)*x+v*y for x,y in zip((0,-.71,.065),hero[3]))
            frame('m%03d'%i,2+178*v,54+(hero[1]-54)*v,34+(hero[2]-34)*v,(aim[0],aim[1],aim[2]+.495*sin(pi*v)),4.23-.21*v+1.16*sin(pi*v))
    else:frame(view,*shots[view])
