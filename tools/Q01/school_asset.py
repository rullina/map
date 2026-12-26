"""Blender 4.3.2. Rebuild the School No. 1 material study from the current Q01 cache.
blender -b --factory-startup --python-exit-code 1 -P tools/Q01/school_asset.py -- MAPS OUTPUT
"""
from pathlib import Path
import json, math, struct, sys

import bpy
import numpy as np
from mathutils import Vector

maps, dst = map(Path,sys.argv[sys.argv.index('--')+1:])
dst.mkdir(exist_ok=True,parents=True)
src = Path(__file__).resolve().parents[2]/'Assets/StreamingAssets/quarters'
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'
scene.render.engine = 'CYCLES'
scene.cycles.samples = 12
scene.cycles.max_bounces = 4
scene.cycles.use_denoising = True
scene.render.threads_mode = 'FIXED'
scene.render.threads = 4
scene.render.resolution_x, scene.render.resolution_y = 1344, 814
scene.render.resolution_percentage = 100
scene.view_settings.look = 'AgX - Medium High Contrast'
scene.world = bpy.data.worlds.new('Daylight')
scene.world.color = (.54,.68,.91)
scene.view_settings.exposure = .4
layers = {}
for key in ['291268462 | Exterior','Site | reference only','Study | lighting and camera']:
    layer = bpy.data.collections.new(key)
    layers[key.split(' ')[0]] = layer
    scene.collection.children.link(layer)

module = json.loads((src/'q01_override.json').read_text())['modules'][0]
assert module['cache']=='q01_g1_school1.bytes'
origin = np.array(module['origin_world'])
scene['origin_world'] = origin.tolist()
scene['axis'] = 'Blender XYZ = local east, north, up. Map XYZ = east, up, south.'
scene['review'] = 'Estimate. Check each elevation, roof, textures, trim, entrances and site against field evidence.'
pbr = {'wall_s1_white':('rough_plaster_03',1.5),'porch_concrete':('concrete_wall_007',2.16),
       'plinth_s1_grey':('concrete_wall_007',2.16)}
materials = {}


def material(key, color):
    if key in materials:
        return materials[key]
    mat = bpy.data.materials.new(key)
    materials[key] = mat
    mat.use_nodes = True
    mat.diffuse_color = color
    nodes, link = mat.node_tree.nodes, mat.node_tree.links.new
    shader = nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value = color
    shader.inputs['Roughness'].default_value = .73
    if key in ('roof_galvanized','metal_fence_dark','handle','roof_ridge','metal_pole'):
        shader.inputs['Metallic'].default_value = .62
        shader.inputs['Roughness'].default_value = .45
    if key=='glass_s1':
        shader.inputs['Roughness'].default_value = .085
        shader.inputs['Coat Weight'].default_value = .75
        shader.inputs['Coat Roughness'].default_value = .06
    if key not in pbr:
        return mat
    asset, scale = pbr[key]
    mat['credit'] = 'CC0 https://polyhaven.com/a/' + asset
    mat['repeat_m'] = scale
    def image(tag, y):
        tex = nodes.new('ShaderNodeTexImage')
        tex.location = (-1020,y)
        tex.image = bpy.data.images.load(str(maps/f'{asset}_{tag}_1k.jpg'),check_existing=True)
        if tag!='diff':
            tex.image.colorspace_settings.name='Non-Color'
        return tex.outputs[0]
    mix = nodes.new('ShaderNodeMixRGB')
    mix.location = (-600,450)
    mix.blend_type = 'MULTIPLY'
    mix.inputs[0].default_value = .55
    link(image('diff',700),mix.inputs[1])
    link(image('ao',390),mix.inputs[2])
    # Provisional painted finish retains the value variation of the scanned substrate.
    tint = nodes.new('ShaderNodeMixRGB')
    tint.location = (-370,475)
    tint.inputs[0].default_value = .72 if key=='wall_s1_white' else .48
    tint.inputs[2].default_value = color
    link(mix.outputs[0],tint.inputs[1])
    link(tint.outputs[0],shader.inputs['Base Color'])
    link(image('rough',50),shader.inputs['Roughness'])
    normal = nodes.new('ShaderNodeNormalMap')
    normal.location = (-490,-220)
    normal.inputs['Strength'].default_value = .58
    link(image('nor_gl',-290),normal.inputs['Color'])
    link(normal.outputs[0],shader.inputs['Normal'])
    return mat


def mesh_part(key, points, tris, mat, site):
    indices, local = np.unique(tris.ravel(),return_inverse=True)
    data = bpy.data.meshes.new(key)
    data.from_pydata(points[indices].tolist(),[],local.reshape(-1,3).tolist())
    data.materials.append(mat)
    data.update()
    uv = data.uv_layers.new(name='Metres')
    fac = pbr.get(key,(None,1))[1]
    for face in data.polygons:
        n = face.normal
        flat = abs(n.z)>.85
        tangent = Vector((1,0,0)) if flat else Vector((-n.y,n.x,0)).normalized()
        vertical = n.cross(tangent).normalized()
        for i in face.loop_indices:
            p = data.vertices[data.loops[i].vertex_index].co
            uv.data[i].uv = (p.dot(tangent)/fac,p.dot(vertical)/fac)
    obj = bpy.data.objects.new(key,data)
    layers['Site' if site else '291268462'].objects.link(obj)
    obj['source_material'] = key
    if key=='trim_window_white':
        mod=obj.modifiers.new('Frame depth estimate','SOLIDIFY')
        mod.thickness=.026
        bevel=obj.modifiers.new('Frame edges','BEVEL')
        bevel.width=.002
        bevel.segments=2


with (src/module['cache']).open('rb') as f:
    header,rev,n,k = struct.unpack('<4siii',f.read(16))
    assert header==b'Q01M' and rev==1
    coords = np.fromfile(f,'<f4',n*6).reshape(n,6)
    points = coords[:,[0,2,1]] * [1,-1,1]
    for _ in range(k):
        key = f.read(f.read(1)[0]).decode()
        color = tuple((c/255)**2.2 for c in f.read(3))+(1.,)
        tris = np.fromfile(f,'<u4',struct.unpack('<i',f.read(4))[0]).reshape(-1,3)
        mat = material(key,color)
        site = key.startswith(('goal','stadium','paint','court','lamp','metal_pole'))
        if key=='metal_fence_dark':
            center = points[tris].mean(axis=1)
            rail = np.linalg.norm(center[:,:2]-[-6.44,-26.14],axis=1)<6
            mesh_part('Entry handrails',points,tris[rail],mat,False)
            tris = tris[~rail]
            site = True
        mesh_part(key,points,tris,mat,site)

sun = bpy.data.objects.new('Afternoon',bpy.data.lights.new('Sun','SUN'))
layers['Study'].objects.link(sun)
sun.data.energy = 3.3
sun.data.angle = math.radians(4)
sun.data.color = (1,.91,.79)
sun.rotation_euler = Vector((-.56,.75,-1)).to_track_quat('-Z','Y').to_euler()
cam = bpy.data.objects.new('Entrance',bpy.data.cameras.new('Entrance'))
layers['Study'].objects.link(cam)
scene.camera = cam
cam.data.lens = 33
# Keep the actual district grade visible at the porch, separate from the export.
floor = json.loads((src/'district.json').read_text())
p = np.asarray(floor['walk_vertices'])+floor['origin_world']-origin
v = p[:,[0,2,1]]*[1,-1,1]
tris = np.asarray(floor['walk_triangles']).reshape(-1,3)
mesh_part('District grade',v,tris,material('Grade',(.21,.245,.155,1)),True)

# Leave small fittings in their own selectable objects until the entrance is measured.
along = Vector((.96267927,-.27064483,0))
outside = Vector((-.27064483,-.96267927,0))
door = bpy.data.objects['school_door']
bottom = min(p.co.z for p in door.data.vertices)
center = Vector((-6.44,-26.14,bottom))
def fitting(label,u,d,h,w,t,height,mat):
    bpy.ops.mesh.primitive_cube_add(size=1,location=center+along*u+outside*d+Vector((0,0,h)))
    obj = bpy.context.object
    obj.name = label
    obj.rotation_euler.z = math.atan2(along.y,along.x)
    obj.dimensions = (w,t,height)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    for layer in list(obj.users_collection):
        layer.objects.unlink(obj)
    layers['291268462'].objects.link(obj)
    obj.data.materials.append(materials[mat])
    obj['confidence'] = 'Illustrative fitting. Position and hardware unverified.'
    bevel=obj.modifiers.new('Rounded hardware','BEVEL')
    bevel.width=.003
    bevel.segments=3
fitting('Door meeting stile estimate',0,.205,1.31,.012,.012,2.62,'door_dark')
for side in [-1,1]:
    for h in [.88,1.19]:
        fitting('Handle socket estimate',side*.09,.235,h,.028,.07,.03,'handle')
    fitting('Pull estimate',side*.09,.27,1.035,.022,.024,.34,'handle')
cam.location = (-10.35,-38.62,2.58)
cam.rotation_euler = (Vector((-6.44,-26.14,3.25))-cam.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.select_all(action='DESELECT')
for obj in layers['291268462'].objects:
    obj.select_set(True)
bpy.context.view_layer.objects.active = bpy.data.objects['wall_s1_white']
bpy.ops.file.pack_all()
assert len([img for img in bpy.data.images if img.packed_file])==8
scene.render.filepath = '//Entrance.png'
bpy.ops.wm.save_as_mainfile(filepath=str(dst/'Q01-291268462.blend'),compress=True)
# Export the unmixed source albedo. Keep the nonportable paint and AO mix in Blender.
for key in pbr:
    tree = materials[key].node_tree
    albedo = next(n for n in tree.nodes if n.type=='TEX_IMAGE' and '_diff_' in n.image.name)
    tree.links.new(albedo.outputs[0],tree.nodes['Principled BSDF'].inputs['Base Color'])
bpy.ops.export_scene.gltf(filepath=str(dst/'Q01-291268462.glb'),use_selection=True,export_apply=True,export_format='GLB',export_materials='EXPORT')
bpy.ops.wm.open_mainfile(filepath=str(dst/'Q01-291268462.blend'))
scene = bpy.context.scene
scene.render.filepath = str(dst/'Entrance.png')
bpy.ops.render.render(write_still=True)
