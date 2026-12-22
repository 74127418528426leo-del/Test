"""Cycles renderer. Every animated surface uses the cutting-plan geometry."""
import bpy as b,math,json,sys,os
from math import *
from pathlib import Path
import numpy as np
from mathutils import Vector
os.chdir(Path(__file__).resolve().parent)
args=sys.argv[sys.argv.index('--')+1:]
samples,rx,ry=map(int,args[:3]); modes=args[3:]
m=json.load(open('scene.json'));L=m['length'];D=m['depth'];H=m['height']
b.ops.wm.read_factory_settings(use_empty=True);s=b.context.scene
s.render.engine='CYCLES';s.cycles.samples=samples;s.cycles.use_denoising=False
s.cycles.max_bounces=4;s.cycles.transparent_max_bounces=8
s.render.resolution_x=rx;s.render.resolution_y=ry;s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG';s.render.use_persistent_data=True
s.view_settings.view_transform='AgX'
try:s.view_settings.look='AgX - Medium High Contrast'
except:pass
s.world=b.data.worlds.new('Studio daylight');s.world.use_nodes=True
s.world.node_tree.nodes['Background'].inputs[0].default_value=(.79,.9,1,1)
s.world.node_tree.nodes['Background'].inputs[1].default_value=.35
def light(loc,size,power,col,target=(0,0,.15)):
    q=b.data.lights.new('Softbox','AREA');q.shape='DISK';q.size=size;q.energy=power;q.color=col
    o=b.data.objects.new('Softbox',q);s.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
light((-2.4,-3.4,5.2),3.0,600,(1,.89,.75))
light((2,2.6,4.8),3.6,430,(.73,.9,1))
def rgb(h):return tuple(((int(h[i:i+2],16)/255+.055)/1.055)**2.4 for i in (1,3,5))+(1,)
mats={}
def mat(k):
    if k in mats:return mats[k]
    q=b.data.materials.new(k);q.use_nodes=True;nt=q.node_tree;bs=nt.nodes.get('Principled BSDF')
    bs.inputs['Roughness'].default_value=.86;bs.inputs['Specular IOR Level'].default_value=.22
    if k.startswith('#'):bs.inputs['Base Color'].default_value=rgb(k)
    else:
        im=nt.nodes.new('ShaderNodeTexImage');im.image=b.data.images.load(str(Path('art',k+'.png').resolve()))
        if k.startswith('wall') or k in ('rail','boat'):
            g=nt.nodes.new('ShaderNodeNewGeometry');mix=nt.nodes.new('ShaderNodeMixRGB')
            nt.links.new(g.outputs['Backfacing'],mix.inputs[0]);nt.links.new(im.outputs['Color'],mix.inputs[1])
            mix.inputs[2].default_value=rgb('#f4f1e8');nt.links.new(mix.outputs[0],bs.inputs['Base Color'])
        else:nt.links.new(im.outputs['Color'],bs.inputs['Base Color'])
    mats[k]=q;return q
def make_mesh(name,faces):
    coords=[];types=[];polys=[];uv=[];indices=[];codes=[]
    for pts,key,tex in faces:
        if key not in codes:codes.append(key)
        z=len(coords);coords.extend(p[1:] for p in pts);types.extend(p[0] for p in pts)
        polys.append(tuple(range(z,z+len(pts))));uv.extend(tex);indices.append(codes.index(key))
    me=b.data.meshes.new(name);me.from_pydata([(0,0,0)]*len(coords),[],polys);me.update()
    ob=b.data.objects.new(name,me);s.collection.objects.link(ob)
    for k in codes:me.materials.append(mat(k))
    layer=me.uv_layers.new()
    layer.data.foreach_set('uv',np.array(uv,dtype='float32').ravel())
    me.polygons.foreach_set('material_index',indices)
    a=np.array(coords,dtype='float64');ty=np.array(types)
    return ob,a,ty
faces=[]
F=lambda x,y,h:(0,x,y,h)
R=lambda x,y:(1,x,y,0)
uv4=[(0,0),(1,0),(1,1),(0,1)]
def add(p,k,uv=None,rev=False):
    uv=uv or uv4
    if rev:p=p[::-1];uv=uv[::-1]
    faces.append((p,k,uv))
def flat(x,w,b,span,h,key):
    add([F(x,b,h),F(x+w,b,h),F(x+w,b+span,h),F(x,b+span,h)],key,rev=span>0)
def wall(x,w,b,h,z,key,sign=1):
    add([F(x,b,h),F(x+w,b,h),F(x+w,b,h+z),F(x,b,h+z)],key,rev=sign<0)
# Base front and rear.
add([F(0,0,0),F(L,0,0),F(L,D,0),F(0,D,0)],'water',rev=True)
add([R(0,0),R(L,0),R(L,D),R(0,D)],'rear')
for a in m['wallfaces']:
    bb=a['b'];p=a['poly']
    signed=sum(x*v-u*y for (x,y),(u,v) in zip(p,p[1:]+p[:1]))
    if signed<0:p=p[::-1]
    add([F(x,bb,h) for x,h in p],'wall'+str(bb),[(x/L,h/H) for x,h in p],rev=bb<102)
for a in m['decks']:
    p=a['poly'];h=a['h'];key='decktop' if h in (40,360) else 'deck'
    add([F(x,y,h) for x,y in p],key,[(x/L,y/204) for x,y in p],rev=True)
for a in m['galleries']+m['boats']:
    x,w,y,h,sg=a['x'],a['w'],a['b'],a['h'],a['sign'];r=y+sg*6
    flat(x,w,y,sg*6,h,'floor')
    wall(x,w,r,h,11,'boat' if a['id'].startswith('L') else 'rail',sg)
    flat(x,w,y,sg*6,h+11,'canopy')
# Drive strips join the root wall to the rear leaf.
for a in m['drives']:
    x,w=a['x'],a['w']
    # special type 2 denotes a constant-length four-bar arm, from rear to wall
    add([(1,x,2,0),(1,x+w,2,0),(2,x+w,0,0),(2,x,0,0)],'#e9e2d1')
ship=make_mesh('Printed paper and folding parts',faces);faces=[]
# End faces are separate removable pieces. Their full-open developed shapes are in the kit.
for a in m['caps']:
    pts=a['points'];key='cap'+('tier' if a['kind'].startswith('tier') else a['kind'])
    # x,b,h stored here are already in the fully open physical frame
    add([(3,x,bb,h) for x,bb,h in pts],key)
caps=make_mesh('Removable bow and stern panels',faces)
# Solidify gives the cut edges a paper thickness of 0.15 mm.
for ob in (ship[0],caps[0]):
    mod=ob.modifiers.new('Paper edge 0.15 mm','SOLIDIFY');mod.thickness=.0003;mod.offset=0
faces=[]
add([(4,-5000,-4500,-1),(4,6800,-4500,-1),(4,6800,4500,-1),(4,-5000,4500,-1)],'#a9a095')
# Separate static tabletop.
table=make_mesh('Table',faces)[0]
for v,pt in zip(table.data.vertices,[(-5000,-4500),(6800,-4500),(6800,4500),(-5000,4500)]):
    v.co=((pt[0]-L/2)/500,-(pt[1]-102)/500,-.003)
table.data.update()
def update(theta,withcaps=False):
    ob,a,ty=ship
    ss=sin(radians(theta/2));cc=cos(radians(theta/2));ny=-2/28*ss;nz=sqrt(1-ny*ny)
    kk=ss*ny+cc*nz;mm=ss*nz-cc*ny
    x=a[:,0].copy();y=a[:,1]+a[:,2]*kk;z=a[:,2]*mm
    rear=ty==1;x0=a[rear,1]
    y[rear]=x0*cos(radians(theta));z[rear]=x0*sin(radians(theta))
    arm=ty==2;x[arm]=a[arm,0];y[arm]=2+28*kk;z[arm]=28*mm
    co=np.column_stack(((x-L/2)/500,-(y-102)/500,z/500))
    ob.data.vertices.foreach_set('co',co.astype('float32').ravel());ob.data.update()
    ob,a,ty=caps
    co=np.column_stack(((a[:,0]-L/2)/500,-(a[:,1]-102)/500,a[:,2]/500))
    ob.data.vertices.foreach_set('co',co.astype('float32').ravel());ob.data.update()
    ob.hide_render=not withcaps
camdata=b.data.cameras.new('Camera');cam=b.data.objects.new('Camera',camdata);s.collection.objects.link(cam);s.camera=cam
def frame(name,theta,az,el,target,dist,cap=False):
    update(theta,cap);a=radians(az);e=radians(el)
    camdata.lens=48;cam.location=Vector(target)+Vector((cos(e)*sin(a),-cos(e)*cos(a),sin(e)))*dist
    cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler()
    Path('frames').mkdir(exist_ok=True);s.render.filepath=str(Path('frames',name+'.png').resolve())
    b.ops.render.render(write_still=True)
target=(0,0,.31)
for mode in modes:
    if mode=='hero':frame('hero',180,-19,19,target,5.8,True)
    elif mode=='bow':frame('bow',180,-49,25,(-1.05,0,.32),3.6,True)
    elif mode=='stern':frame('stern',180,53,29,(1.05,0,.33),3.6,True)
    elif mode=='top':frame('top',180,-10,65,(0,0,.31),5.8,True)
    elif mode=='half':frame('half',92,-25,24,(0,0,.5),6.1,False)
    elif mode=='uncapped':frame('uncapped',180,-19,19,target,5.8,False)
    elif mode=='reverse':frame('reverse',180,155,24,target,6.4,True)
    elif mode=='movie':
        for i in range(41):
            t=i/40;v=(1-cos(pi*t))/2
            frame('open%03d'%i,2+178*v,-38+19*v,27-8*v,(0,0,.31+.37*sin(pi*v)),6.2+1.1*sin(pi*v),False)
        for i in range(41):
            t=i/40;a=radians(-19+64*sin(pi*t))
            frame('orbit%03d'%i,180,degrees(a),19+12*sin(pi*t),target,5.8,True)

