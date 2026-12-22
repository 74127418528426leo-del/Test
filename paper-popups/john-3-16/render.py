"""Render the same cut geometry as the print sheets in Blender.
Run blender -b -t 10 --python-exit-code 1 -P render.py -- 24 1500 1050 hero
"""
import bpy, math, json, sys
from pathlib import Path
from mathutils import Vector
from mathutils.geometry import tessellate_polygon
ROOT=Path(__file__).resolve().parent
M=json.loads((ROOT/'model.json').read_text())
LETTERS=json.loads((ROOT/'letters.json').read_text())
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
samples,width,height=map(int,args[:3]) if len(args)>=3 else (24,1500,1050)
shots=args[3:] or ['hero']
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
scene=bpy.context.scene
scene.render.engine='CYCLES';scene.cycles.samples=samples
scene.cycles.use_denoising=False
scene.render.resolution_x=width;scene.render.resolution_y=height;scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
scene.view_settings.view_transform='AgX'
scene.view_settings.look='AgX - Medium High Contrast'
scene.world.color=(.25,.25,.25)
scene.world.use_nodes=True
scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.72,.79,.86,1)
scene.world.node_tree.nodes['Background'].inputs[1].default_value=.36

def mat(name,col,rough=.65):
 m=bpy.data.materials.new(name);m.diffuse_color=(*col,1);m.use_nodes=True
 p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*col,1);p.inputs['Roughness'].default_value=rough
 return m
paper=mat('Unprinted ivory stock',(.77,.64,.43))
edge=mat('Cut paper edge',(.62,.45,.25))
letter_ink=mat('Embossed ruby ink',(.133,.009,.025))
def image_mat(name,path):
 if name in bpy.data.materials:return bpy.data.materials[name]
 m=mat(name,(.8,.7,.5),.72);n=m.node_tree.nodes.new('ShaderNodeTexImage')
 n.image=bpy.data.images.load(str(path),check_existing=True)
 m.node_tree.links.new(n.outputs['Color'],m.node_tree.nodes.get('Principled BSDF').inputs['Base Color'])
 return m
def mesh_obj(name,verts,faces,material,uvs=None,thick=0):
 me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.update()
 ob=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(ob)
 me.materials.append(material)
 if uvs:
  uv=me.uv_layers.new(name='Print coordinates')
  for f in me.polygons:
   for li in f.loop_indices:uv.data[li].uv=uvs[me.loops[li].vertex_index]
 if thick:
  me.materials.append(edge)
  mod=ob.modifiers.new('Paper thickness','SOLIDIFY');mod.thickness=thick;mod.offset=0
  mod.material_offset=1;mod.material_offset_rim=1
 return ob
def signed(r):return sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(r,r[1:]+r[:1]))/2
def panel_mesh(name,rings,b,bias,material,theta):
 rr=[]
 for i,r in enumerate(rings):
  r=list(r)
  if (signed(r)>0)!=(i==0):r.reverse()
  rr.append([Vector((x,h,0)) for x,h in r])
 flat=[v for r in rr for v in r]
 tris=tessellate_polygon(rr)
 verts=[point(v.x,b,v.y,theta,bias) for v in flat]
 return mesh_obj(name,verts,tris,material,[(v.x/254,v.y/140) for v in flat],.0025)
def point(x,b,h,t,bias=0):
 s=math.sin(t/2);c=math.cos(t/2);ny=-8/60*s;nz=math.sqrt(1-ny*ny)
 k=s*ny+c*nz;m=s*nz-c*ny
 return ((x-127)/100,-(b+h*k+bias*m)/100,(h*m-bias*k)/100)
def rear(x,b,h,t):
 return ((x-127)/100,(-b*math.cos(t)+h*math.sin(t))/100,(b*math.sin(t)+h*math.cos(t))/100)
def front(x,b,h=0):return ((x-127)/100,-b/100,h/100)
def quad(name,pts,ma,thick=.0025):
 return mesh_obj(name,pts,[(0,1,2,3)],ma,thick=thick)
letter_shapes={}
def embossed(k,t):
 if k not in letter_shapes:
  coords=[];faces=[]
  for glyph in LETTERS[k]:
   rr=[]
   for i,r in enumerate(glyph):
    r=list(r)
    if (signed(r)>0)!=(i==0):r.reverse()
    rr.append([Vector((x,h,0)) for x,h in r])
   flat=[v for r in rr for v in r];offset=len(coords)
   faces.extend(tuple(offset+j for j in tri) for tri in tessellate_polygon(rr))
   coords.extend((v.x,v.y) for v in flat)
  letter_shapes[k]=(coords,faces)
 coords,faces=letter_shapes[k]
 verts=[point(x,72,h,t,.29) for x,h in coords]
 mesh_obj(k+' / embossed lettering',verts,faces,letter_ink,thick=.0025)
def base_mesh(back,t):
 coords=[(0,0),(254,0),(254,184),(0,184)]
 # Base UV images have their origin at the spine.
 verts=[rear(x,b,0,t) if back else front(x,b) for x,b in coords]
 faces=[(0,1,2,3)] if back else [(3,2,1,0)]
 return mesh_obj('Rear leaf' if back else 'Front leaf',verts,faces,image_mat('Rear print' if back else 'Front print',ROOT/'art'/('base1.png' if back else 'base0.png')),[(x/254,b/184) for x,b in coords],.004)
def build(t):
 # Remove only the previous paper collection, preserving studio equipment.
 global current
 if 'current' in globals():
  for ob in current:
   me=ob.data;bpy.data.objects.remove(ob,do_unlink=True)
   if me and me.users==0:bpy.data.meshes.remove(me)
 before=set(bpy.data.objects)
 base_mesh(False,t);base_mesh(True,t)
 for k,p in M['panels'].items():
  b=p['b'];panel_mesh(k+' / cut panel',p['rings'],b,0,image_mat(k+' / printed face',ROOT/'art'/(k+'.png')),t)
  for l,r in p['feet']:
   quad(k+' / foot',[point(l,b,0,t),point(r,b,0,t),front(r,b+8),front(l,b+8)],paper)
 for k in 'EF':embossed(k,t)
 for n,a,d,l,r,h in M['links']:
  ba=M['panels'][a]['b'];bd=M['panels'][d]['b']
  quad('Link '+str(n),[point(l,ba,h,t),point(r,ba,h,t),point(r,bd,h,t),point(l,bd,h,t)],paper)
  quad('Link tab A',[point(l,ba,h-5,t,.35),point(r,ba,h-5,t,.35),point(r,ba,h,t,.35),point(l,ba,h,t,.35)],paper)
  quad('Link tab B',[point(l,bd,h,t,-.35),point(r,bd,h,t,-.35),point(r,bd,h+5,t,-.35),point(l,bd,h+5,t,-.35)],paper)
 for l,r in M['drivers']:
  quad('K drive',[rear(l,8,0,t),rear(r,8,0,t),point(r,8,60,t),point(l,8,60,t)],paper)
  quad('K rear foot',[rear(l,8,0,t),rear(r,8,0,t),rear(r,16,0,t),rear(l,16,0,t)],paper)
  quad('K top',[point(l,8,60,t,-.35),point(r,8,60,t,-.35),point(r,8,66,t,-.35),point(l,8,66,t,-.35)],paper)
 panel_mesh('C / inset',M['inlay'],40,.35, bpy.data.materials['C / printed face'],t)
 cream=mat('Lily petal ivory',(.94,.81,.51)) if 'Lily petal ivory' not in bpy.data.materials else bpy.data.materials['Lily petal ivory']
 for i,p in enumerate(M['petals']):panel_mesh('Petal '+str(i+1),[p],56,.45,cream,t)
 current=list(set(bpy.data.objects)-before)
def area(name,pos,target,power,color,size):
 d=bpy.data.lights.new(name,'AREA');d.energy=power;d.color=color;d.shape='DISK';d.size=size
 o=bpy.data.objects.new(name,d);bpy.context.collection.objects.link(o);o.location=pos;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
area('Warm key',(-3,-4,6),(0,0,0),520,(1,.83,.65),4)
area('Soft fill',(4,-1,4),(0,0,0),340,(.72,.84,1),3.5)
area('Rim',(0,4,5),(0,0,0),650,(1,.88,.69),3)
floor=mat('Warm woven studio surface',(.20,.09,.035),.83)
nt=floor.node_tree;n=nt.nodes;l=nt.links
pos=n.new('ShaderNodeNewGeometry');stretch=n.new('ShaderNodeVectorMath');stretch.operation='MULTIPLY'
stretch.inputs[1].default_value=(2,25,3);l.new(pos.outputs['Position'],stretch.inputs[0])
noise=n.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=3.5;noise.inputs['Detail'].default_value=3
l.new(stretch.outputs[0],noise.inputs['Vector'])
ramp=n.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].position=.18
ramp.color_ramp.elements[0].color=(.082,.033,.014,1)
ramp.color_ramp.elements[1].position=.82;ramp.color_ramp.elements[1].color=(.29,.145,.065,1)
l.new(noise.outputs['Fac'],ramp.inputs[0]);bs=n.get('Principled BSDF')
l.new(ramp.outputs[0],bs.inputs['Base Color'])
bump=n.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.17;bump.inputs['Distance'].default_value=.008
l.new(noise.outputs['Fac'],bump.inputs['Height']);l.new(bump.outputs[0],bs.inputs['Normal'])
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.0045));bpy.context.object.data.materials.append(floor)
camdata=bpy.data.cameras.new('Camera');cam=bpy.data.objects.new('Camera',camdata);bpy.context.collection.objects.link(cam);scene.camera=cam
camdata.type='ORTHO'
def camera(pos,target,scale):
 cam.location=pos;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler();camdata.ortho_scale=scale
configs={
 'hero':(math.pi*5/6,(.45,-5.4,2.9),(0,0,.65),4.05),
 'side':(math.pi*2/3,(5,-3,2.9),(0,0,.65),4.75),
 'rear':(math.pi*2/3,(-3.3,5.2,3.8),(0,0,.7),4.75),
 'half':(math.pi/2,(3.5,-5,3.8),(0,-.3,.4),4.7),
 'closed':(0,(2.7,-5,4.2),(0,-.85,.1),3.3)}
out=ROOT/'renders';out.mkdir(exist_ok=True)
for shot in shots:
 if shot=='movie':
  for i in range(41):
   t=math.pi*5/6*i/40
   build(t);camera((.45,-5.4,2.9),(0,0,.65),4.05)
   scene.render.filepath=str(out/('frame%03d.png'%i));bpy.ops.render.render(write_still=True)
 else:
  t,pos,target,scale=configs[shot];build(t);camera(pos,target,scale)
  scene.render.filepath=str(out/(shot+'.png'));bpy.ops.render.render(write_still=True)
