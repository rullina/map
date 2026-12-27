"""Prepare editable inspection components from the same triangles as the Q01M bake.

Run with Blender in background via the approved slot, passing shapes.json and an output .blend.
"""
from pathlib import Path
import json
import sys

import bpy


def local(point, origin):
    x, y, z = (v-o for v, o in zip(point, origin))
    return x, -z, y


def linear(c):
    t = c/255
    return t/12.92 if t<=.04045 else ((t+.055)/1.055)**2.4


def main():
    source, destination = map(Path, sys.argv[sys.argv.index('--')+1:])
    if not bpy.app.background or destination.suffix!='.blend' or destination.exists():
        raise RuntimeError('Use a new .blend in a background slot')
    data = json.loads(source.read_bytes())
    if len(data['trees'])!=32:
        raise ValueError('Unexpected inventory')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = 1
    scene['unity_origin_xyz_m'] = data['origin']
    scene['scope'] = 'September preview only. Species, dimensions and stem positions unverified.'
    materials = {}
    for key, rgb in data['palette'].items():
        mat = bpy.data.materials.new(key)
        mat.diffuse_color = (*map(linear, rgb), 1.)
        mat.roughness = .86
        materials[key] = mat
    for tree in data['trees']:
        name = 'Q01-291268462-preview-%03d' % tree['line']
        parent = bpy.data.objects.new(name, None)
        scene.collection.objects.link(parent)
        parent.location = local(tree['base'], [0., 0., 0.])
        parent['plants_csv_line'] = tree['line']
        parent.empty_display_size = .15
        for i, (key, triangles) in enumerate(tree['parts']):
            label = 'stem' if i==0 else ('fork' if i<4 else 'spray')
            mesh = bpy.data.meshes.new(f'{name}-{i:02d}-{label}')
            points, faces, normals = {}, [], []
            for tri in triangles:
                face = []
                for v in tri:
                    point = local(v[:3], tree['base'])
                    face.append(points.setdefault(point, len(points)))
                    normals.append(local(v[3:], [0., 0., 0.]))
                faces.append(face)
            mesh.from_pydata(list(points), [], faces)
            if mesh.validate():
                raise ValueError(mesh.name)
            mesh.materials.append(materials[key])
            for p in mesh.polygons:
                p.use_smooth = True
            mesh.normals_split_custom_set(normals)
            mesh.update()
            obj = bpy.data.objects.new(mesh.name, mesh)
            scene.collection.objects.link(obj)
            obj.parent = parent
    if sum(len(m.polygons) for m in bpy.data.meshes)!=32*121:
        raise ValueError('Unexpected triangle count')
    bpy.ops.wm.save_as_mainfile(filepath=str(destination), compress=True, check_existing=False)


if __name__ == '__main__':
    main()
