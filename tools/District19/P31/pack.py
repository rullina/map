"""Run via the HQ Blender slot with asset, Model16/P31 and Base as arguments."""
import bpy, hashlib, json, struct, sys
from pathlib import Path
from mathutils import Vector

dst, original, root = map(Path,sys.argv[sys.argv.index('--')+1:])
key = 'P31-274846129'
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):
    bpy.ops.import_scene.gltf(filepath=str(p),merge_vertices=True,import_shading='NORMALS')
    return list(bpy.context.selected_objects)
def group(name,items):
    coll = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(coll)
    for item in items:
        for c in list(item.users_collection):
            c.objects.unlink(item)
        coll.objects.link(item)
    return coll
bpy.context.preferences.filepaths.save_version=0
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
scene=bpy.context.scene
vis=load(dst/(key+'.glb'))
for name in ('01 House','02 Frontage','03 Yard','04 Garden','05 Vegetation'):
    group(name,[o for o in vis if o.name[0]=='HFYGV'[int(name[1])-1]])
for ob in vis:
    ob['parent_feature']='274846129'
solid=load(dst/(key+'-solid.glb'))
for ob in solid:
    ob.name='SOLID '+ob.name
    ob.display_type='WIRE'
c=group('06 Collision',solid)
c.hide_render=c.hide_viewport=True
scene.unit_settings.system='METRIC'
scene.unit_settings.scale_length=1
scene['world_xyz']=[-1138.,36.,-288.63]
scene['epoch']='2024-09'
scene['review']='P31 conditional fit. Keep both Q01 boundary posts. No acceptance.'
bpy.ops.file.pack_all()
path=dst/(key+'.blend')
bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
bpy.ops.wm.open_mainfile(filepath=str(path))
scene=bpy.context.scene
imgs=[im for im in bpy.data.images if im.type=='IMAGE' and im.source=='FILE']
assert len(imgs)==52 and all(im.packed_file for im in imgs)
nodes=[o for o in scene.objects if o.type=='MESH']
sums=[sum(len(ob.data.polygons) for ob in nodes if ob.name.startswith('SOLID ')==k) for k in (False,True)]
assert len(nodes)==30 and sums==[78494,1916]
(dst/'packed.json').write_text(json.dumps(dict(blender=bpy.app.version_string,triangles=sums,
    sha256={f.name:sha(f) for f in [path,dst/(key+'.glb'),dst/(key+'-solid.glb')]},
    images={i.name:i.colorspace_settings.name for i in imgs}),indent=2))
# Temporary close-ups only. Add the retained post and neighboring panel using Q01M positions.
cache=root/'Assets/StreamingAssets/quarters/q01_static_details.bytes'
assert sha(cache)=='a3234c146b875af37c3f23a5a8abd1145673b4a7227a9499f2a55392341b3c98'
raw=cache.read_bytes()
_,_,n,groups=struct.unpack_from('<4siii',raw)
offset=16+n*24
for _ in range(groups):
    length=raw[offset]
    name=raw[offset+1:offset+length+1].decode()
    offset+=1+length
    rgb=raw[offset:offset+3]
    count=struct.unpack_from('<i',raw,offset+3)[0]
    offset+=7
    if name in ('metal_fence_dark','fence_steel'):
        a,b=(5546,5556) if name=='metal_fence_dark' else (1056,1062)
        verts=[]
        for i, in struct.iter_unpack('<i',raw[offset+12*a:offset+12*b]):
            x,y,z=struct.unpack_from('<fff',raw,16+i*24)
            verts.append((x-81,67.37-z,y-.374))
        mesh=bpy.data.meshes.new(name)
        mesh.from_pydata(verts,[],[(i,i+1,i+2) for i in range(0,len(verts),3)])
        ob=bpy.data.objects.new(name,mesh)
        scene.collection.objects.link(ob)
        m=bpy.data.materials.new(name)
        m.diffuse_color=tuple((v/255.)**2.2 for v in rgb)+(1.,)
        ob.data.materials.append(m)
    offset+=4*count
assert offset==len(raw)
for o in nodes:
    o.hide_render=not o.name.startswith('F01')
new=next(o for o in nodes if o.name.startswith('F01'))
old=load(original/(key+'.glb'))
for o in old:
    o.hide_render=not o.name.startswith('F01')
prev=next(o for o in old if o.name.startswith('F01'))
scene.render.engine='CYCLES'
scene.cycles.device='CPU'
scene.cycles.samples=3
scene.cycles.use_denoising=True
scene.render.threads_mode='FIXED'
scene.render.threads=2
scene.render.resolution_percentage=100
scene.render.resolution_x=620
scene.render.resolution_y=460
scene.world.use_nodes=True
scene.world.node_tree.nodes.get('Background').inputs[0].default_value=(.58,.69,.82,1)
bpy.ops.object.light_add(type='SUN',rotation=(.55,.35,-.3))
bpy.context.object.data.energy=3
bpy.ops.object.camera_add()
cam=scene.camera=bpy.context.object
cam.data.type='ORTHO'
cam.data.ortho_scale=.475
look=Vector((-6.286,-5.065,.852))
cam.location=look+Vector((.2,-1.4,.72))
cam.rotation_euler=(look-cam.location).to_track_quat('-Z','Y').to_euler()
(dst/'previews').mkdir(exist_ok=True)
for label in ('before','fitted'):
    new.hide_render=label=='before'
    prev.hide_render=label!='before'
    scene.render.filepath=str(dst/'previews'/(label+'.png'))
    bpy.ops.render.render(write_still=True)
