"""Render the same surfaces used by the cut plan. Run with Blender Python."""
import bpy as b, sys, os, math
from math import *
from pathlib import Path
import numpy as np
from mathutils import Vector
os.chdir(Path(__file__).resolve().parent);sys.path.insert(0,str(Path.cwd()))
from design import *
from surfaces import *
args=sys.argv[sys.argv.index('--')+1:]
samples,rx,ry=map(int,args[:3]);modes=args[3:]
ps=make();print('plots ready',flush=True)
b.ops.wm.read_factory_settings(use_empty=True);sc=b.context.scene
sc.render.engine='CYCLES';sc.cycles.samples=samples;sc.cycles.use_denoising=False
sc.cycles.max_bounces=3;sc.render.resolution_x=rx;sc.render.resolution_y=ry;sc.render.resolution_percentage=100
sc.render.image_settings.file_format='PNG';sc.render.use_persistent_data=True
sc.view_settings.view_transform='AgX'
try:sc.view_settings.look='AgX - Medium High Contrast'
except:pass
sc.world=b.data.worlds.new('Daylight');sc.world.use_nodes=True
sc.world.node_tree.nodes['Background'].inputs[0].default_value=(.75,.87,1,1)
sc.world.node_tree.nodes['Background'].inputs[1].default_value=.38
def light(loc,size,power,col):
 q=b.data.lights.new('Softbox','AREA');q.shape='DISK';q.size=size;q.energy=power;q.color=col
 o=b.data.objects.new('Softbox',q);sc.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector((0,0,0))-o.location).to_track_quat('-Z','Y').to_euler()
light((-3,-4,6),4.5,1050,(1,.88,.72));light((3,2,5),4.0,750,(.68,.87,1))
def rgb(h):return tuple(((int(h[i:i+2],16)/255+.055)/1.055)**2.4 for i in (1,3,5))+(1,)
mats={}
def mat(k):
 if k in mats:return mats[k]
 q=b.data.materials.new(k);q.use_nodes=True;nt=q.node_tree;bs=nt.nodes.get('Principled BSDF')
 bs.inputs['Roughness'].default_value=.88;bs.inputs['Specular IOR Level'].default_value=.18
 if k=='drive':bs.inputs['Base Color'].default_value=rgb('#e0c99a')
 elif k.startswith('#'):bs.inputs['Base Color'].default_value=rgb(k)
 else:
  im=nt.nodes.new('ShaderNodeTexImage');im.image=b.data.images.load(str(Path('art',k+'.png').resolve()))
  if k.startswith('facades') or k in ('pier','rail'):
   g=nt.nodes.new('ShaderNodeNewGeometry');mix=nt.nodes.new('ShaderNodeMixRGB')
   nt.links.new(g.outputs['Backfacing'],mix.inputs[0]);nt.links.new(im.outputs['Color'],mix.inputs[1]);mix.inputs[2].default_value=rgb('#ede2c8')
   nt.links.new(mix.outputs[0],bs.inputs['Base Color'])
  else:nt.links.new(im.outputs['Color'],bs.inputs['Base Color'])
 mats[k]=q;return q
def coordinates(pts,sides,theta):
 a=np.asarray(pts,dtype=np.float64);ss,cc=sin(radians(theta/2)),cos(radians(theta/2))
 ny=-2/28*ss;nz=sqrt(1-ny*ny);k=ss*ny+cc*nz;m=ss*nz-cc*ny
 x=a[:,0];y=a[:,1]+a[:,2]*k;z=a[:,2]*m
 mask=np.asarray(sides,dtype=bool)
 yy=y[mask].copy();zz=z[mask].copy();co=cos(radians(theta));si=sin(radians(theta))
 y[mask]=yy*co+zz*si;z[mask]=yy*si-zz*co
 return np.column_stack(((x-L/2)/500,-y/500,z/500)).astype('float32')
def smallmesh(name,faces):
 co=[];si=[];pol=[];uv=[];mi=[];keys=[]
 for side,pts,key,tex in faces:
  if key not in keys:keys.append(key)
  start=len(co)
  if side=='drive':
   co.extend([p[1:] for p in pts]);si.extend([p[0] for p in pts])
  else:co.extend(pts);si.extend([side]*len(pts))
  pol.append(tuple(range(start,start+len(pts))))
  uv.extend(tex);mi.append(keys.index(key))
 me=b.data.meshes.new(name);me.from_pydata(co,[],pol);me.update()
 for k in keys:me.materials.append(mat(k))
 me.polygons.foreach_set('material_index',np.asarray(mi,dtype='int32'))
 layer=me.uv_layers.new();layer.data.foreach_set('uv',np.asarray(uv,dtype='float32').ravel())
 ob=b.data.objects.new(name,me);sc.collection.objects.link(ob)
 return ob,np.asarray(co),np.asarray(si)
main,cap=static_surfaces(ps);print('surfaces ready',len(main),len(cap),flush=True)
from fair import faces as fair_faces
cap.extend(fair_faces(ps))
# Rail and pier material names match their original artwork.
def normalize(faces):
 return [(s,p,('facades00' if k=='unused' else k),uv) for s,p,k,uv in faces]
base=smallmesh('Shore structures and bridges',normalize(main))
caps_obj=smallmesh('Removable end panels',cap);print('static mesh ready',flush=True)
# Large batches preserve every cut bay as three distinct paper surfaces.
n=sum(1 for p in ps for q in bays(p))*3
coords=np.empty((n*4,3),dtype='float32');sidearr=np.empty(n*4,dtype='int8');uvs=np.empty((n*4,2),dtype='float32')
inds=np.empty(n,dtype='int32');keys=[];ki={};i=0
for s,pts,key,uv,rev in bay_faces(ps):
 if key not in ki:ki[key]=len(keys);keys.append(key)
 if rev:pts=pts[::-1];uv=uv[::-1]
 coords[i*4:i*4+4]=pts;sidearr[i*4:i*4+4]=s;uvs[i*4:i*4+4]=uv;inds[i]=ki[key];i+=1
assert i==n;print('bays arrays ready',n,flush=True)
print('allocating bay mesh',flush=True)
me=b.data.meshes.new('Bay paper')
me.from_pydata(coords.tolist(),[],np.arange(n*4,dtype='int32').reshape((-1,4)).tolist())
me.update(calc_edges=True)
print('topology ready',flush=True)
for k in keys:me.materials.append(mat(k))
me.polygons.foreach_set('material_index',inds)
layer=me.uv_layers.new();layer.data.foreach_set('uv',uvs.ravel())
ob=b.data.objects.new('Every balcony floor, rail and canopy',me);sc.collection.objects.link(ob)
bay=(ob,coords,sidearr);print('bay mesh ready',flush=True)
del uvs,inds
# Manual bridges are located in the fully open coordinate system.
def bridge_mesh():
 faces=[]
 for q in bridges(ps):
  x,w,y,z=q['x'],q['w'],q['front'],q['z'];v=-q['rear']
  # Coordinates below are global transverse y and physical z at 180 degrees.
  faces.append((0,[(x,v,z),(x+w,v,z),(x+w,y,z),(x,y,z)],'roof-pier',[(0,0),(1,0),(1,1),(0,1)]))
  for xx in (x,x+w):
   faces.append((0,[(xx,v,z),(xx,y,z),(xx,y,z+3.4),(xx,v,z+3.4)],'cap-pier',[(0,0),(1,0),(1,.09),(0,.09)]))
 ob,aa,ss=smallmesh('Hand fitted cross-channel bridges',faces)
 # Map physical coordinates directly to Blender.
 co=np.column_stack(((aa[:,0]-L/2)/500,-aa[:,1]/500,aa[:,2]/500)).astype('float32')
 ob.data.vertices.foreach_set('co',co.ravel());ob.data.update()
 return ob
print('building bridges',flush=True);bridge=bridge_mesh();print('bridges ready',flush=True)
# Thin edges are for visualization only. Motion uses ideal zero-thickness hinges.
for o in (base[0],caps_obj[0],ob,bridge):
 mod=o.modifiers.new('Paper edge','SOLIDIFY');mod.thickness=.00024;mod.offset=0
b.ops.mesh.primitive_plane_add(size=40,location=(0,0,-.002))
b.data.objects['Plane'].data.materials.append(mat('#b8a99a'))
camdata=b.data.cameras.new('Camera');cam=b.data.objects.new('Camera',camdata);sc.collection.objects.link(cam);sc.camera=cam
def update(theta,manual):
 for obj,aa,ss in (base,caps_obj,bay):
  co=coordinates(aa,ss,theta if obj!=caps_obj[0] else 180)
  obj.data.vertices.foreach_set('co',co.ravel());obj.data.update()
 caps_obj[0].hide_render=not manual;bridge.hide_render=not manual
def frame(name,theta,az,el,dist,target,manual=False):
 update(theta,manual);a=radians(az);e=radians(el);camdata.lens=46
 cam.location=Vector(target)+Vector((cos(e)*sin(a),-cos(e)*cos(a),sin(e)))*dist
 cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler()
 Path('frames').mkdir(exist_ok=True);sc.render.filepath=str(Path('frames',name+'.png').resolve())
 b.ops.render.render(write_still=True)
for mode in modes:
 if mode=='hero':frame('hero',180,-32,43,7.1,(0,0,.11),True)
 elif mode=='north':frame('north',180,148,37,7.1,(0,0,.11),True)
 elif mode=='top':frame('top',180,-4,81,7.1,(0,0,.1),True)
 elif mode=='detail':frame('detail',180,-35,35,3.1,(-.1,-.12,.14),True)
 elif mode=='half':frame('half',90,-32,42,7.7,(0,0,.4),False)
 elif mode=='uncapped':frame('uncapped',180,-32,43,7.1,(0,0,.11),False)
 elif mode=='movie':
  for i in range(41):
   t=i/40;v=(1-cos(pi*t))/2
   frame('open%03d'%i,2+178*v,-32,43,7.1+1.0*sin(pi*v),(0,0,.11+.32*sin(pi*v)),False)
  for i in range(31):
   t=i/30
   frame('orbit%03d'%i,180,-32+212*t,43+18*sin(pi*t),7.1,(0,0,.11),True)
