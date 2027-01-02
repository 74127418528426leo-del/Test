"""Blender 4.3. Each paper facet moves with a rotation and a translation. No shape keys."""
import bpy,math,json,numpy as np,sys
from mathutils import Vector,Matrix
from pathlib import Path
from math import pi,sqrt,cos,sin
p=Path(__file__).resolve().parent
data=json.loads((p/'panels.json').read_text())
arrays=np.fromfile(p/'panels.bin','<f4').reshape(-1,7)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene;sc.name=json.loads((p/'design.json').read_text())['title'];sc['master']=data['key']
sc.unit_settings.system='METRIC';sc.unit_settings.length_unit='MILLIMETERS'
sc.frame_start=1;sc.frame_end=241;sc.render.fps=24
def coll(n):
 c=bpy.data.collections.new(n);sc.collection.children.link(c);return c
groups=[coll(t)for t in ['01   Left and right pages','02   Continuous ribs','03   Hinged links','04   Dividing spires','05   Flower banks','06   Butterflies and lily pads']]
mats={}
def mat(t):
 if t in mats:return mats[t]
 m=bpy.data.materials.new(t);m.use_nodes=True;a=m.node_tree.nodes.get('Principled BSDF');a.inputs['Roughness'].default_value=.78
 a.inputs['Specular IOR Level'].default_value=.12
 if t=='Edge':a.inputs['Base Color'].default_value=(.8,.38,.09,1.)
 else:
  h=m.node_tree.nodes.new('ShaderNodeTexImage');h.location=(-510,300);h.image=bpy.data.images.load(str(p/'art'/(t+'.jpg')))
  m.node_tree.links.new(h.outputs[0],a.inputs[0])
 mats[t]=m;return m
def normal(v):return v/np.linalg.norm(v)
def span(v1,v2):
 x=normal(v1);z=normal(np.cross(x,v2));return np.column_stack([x,np.cross(z,x),z])
def trans(q,k,c,s):
 v=q[:,:3].copy();x,y,z=v.T
 if k==2:return v
 if k==1:return np.stack([(s*s-c*c)*x-2*s*c*z,y,2*s*c*x+(s*s-c*c)*z],1)
 n=math.sqrt(1+c*c)
 if k in (5,6):
  F=(x+y)/sqrt(2)
  return np.stack([(-1 if k==5 else s*s-c*c)*F-c*z/n,-78+(x-y)/sqrt(2)-c*z/n,(0 if k==5 else 2*s*c)*F+s*z/n],1)
 if k==3:
  y=y+8*q[:,5]/(n*n);z=z+np.sqrt(q[:,6]**2+64*q[:,5]**2*c*c/(n*n))
 h=(y+78)*c+z/n
 return np.stack([s*s*x-c*h,y-z*c/n,c*s*x+s*h],1)
def axes(r,kind,q,c,s):
 if kind==2:return np.eye(3)
 if kind==1:return np.array([[s*s-c*c,0,-2*s*c],[0,1,0],[2*s*c,0,s*s-c*c]])
 if kind in (5,6):
  d=-1 if kind==5 else s*s-c*c
  v=0 if kind==5 else 2*s*c
  return span(np.array([d,1,v]),np.array([-c,-c,s])if len(r)==2 else np.array([-d,1,-v]))
 if kind==3:return span(q[1]-q[0],q[2]-q[0])
 return span(np.array([s*s-c*c,1,2*s*c]) if r.startswith('R')else np.array([-1,1,0]),np.array([-c,-c,s]))
objs=[]
for tag,k,t,start,size in data['objects']:
 z=arrays[start:start+size].astype('d')
 for nr,v in enumerate([z] if k!=3 else [z[:3],z[3:]]):
  qq=trans(v,k,0,1)
  R=axes(tag,k,qq,0,1)
  loc=(qq-qq[0])@R
  m=bpy.data.meshes.new(tag);cnt=len(v);m.vertices.add(cnt);m.vertices.foreach_set('co',np.ascontiguousarray(loc*.001,'f').ravel())
  m.loops.add(cnt);m.loops.foreach_set('vertex_index',np.arange(cnt,dtype='i'))
  m.polygons.add(cnt//3);m.polygons.foreach_set('loop_start',np.arange(0,cnt,3,dtype='i'));m.update()
  m.uv_layers.new().data.foreach_set('uv',np.ascontiguousarray(v[:,3:5],'f').ravel());m.materials.append(mat(t))
  o=bpy.data.objects.new(tag+(' • II' if nr else ''),m);o['pattern']=tag
  groups[(4 if len(tag)==2 else 5)if k in (5,6)else 3 if k==3 else 0 if k in (1,2)else 2 if tag.startswith('B')else 1].objects.link(o)
  o.rotation_mode='QUATERNION';objs.append([o,tag,k,v,loc,None])
def ease(t):return .5-.5*cos(pi*min(1,max(0,t)))
maxerr=0
for frame in range(1,242):
 a=(ease((frame-8)/85)-ease((frame-148)/85))*pi/2;c,s=cos(a),sin(a)
 for details in objs:
  o,k,j,v,u,prev=details
  q=trans(v,j,c,s);R=axes(k,j,q,c,s)
  maxerr=max(maxerr,float(abs(q-q[0]-u@R.T).max()))
  if j==2 and frame>1:continue
  o.location=q[0]*.001;rot=Matrix(R.tolist()).to_quaternion()
  if prev is not None and rot.dot(prev)<0:rot.negate()
  o.rotation_quaternion=rot;details[-1]=rot
  if j!=2:
   o.keyframe_insert('rotation_quaternion',frame=frame);o.keyframe_insert('location',frame=frame)
for frame,label in [(1,'Closed'),(120,'Fully open'),(241,'Closed again')]:sc.timeline_markers.new(label,frame=frame)
print('rigid error mm',maxerr,flush=True);assert maxerr<.001
sc.frame_set(120)
sc.render.resolution_x=2400;sc.render.resolution_y=1500;sc.render.resolution_percentage=100
sc.render.engine='CYCLES';sc.cycles.samples=24;sc.cycles.use_denoising=False;sc.cycles.max_bounces=3
sc.view_settings.view_transform='Khronos PBR Neutral';sc.view_settings.exposure=-.74
sc.world=bpy.data.worlds.new('Daylight');sc.world.use_nodes=True;sc.world.node_tree.nodes['Background'].inputs[0].default_value=(.81,.88,1,1);sc.world.node_tree.nodes['Background'].inputs[1].default_value=.92
bpy.ops.mesh.primitive_plane_add(size=6,location=(0,0,-.0014));o=bpy.context.object;o.name='Table'
m=bpy.data.materials.new('Linen');m.use_nodes=True;m.node_tree.nodes['Principled BSDF'].inputs[0].default_value=(.83,.73,.60,1);o.data.materials.append(m)
for x,y,z,en,size,color in [(-.32,-.42,.54,10,.47,(1,.89,.76)),(.43,-.12,.43,4,.44,(.71,.88,1)),(-.04,.46,.54,7,.36,(1,.84,.58))]:
 bpy.ops.object.light_add(type='AREA',location=(x,y,z));o=bpy.context.object;o.data.energy=en;o.data.shape='DISK';o.data.size=size;o.data.color=color;o.rotation_euler=(Vector((0,0,.04))-o.location).to_track_quat('-Z','Y').to_euler()
def camera(k,y,h,scale,centre):
 d=Vector((sin(y)*cos(h),-cos(y)*cos(h),sin(h)))
 bpy.ops.object.camera_add(location=Vector(centre)+d*.75);o=bpy.context.object;o.name=k;o.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler()
 o.data.type='ORTHO';o.data.ortho_scale=scale;o.data.clip_start=.0001;return o
openView=camera('Open spread',.162,.52,.435,(0,0,.023))
camera('The butterfly walk',-.47,.56,.187,(.110,-.018,.024))
camera(json.loads((p/'design.json').read_text())['foreground'].title()+' at the threshold',.168,.25,.118,(0,-.047,.017))
camera('Hearts at the rear',3.78,.33,.151,(0,.032,.038))
sc.camera=camera('Book cycle',-.60,.59,.54,(0,0,.063));bpy.ops.object.select_all(action='DESELECT')
for screen in bpy.data.screens:
 for area in screen.areas:
  if area.type=='VIEW_3D':
   v=area.spaces.active;v.region_3d.view_distance=.58;v.region_3d.view_location=(0,0,.06);v.region_3d.view_perspective='CAMERA';v.clip_start=.0001;v.clip_end=12;v.overlay.show_overlays=False;v.shading.type='MATERIAL'
bpy.ops.file.pack_all();bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(p/'Card.blend'),compress=True)
print('Blender objects',len(objs),flush=True)
if 'render'in sys.argv:
 sc.camera=openView;sc.render.filepath=str(p/'Studio.png')
 bpy.ops.render.render(write_still=True)
