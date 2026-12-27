"""Bake one walk surface across the selected Tavda cells using native DEM planes."""
import argparse
from collections import Counter
import json
from pathlib import Path

import numpy as np
from PIL import Image
from shapely import constrained_delaunay_triangles, get_parts, union_all
from shapely.geometry import Polygon, box, LineString

import assemble
import district_edges

ROOT = Path(__file__).resolve().parents[1]
BASE_CELLS = tuple(json.loads((ROOT/'tools/District15/bake.json').read_bytes())['cells'])
CELLS = BASE_CELLS + ('Q32',)
TARGET = assemble.QUARTERS / 'district.json'


def source(name):
    return json.loads((ROOT / 'tools' / name).read_text(encoding='utf8'))


def native_nodes():
    nodes = {}

    def add(i, j, array):
        for row, values in enumerate(array):
            for col, code in enumerate(values):
                key = (i + col, j + row)
                if not 0 <= code <= 65535 or nodes.setdefault(key, int(code)) != code:
                    raise ValueError(f'Inconsistent native elevation at {key}')

    def codes(h):
        return np.floor((np.asarray(h) - 44) * 65535 / 70)

    add(0, 0, np.asarray(Image.open(ROOT/'tools/Q01/height_Q01.png')))
    add(-1, 12, source('Q02/native.json'))
    east = source('Q03/heights.json')['terr']
    add(east['col']-104, east['row']-163, codes(east['data']))
    add(15, 0, source('Q04/grids.json')['preview']['code'])
    add(0, -17, codes(source('Q06/source.json')['terrarium']))
    bake = source('District15/bake.json')
    add(*bake['offset'], bake['codes'])
    # Only the easternmost column extends south. Reconcile the overlap on the
    # original DEM lattice without extrapolating a rectangular southern strip.
    if 'Q32' in CELLS:
        patch = source('District20/Q32/inputs.json')['grid']
        reference = source('Q01/grid.json')
        if any(patch[key] != reference[key] for key in ('min_x', 'min_z', 'dx', 'dz', 'base_m', 'span_m')):
            raise ValueError('Q32 grid does not match Q01')
        add(patch['col0'], patch['row0'], patch['codes'])
    return nodes


def build():
    tiles = assemble.validate(CELLS)
    district_edges.check(tiles)
    footprints = [box(b.xmin, b.zmin, b.xmax, b.zmax) for b in (t['bounds'] for t in tiles.values())]
    region = union_all(footprints).simplify(0)
    nodes, g = native_nodes(), source('Q01/grid.json')
    dx, dz = g['dx'], g['dz']
    origin = next(m['origin_world'] for m in tiles['Q01']['manifest']['modules'] if m['cache']=='q01_ground.bytes')
    vertices, faces = {}, []

    # Clip only the outside of the district. Internal boundaries never split the floor.
    for i, j in sorted(nodes):
        x, z = g['min_x'] + i*dx, g['min_z'] + j*dz
        if not region.intersects(box(x,z,x+dx,z+dz)):
            continue
        a, b, c, d = (nodes[p]*70/65535 for p in ((i,j),(i+1,j),(i,j+1),(i+1,j+1)))
        for corner in [(x,z),(x+dx,z+dz)]:
            piece = Polygon([corner,(x+dx,z),(x,z+dz)]).intersection(region)
            for tri in get_parts(constrained_delaunay_triangles(piece)):
                ids = []
                for X,Z in list(tri.exterior.coords)[:3]:
                    u,v = (X-x)/dx, (Z-z)/dz
                    Y = a+(b-a)*u+(c-a)*v+max(0,u+v-1)*(a+d-b-c)
                    p = tuple(round(value-base, 6) for value,base in zip((X,Y,Z), origin))
                    ids.append(vertices.setdefault(p,len(vertices)))
                faces.append(ids[::-1] if tri.exterior.is_ccw else ids)

    points = np.asarray(list(vertices), dtype=np.float32).astype(float) + origin
    tris = points[np.asarray(faces)]
    normals = np.cross(tris[:,1]-tris[:,0], tris[:,2]-tris[:,0])
    if np.any(normals[:,1] <= 0) or abs(normals[:,1].sum()/2-region.area) > .01:
        raise ValueError('Invalid district coverage or winding')
    edges = Counter(tuple(sorted((a,b))) for t in faces for a,b in zip(t, t[1:]+t[:1]))
    for (a,b),count in edges.items():
        if count != 2 and (count != 1 or not region.boundary.covers(
                LineString(points[[a,b],::2]))):
            raise ValueError(f'Non-manifold or open edge {a}, {b}')
    exits = [[q,r[1],r[2],float(r[4]),float(r[5]),float(r[10])]
             for q,t in tiles.items() for r in t['seams'] if r[1] in tiles and q < r[1]]
    print(f'{len(tiles)} cells, {len(exits)} shared exits, {region.area:g} m2, '
          f'{len(vertices)} welded vertices, {len(faces)} upward faces, zero internal open edges')
    return dict(cells=CELLS, origin_world=origin, exits=exits, walk_vertices=list(vertices),
                walk_triangles=[index for face in faces for index in face])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check',action='store_true')
    args = parser.parse_args()
    text = json.dumps(build(), separators=(',',':'))+'\n'
    if args.check:
        if TARGET.read_text(encoding='utf8') != text:
            raise SystemExit('District is stale. Rebuild with python tools/district.py')
    else:
        TARGET.write_bytes(text.encode('utf8'))
