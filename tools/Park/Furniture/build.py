"""Build the unplaced park furniture reference with Blender 4.3+, metres Z up.

blender -b -t 2 --factory-startup --python-exit-code 1 --python tools/Park/Furniture/build.py -- NEW_DIR
"""
import math
from pathlib import Path
import random
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from park_bench import parts
from park_bin import profile, tone

rng = random.Random(20260916)


def finish(name, low, high, stretch, rough=.72, metal=0., strength=.24):
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    nodes, wire = material.node_tree.nodes, material.node_tree.links.new
    shader = nodes.get("Principled BSDF")
    shader.inputs["Roughness"].default_value = rough
    shader.inputs["Metallic"].default_value = metal
    uv = nodes.new("ShaderNodeTexCoord")
    scale = nodes.new("ShaderNodeVectorMath")
    scale.operation = 'MULTIPLY'
    scale.inputs[1].default_value = stretch
    wire(uv.outputs["Object"], scale.inputs[0])
    grain = nodes.new("ShaderNodeTexNoise")
    grain.inputs["Scale"].default_value = 3.6
    grain.inputs["Detail"].default_value = 5.5
    grain.inputs["Roughness"].default_value = .61
    grain.inputs["Distortion"].default_value = .21
    wire(scale.outputs[0],grain.inputs["Vector"])
    ramp = nodes.new("ShaderNodeValToRGB")
    for stop,color,pos in zip(ramp.color_ramp.elements,[low,high],[.22,.76]):
        stop.position,stop.color = pos, (*color,1.)
    wire(grain.outputs["Fac"],ramp.inputs[0])
    wire(ramp.outputs[0],shader.inputs["Base Color"])
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = strength
    bump.inputs["Distance"].default_value = .0035
    wire(grain.outputs["Fac"],bump.inputs["Height"])
    wire(bump.outputs["Normal"],shader.inputs["Normal"])
    for obj,xy in zip((uv,scale,grain,ramp,bump,shader),[(-1180,0),(-955,0),(-725,0),(-447,180),(-400,-164),(0,15)]):
        obj.location = xy
    return material


def box(name, centre, size, material, edge, parent):
    bpy.ops.mesh.primitive_cube_add(size=1,location=centre)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = size
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    obj.data.materials.append(material)
    bevel = obj.modifiers.new("Soft edge", 'BEVEL')
    bevel.width,bevel.segments = edge,3
    bevel.harden_normals = True
    obj.modifiers.new("Face normals","WEIGHTED_NORMAL")
    obj.parent = parent
    return obj


def vessel(parent, finishes):
    n = 72
    points,faces,slots = [],[],[]
    rings = profile()
    for i,(r,z) in enumerate(rings):
        points.extend((r*math.cos(math.tau*j/n),r*math.sin(math.tau*j/n),z) for j in range(n))
        if i:
            for j in range(n):
                a,b = (i-1)*n+j,(i-1)*n+(j+1)%n
                faces.append((a,b,b+n,a+n))
                slots.append(tone(i-1))
    for i,mat in [(0,"grey"),(len(rings)-1,"shadow")]:
        hub = len(points)
        points.append((0,0,rings[i][1]))
        for j in range(n):
            a,b = i*n+j,i*n+(j+1)%n
            faces.append((hub,a,b) if i else (hub,b,a))
            slots.append(mat)
    from collections import Counter
    edges = Counter((p,q) for f in faces for p,q in zip(f,f[1:]+f[:1]))
    assert all(v==1 and edges[q,p]==1 for (p,q),v in edges.items())
    mesh = bpy.data.meshes.new("Tapered bin")
    mesh.from_pydata(points,[],faces)
    assert not mesh.validate()
    for key in finishes:
        mesh.materials.append(finishes[key])
    for face,tag in zip(mesh.polygons,slots,strict=True):
        face.material_index = list(finishes).index(tag)
        face.use_smooth = abs(face.normal.z) < .25
    obj = bpy.data.objects.new("Bin",mesh)
    bpy.context.collection.objects.link(obj)
    obj.parent = parent
    obj.location=(1.27,.055,0.)


def group(name):
    obj = bpy.data.objects.new(name,None)
    bpy.context.collection.objects.link(obj)
    obj.empty_display_size=.15
    return obj


def prepare():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    seat,bin_group,pad = (group(n) for n in ("Bench","Bin study","Illustrative pad"))
    metal = finish("Dark coated steel",(.012,.015,.016),(.043,.043,.039),(38,38,38),.43,.57,.08)
    wood = finish("Stained boards",(.088,.025,.013),(.369,.135,.071),(1.5,24,32),.49,0,.25)
    along = finish("Arm caps",(.12,.04,.019),(.38,.14,.066),(26,1.8,26),.53,0,.24)
    for name,kind,location,size,bevel in parts():
        surface = metal if kind=="steel" else along if "armrest" in name else wood
        obj = box(name,location,size,surface,bevel,seat)
        if kind=="timber":
            # Offset grain per board while preserving every mating plane.
            delta = Vector((rng.uniform(.1,.45),0.,0.))
            for v in obj.data.vertices:
                v.co += delta
            obj.location -= delta
    for x in (-.8,.8):
        for z in (.605,.790):
            bpy.ops.mesh.primitive_cylinder_add(vertices=12,radius=.006,depth=.004,
                location=(x,.2685,z),rotation=(math.pi/2,0,0))
            bolt=bpy.context.object
            bolt.name="Recessed fixing"
            bolt.parent=seat
            bolt.data.materials.append(metal)
    vessel(bin_group,{
        "grey":finish("Slate grey",(.089,.103,.12),(.156,.174,.20),(25,25,22),.62,.18,.08),
        "shadow":finish("Interior",(.015,.018,.022),(.06,.065,.072),(25,25,25),.8),
        "rim":finish("Lip",(.112,.132,.16),(.201,.226,.26),(40,40,40),.47,.31,.06)})
    concrete = finish("Pale slabs",(.18,.19,.17),(.46,.415,.35),(10,10,10),.9,0,.37)
    soil = finish("Aggregate",(.065,.053,.037),(.339,.296,.225),(23,23,23),.95,0,.79)
    # Display pad is a separate group. Both products sit at local grade zero.
    box("Gravel bed",(.12,0,-.053),(4.5,2.65,.09),soil,.006,pad)
    for i in range(4):
        for j in range(2):
            box("Slab",(i*.50-.75,j*.50-.26,-.03),(.497,.497,.06),concrete,.003,pad)
    # Small granular relief around the pad. Keep the receptacle level.
    box("Bin bearing",(1.27,.055,-.034),(.39,.39,.068),soil,.005,pad)
    verts,faces=[],[]
    for _ in range(3200):
        x,y=rng.uniform(-2.05,2.28),rng.uniform(-1.30,1.30)
        if (abs(x)<1.013 and abs(y+.01)<.514) or (x-1.27)**2+(y-.055)**2<.039:
            continue
        z=-.009
        r=rng.uniform(.005,.017)
        start=len(verts)
        for j in range(5):
            a=math.tau*j/5
            verts.append((x+r*math.cos(a),y+r*math.sin(a)*.76,z))
        verts.append((x+.25*r,y-.14*r,z+r*rng.uniform(.43,.99)))
        faces.extend((start+j,start+(j+1)%5,start+5) for j in range(5))
        faces.append(tuple(start+j for j in reversed(range(5))))
    mesh=bpy.data.meshes.new("Pebbles")
    mesh.from_pydata(verts,[],faces)
    pebbles=bpy.data.objects.new("Pebbles",mesh)
    bpy.context.collection.objects.link(pebbles)
    pebbles.parent=pad
    mesh.materials.append(concrete)
    scene = bpy.context.scene
    scene["reference"]="https://ok.ru/crkmps/topic/158279138963561 · 5359692058217"
    scene["placement"]="Unplaced prop study. Dimensions, fixings, pad and aggregate estimated."
    scene.world=bpy.data.worlds.new("Diffuse sky")
    scene.world.use_nodes=True
    sky=scene.world.node_tree.nodes["Background"]
    sky.inputs[0].default_value=(.64,.74,.90,1)
    sky.inputs[1].default_value=.65
    bpy.ops.object.light_add(type="SUN",location=(2,-2,4))
    sun=bpy.context.object
    sun.data.energy=2.45
    sun.data.angle=.16
    sun.data.color=(1.,.903,.78)
    sun.rotation_euler=Vector((.58,.61,-1.)).to_track_quat('-Z','Y').to_euler()
    bpy.ops.object.camera_add(location=(2.28,-4.55,2.07))
    cam=bpy.context.object
    cam.rotation_euler=(Vector((.20,.04,.42))-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.lens=81
    cam.data.type='ORTHO'
    cam.data.ortho_scale=3.36
    scene.camera=cam
    scene.render.engine='CYCLES'
    scene.cycles.device='CPU'
    scene.cycles.samples=12
    scene.cycles.use_denoising=True
    scene.render.resolution_x=1344
    scene.render.resolution_y=808
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'
    scene.render.film_transparent=True
    return scene


if __name__ == "__main__":
    destination=Path(sys.argv[sys.argv.index("--")+1]).resolve()
    destination.mkdir(parents=True,exist_ok=False)
    scene=prepare()
    scene.render.filepath="//Furniture.png"
    bpy.ops.wm.save_as_mainfile(filepath=str(destination/"Furniture.blend"))
    bpy.ops.render.render(write_still=True)
