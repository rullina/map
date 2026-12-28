"""Blender 4.3 background script. Pass the review JSON and output .blend after --."""
from pathlib import Path
import sys,json
import bpy

source,target=map(Path,sys.argv[sys.argv.index('--')+1:])
data=json.loads(source.read_text(encoding='utf8'))
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.unit_settings.system='METRIC'
scene.unit_settings.scale_length=1
scene['Unity origin X Y Z']=[-1308,35,-247]
scene['Mapping']='Unity = (Blender X - 1308, Blender Z + 35, 0 - Blender Y - 247)'
scene['Review']='Q01.13. Yard observations and provisional massing. See docs/Q01/YARDS.md.'
mats={}
def linear(x):
    x/=255
    return x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4

collections={}
for entry in data['reviews']:
    key=str(entry['owner'])
    if key not in collections:
        group=bpy.data.collections.new(key)
        scene.collection.children.link(group)
        collections[key]=group
    group=collections[key]
    name=entry['name']
    mesh=bpy.data.meshes.new(name)
    vertices={}
    faces=[]
    indices=[]
    for j,(mat,triangles) in enumerate(entry['mesh'].items()):
        if mat not in mats:
            m=bpy.data.materials.new(mat)
            m.diffuse_color=tuple(linear(x) for x in bytes.fromhex(data['colors'][mat]))+(1.,)
            mats[mat]=m
        mesh.materials.append(mats[mat])
        for tri in triangles:
            ids=[vertices.setdefault((x+1308,-z-247,y-35),len(vertices)) for x,y,z in tri]
            if len(set(ids))==3:
                faces.append(ids)
                indices.append(j)
    origin=tuple((min(x)+max(x))*.5 for x in zip(*vertices))
    mesh.from_pydata([tuple(x-y for x,y in zip(v,origin)) for v in vertices],[],faces)
    mesh.polygons.foreach_set('material_index',indices)
    mesh.update()
    assert not mesh.validate(),name
    obj=bpy.data.objects.new(name,mesh)
    obj.location=origin
    obj['Feature ID']=key
    obj['Evidence class']=entry['kind']
    obj['Visual acceptance']=False
    group.objects.link(obj)
    if entry['kind']!='proxy':
        group.name=name.split('_')[0]+' · '+key
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        space=area.spaces.active
        space.shading.color_type='MATERIAL'
        space.region_3d.view_distance=92
        space.region_3d.view_perspective='ORTHO'
        space.overlay.show_floor=False
assert len(collections)==10
bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
bpy.ops.wm.open_mainfile(filepath=str(target))
assert len(bpy.data.objects)==len(data['reviews'])
assert all(not obj.data.validate() for obj in bpy.data.objects)
print('YARD_REOPEN',len(bpy.data.collections),len(bpy.data.objects),sum(len(o.data.polygons) for o in bpy.data.objects))
