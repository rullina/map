"""Create an editable Blender 4.3+ scene from the Park entrance TVD1 pair.

Run from the repository root. Quote paths with spaces.
blender --background --python-exit-code 1 --python tools/Park/entrance_blender.py -- Assets/StreamingAssets/Details/Park-entrance.json Park-entrance.blend
The manifest selects the sibling .bytes file and optional PNG textures under Textures/.
Bound images are packed in the .blend.
"""

import argparse
from array import array
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path
import re
from struct import Struct
import sys
from tempfile import TemporaryDirectory


HEADER = Struct("<4sIII")
VERTEX = Struct("<6f4B2f")
TRIANGLE = Struct("<3I")
COLOR_ATTRIBUTE = "TVD1 Color"


def blender_axes(x, y, z):
    return x, -z, y


def read_tvd1(manifest):
    shape = json.loads(manifest.read_text(encoding="utf-8"))
    filename = shape["file"]
    if Path(filename).name != filename or not filename.endswith(".bytes"):
        raise ValueError("Expected a sibling TVD1 .bytes file")
    raw = (manifest.parent / filename).read_bytes()
    if len(raw) < HEADER.size:
        raise ValueError("Truncated TVD1 header")
    magic, vertex_count, index_count, material_count = HEADER.unpack_from(raw)
    index_offset = HEADER.size + vertex_count * VERTEX.size
    materials = shape["materials"]
    if (magic != b"TVD1" or not 3 <= vertex_count <= 3_000_000
            or not 3 <= index_count <= 12_000_000 or not 1 <= material_count <= 1024
            or len(raw) != index_offset + index_count * 4
            or vertex_count != shape["vertices"] or index_count != 3 * shape["triangles"]
            or material_count != len(materials)):
        raise ValueError("TVD1 header, length or manifest count mismatch")
    digest = shape.get("sha256")
    if digest and sha256(raw).hexdigest() != digest:
        raise ValueError("TVD1 SHA-256 mismatch")
    counts = [info["indices"] for info in materials]
    if any(type(count) is not int or count < 3 or count % 3 for count in counts) or sum(counts) != index_count:
        raise ValueError("Invalid TVD1 material ranges")
    origin = shape.get("origin", [0, 0, 0])
    if len(origin) != 3 or not all(isfinite(value) for value in origin):
        raise ValueError("Invalid TVD1 origin")
    return shape, origin, memoryview(raw), index_offset


def split_batch(raw, start, count, vertex_count):
    indices = {}
    faces = []
    positions, normals, colors, uvs = [], [], [], []
    batch = raw[start:start + count * 4]
    for triangle in TRIANGLE.iter_unpack(batch):
        face = []
        for index in triangle:
            if index not in indices:
                if index >= vertex_count:
                    raise ValueError(f"TVD1 vertex {index} lies outside the buffer")
                offset = HEADER.size + index * VERTEX.size
                x, y, z, nx, ny, nz, r, g, b, a, u, v = VERTEX.unpack_from(raw, offset)
                if not all(isfinite(value) for value in (x, y, z, nx, ny, nz, u, v)):
                    raise ValueError(f"Non-finite TVD1 vertex {index}")
                indices[index] = len(positions)
                positions.append(blender_axes(x, y, z))
                normals.append(blender_axes(nx, ny, nz))
                colors.append((r / 255, g / 255, b / 255, a / 255))
                uvs.append((u, v))
            face.append(indices[index])
        faces.append(tuple(face))
    return positions, normals, colors, uvs, faces


def packed_image(bpy, filename, color_space, texture_dir, staging, images):
    key = filename, color_space
    if key not in images:
        if not re.fullmatch(r"[0-9a-f]{24}\.bytes", filename):
            raise ValueError(f"Expected a hashed PNG texture: {filename}")
        content = (texture_dir / filename).read_bytes()
        if not content.startswith(b"\x89PNG\r\n\x1a\n"):
            raise ValueError(f"Invalid PNG texture: {filename}")
        png = staging / Path(filename).with_suffix(".png")
        # Give Blender a PNG extension and pack the original encoded bytes.
        png.write_bytes(content)
        image = bpy.data.images.load(str(png))
        image.name = filename
        image.colorspace_settings.name = color_space
        image.pack()
        image.filepath = "//Textures/" + filename
        images[key] = image
    return images[key]


def create_material(bpy, info, texture_dir, staging, images):
    name = info["name"]
    material = bpy.data.materials.new(name)
    if material.name != name:
        raise ValueError(f"Duplicate or unsupported Blender material name: {name}")
    roughness = info["rough"]
    material.roughness = roughness
    material.use_nodes = True
    material.use_backface_culling = not info.get("both", False)
    nodes = material.node_tree.nodes
    principled = nodes.get("Principled BSDF")
    principled.inputs["Roughness"].default_value = roughness
    principled.inputs["Metallic"].default_value = info.get("metallic", 0)
    color = nodes.new("ShaderNodeVertexColor")
    color.layer_name = COLOR_ATTRIBUTE
    color.location = (-540, 300)
    links = material.node_tree.links
    base_color = color.outputs["Color"]
    if info.get("albedo"):
        albedo = nodes.new("ShaderNodeTexImage")
        albedo.image = packed_image(bpy, info["albedo"], "sRGB", texture_dir, staging, images)
        albedo.location = (-540, 100)
        tint = nodes.new("ShaderNodeMixRGB")
        tint.blend_type = "MULTIPLY"
        tint.inputs[0].default_value = 1.0
        tint.location = (-240, 260)
        links.new(base_color, tint.inputs[1])
        links.new(albedo.outputs["Color"], tint.inputs[2])
        base_color = tint.outputs["Color"]
    links.new(base_color, principled.inputs["Base Color"])
    if info.get("normal"):
        normal = nodes.new("ShaderNodeTexImage")
        normal.image = packed_image(bpy, info["normal"], "Non-Color", texture_dir, staging, images)
        normal.location = (-540, -240)
        bump = nodes.new("ShaderNodeNormalMap")
        bump.uv_map = "UVMap"
        bump.location = (-240, -160)
        links.new(normal.outputs["Color"], bump.inputs["Color"])
        links.new(bump.outputs["Normal"], principled.inputs["Normal"])
    return material


def create_mesh(bpy, collection, material, origin, batch):
    positions, normals, colors, uvs, faces = batch
    name = material.name
    mesh = bpy.data.meshes.new(name)
    # This rotation has determinant +1 and preserves the TVD1 face order.
    mesh.from_pydata(positions, [], faces, shade_flat=False)
    if mesh.validate() or len(mesh.polygons) != len(faces):
        raise ValueError(f"Invalid Blender mesh in {name}")
    mesh.normals_split_custom_set_from_vertices(normals)
    color_layer = mesh.color_attributes.new(name=COLOR_ATTRIBUTE, type="BYTE_COLOR", domain="POINT")
    for item, color in zip(color_layer.data, colors, strict=True):
        item.color_srgb = color
    uv_layer = mesh.uv_layers.new(name="UVMap")
    corner_uvs = array("f", (value for face in faces for index in face for value in uvs[index]))
    uv_layer.uv.foreach_set("vector", corner_uvs)
    mesh.materials.append(material)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = blender_axes(*origin)
    collection.objects.link(obj)


def export_blend(manifest, target):
    import bpy
    from mathutils import Vector

    shape, origin, raw, start = read_tvd1(manifest)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    scene["TVD1 source"] = shape["file"]
    scene["TVD1 origin XYZ"] = origin
    scene["Axis mapping"] = "Blender XYZ = (native X, -native Z, native Y)"
    collection = bpy.data.collections.new(manifest.stem)
    scene.collection.children.link(collection)
    texture_dir = manifest.parent / "Textures"
    images = {}
    with TemporaryDirectory(prefix="park-entrance-textures-") as staging:
        for info in shape["materials"]:
            count = info["indices"]
            batch = split_batch(raw, start, count, shape["vertices"])
            material = create_material(bpy, info, texture_dir, Path(staging), images)
            create_mesh(bpy, collection, material, origin, batch)
            start += count * 4

    bpy.context.view_layer.update()
    points = [obj.matrix_world @ Vector(corner) for obj in collection.objects for corner in obj.bound_box]
    low = [min(point[axis] for point in points) for axis in range(3)]
    high = [max(point[axis] for point in points) for axis in range(3)]
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                space = area.spaces.active
                space.shading.color_type = "VERTEX"
                space.region_3d.view_location = [(a + b) / 2 for a, b in zip(low, high)]
                space.region_3d.view_distance = max(b - a for a, b in zip(low, high)) * 1.5
    bpy.ops.wm.save_as_mainfile(filepath=str(target), compress=True)
    print(f"Park entrance Blender: {len(collection.objects)} material objects, {shape['triangles']} triangles")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("manifest", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    target = args.output.resolve()
    if target.suffix.lower() != ".blend" or target.exists() or not target.parent.is_dir():
        cli.error("Output must be a new .blend file in an existing directory")
    export_blend(args.manifest.resolve(), target)
