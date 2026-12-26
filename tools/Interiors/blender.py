"""Blender 4.3.2 background export. Each evidence view occupies its own metric scene."""
import bpy, bmesh, json, math, sys, hashlib
from mathutils import Vector
from pathlib import Path

root=Path(__file__).resolve().parents[2]
out=Path(sys.argv[sys.argv.index('--')+1]).resolve()
out.mkdir(exist_ok=True,parents=True)
views=json.loads((root/'Assets/StreamingAssets/interiors.json').read_text(encoding='utf8'))['views']
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.read_factory_settings(use_empty=True)
materials={}
def linear(c):
    x=int(c,16)/255
    return x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4

def material(p):
    color=p['color']
    finish=p['finish']
    key=finish+' '+color
    if key in materials:return materials[key]
    mat=bpy.data.materials.new(key)
    mat.use_nodes=True
    node=mat.node_tree.nodes.get("Principled BSDF")
    rgb=tuple(linear(color[k:k+2]) for k in (1,3,5))+(1,)
    mat.diffuse_color=rgb
    node.inputs['Base Color'].default_value=rgb
    node.inputs['Roughness'].default_value={'metal':.30,'glass':.18,'cloth':.93,'wood':.51}.get(finish,.69)
    node.inputs['Metallic'].default_value=.6 if finish=='metal' else 0
    if finish=='clear':
        mat.surface_render_method='BLENDED'
        mat.diffuse_color=rgb[:3]+(.16,)
        node.inputs['Alpha'].default_value=.16
        node.inputs['Roughness'].default_value=.15
    if finish=='light':
        node.inputs['Emission Color'].default_value=rgb
        node.inputs['Emission Strength'].default_value=.75
    if finish in ('wood','matte','cloth'):
        nodes=mat.node_tree.nodes
        link=mat.node_tree.links.new
        uv=nodes.new('ShaderNodeTexCoord');uv.location=(-990,-270)
        scale=nodes.new('ShaderNodeVectorMath');scale.operation='MULTIPLY';scale.location=(-790,-270)
        scale.inputs[1].default_value=(4,80,1) if finish=='wood' else ((310,310,1) if finish=='cloth' else (150,150,1))
        noise=nodes.new('ShaderNodeTexNoise');noise.location=(-565,-270)
        noise.inputs['Scale'].default_value=1
        bump=nodes.new('ShaderNodeBump');bump.location=(-340,-270)
        bump.inputs['Strength'].default_value=.24
        bump.inputs['Distance'].default_value=.0006 if finish=='cloth' else .00025
        link(uv.outputs['UV'],scale.inputs[0]);link(scale.outputs[0],noise.inputs[0])
        link(noise.outputs['Fac'],bump.inputs['Height']);link(bump.outputs[0],node.inputs['Normal'])
    materials[key]=mat
    return mat

meshes={}
def mesh(p):
    w,d,h=[p['size'][k] for k in 'xzy']
    mat=material(p)
    key=(p['shape'],w,d,h,mat.name)
    if key in meshes:return meshes[key]
    m=bpy.data.meshes.new(p['label'][:50])
    bm=bmesh.new()
    if p['shape']=='box': bmesh.ops.create_cube(bm,size=1)
    else:bmesh.ops.create_cone(bm,cap_ends=True,segments=24,radius1=.5,radius2=.5,depth=1)
    bmesh.ops.scale(bm,vec=(w,d,h),verts=list(bm.verts))
    bm.normal_update()
    uv=bm.loops.layers.uv.new('Metres')
    for f in bm.faces:
        axis=max(range(3),key=lambda j:abs(f.normal[j]))
        for l in f.loops:
            l[uv].uv=tuple(v for j,v in enumerate(l.vert.co) if j!=axis)
    bm.to_mesh(m);bm.free()
    m.materials.append(mat);meshes[key]=m
    return m

def xyz(v):return v['x'],v['z'],v['y']
def create(i,v,exporting=True):
    global materials,meshes
    name=v['id']
    scene=bpy.context.scene if i==0 else bpy.data.scenes.new(name)
    scene.name=name
    scene.unit_settings.system='METRIC'
    scene.unit_settings.scale_length=1
    if exporting:bpy.context.window.scene=scene
    scene['venue']=v['venue']
    scene['view']=v['room']
    scene['status']='Partial visual study. Scale, placement and unseen surfaces unverified.'
    scene.render.resolution_x=1440;scene.render.resolution_y=900
    scene.world=bpy.data.worlds.new('Inspection daylight')
    scene.world.color=(.64,.68,.72)
    for j,p in enumerate(v['parts']):
        obj=bpy.data.objects.new(f'{j+1:04d} {p["label"]}'[:60],mesh(p))
        scene.collection.objects.link(obj)
        if not exporting and p['finish']=='clear':obj.display_type='WIRE'
        obj.location=xyz(p['center'])
        obj.rotation_euler.z=-math.radians(p['yaw'])
        obj['study_part']=p['label']
        width=min(.007,min(xyz(p['size']))*.12)
        if width>=.0006:
            b=obj.modifiers.new('Edge highlight','BEVEL')
            b.width=width;b.segments=2;b.harden_normals=True
    cam=bpy.data.objects.new('Reference pose',bpy.data.cameras.new(name))
    scene.collection.objects.link(cam);scene.camera=cam
    cam.location=xyz(v['eye']);cam.data.clip_start=.018
    cam.rotation_euler=(math.pi/2-math.radians(v['pitch']),0,-math.radians(v['yaw']))
    cam.data.sensor_fit='VERTICAL';cam.data.angle=math.radians(v['fov'])
    lamp=bpy.data.lights.new('Inspection fill','POINT');lamp.energy=250;lamp.shadow_soft_size=1.0
    light=bpy.data.objects.new('Inspection fill',lamp);scene.collection.objects.link(light)
    light.location=cam.location+Vector((0,0,.45))
    if exporting:bpy.context.view_layer.update()
    scene.view_settings.view_transform='AgX'
    return scene

# Limit exporter traversal cost. Reuse verified, unchanged frames on interrupted runs.
cache=out/'.exports.json'
signatures=json.loads(cache.read_text()) if cache.exists() else {}
version=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    meshes.clear()
    materials.clear()
count=0
for v in views:
    name=v['id']
    path=out/(name+'.glb')
    sig=hashlib.sha256((version+json.dumps(v,sort_keys=True)).encode()).hexdigest()
    if path.exists() and signatures.get(name)==[sig,digest(path)]:continue
    if count%6==0:clear()
    create(count%6,v)
    count+=1
    bpy.ops.export_scene.gltf(filepath=str(out/(name+'.glb')),export_format='GLB',
        use_active_scene=True,export_apply=True,export_lights=False,export_cameras=True,export_extras=True)
    signatures[name]=[sig,digest(path)]
    cache.write_text(json.dumps(signatures))
    print('Exported',name,len(v['parts']),flush=True)
clear()
for i,v in enumerate(views):
    sc=create(i,v,False)
    sc.use_fake_user=True
    assert len(sc.objects)==len(v['parts'])+2 and sc.camera
    if i%10==0:print('Combined',i,flush=True)
bpy.context.window.scene=bpy.data.scenes[views[0]['id']]
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        area.spaces.active.region_3d.view_perspective='CAMERA'
        area.spaces.active.shading.color_type='MATERIAL'
        area.spaces.active.overlay.show_overlays=False
bpy.ops.wm.save_as_mainfile(filepath=str(out/'Tavda interiors.blend'),compress=True)
with bpy.data.libraries.load(str(out/'Tavda interiors.blend'),link=False) as (catalogue,unused):
    assert set(catalogue.scenes)=={v['id'] for v in views}
    assert len(catalogue.objects)==sum(len(v['parts'])+2 for v in views)
print('Saved scenes',len(views),flush=True)
