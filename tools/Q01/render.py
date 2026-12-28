"""Render four exterior views from Unity buffers. blender -b -t 2 -P tools/Q01/render.py -- OUTPUT"""
import json, math, struct, sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector

out=Path(sys.argv[sys.argv.index('--')+1]).resolve()
out.mkdir(parents=True,exist_ok=True)
root=Path(__file__).resolve().parents[2]/'Assets/StreamingAssets/quarters'
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.engine='CYCLES'
scene.cycles.samples=20
scene.cycles.use_denoising=False
scene.cycles.max_bounces=3
scene.render.image_settings.file_format='WEBP'
scene.render.image_settings.quality=91
scene.render.resolution_percentage=100
scene.world=bpy.data.worlds.new("Skylight")
scene.world.color=(.47,.60,.73)
scene.view_settings.view_transform='AgX'
scene.view_settings.look='AgX - Medium High Contrast'
scene.view_settings.exposure=.45
def xyz(v):
    x,y,z=v
    return (x+1219,-z-356,y-35)
materials={}
for spec in json.loads((root/'q01_override.json').read_text())['modules']:
    if 'floor_' in spec['cache']:continue
    with (root/spec['cache']).open('rb') as f:
        tag,rev,n,k=struct.unpack('<4siii',f.read(16))
        assert tag==b'Q01M' and rev==1
        pts=np.frombuffer(f.read(24*n),dtype='<f4').reshape(n,6)[:,:3]+spec['origin_world']
        triangles=[];slots=[];indices=[]
        for i in range(k):
            key=f.read(f.read(1)[0]).decode()
            color=tuple((c/255)**2.2 for c in f.read(3))+(1.,)
            if key not in materials:
                mat=bpy.data.materials.new(key)
                mat.diffuse_color=color
                mat.roughness=.25 if key=='glass_s1' else .78
                materials[key]=mat
            slots.append(materials[key])
            nb=struct.unpack('<i',f.read(4))[0]
            triangles.extend(np.frombuffer(f.read(nb*4),dtype='<i4').reshape(-1,3))
            indices.extend([i]*(nb//3))
        mesh=bpy.data.meshes.new(spec['cache'])
        mesh.from_pydata([xyz(p) for p in pts],[],triangles)
        for mat in slots:mesh.materials.append(mat)
        mesh.polygons.foreach_set('material_index',indices)
        scene.collection.objects.link(bpy.data.objects.new(mesh.name,mesh))
bpy.ops.object.light_add(type='SUN')
sun=bpy.context.object
sun.data.energy=3.1
sun.data.angle=math.radians(5)
sun.data.color=(1,.93,.8)
sun.rotation_euler=Vector((-.65,.5,-1)).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add()
camera=scene.camera=bpy.context.object
def render(name,pos,aim,fov):
    camera.location=xyz(pos)
    camera.rotation_euler=(Vector(xyz(aim))-camera.location).to_track_quat('-Z','Y').to_euler()
    camera.data.type='PERSP' if fov else 'ORTHO'
    camera.data.sensor_fit='VERTICAL'
    if fov:camera.data.lens=camera.data.sensor_height/(2*math.tan(math.radians(fov)/2))
    else:camera.data.ortho_scale=300
    scene.render.resolution_x=1344 if fov else 1440
    scene.render.resolution_y=814 if fov else 1440
    scene.render.filepath=str(out/(name+'.webp'))
    bpy.ops.render.render(write_still=True)
def local(x,n,h):
    return (-1266.89+.96267927*x+.27064483*n,36.549+h,-342.36+.27064483*x-.96267927*n)
render('sport',local(37,20,9),local(-3,47,0),40)
render('bird',(-1150,119,-220),(-1228,37,-361),32.8)
render('top',(-1219,400,-356),(-1219,35,-356),0)
render('park',(-1208,46,-287),(-1226,36,-321),58)
