"""Rebuild the Q16 and Q17 surfaces from the frozen plan and the district DEM, without imagery or a GIS server."""
import argparse
from collections import defaultdict
from hashlib import sha256
import json
import math
from pathlib import Path
import struct
import sys

import numpy as np
import shapely as geo
from shapely import LineString, Point, Polygon, box
from shapely.ops import substring

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import district

ROOT = HERE.parents[1]
TILES = ROOT / 'Assets/StreamingAssets/quarters'
PLAN = json.loads((HERE / 'plan.json').read_bytes())
BOUNDS = {'Q16': box(-769, -806, -469, -506), 'Q17': box(-769, -1106, -469, -806)}
ORIGINS = {'Q16': [-619, 24, -656], 'Q17': [-619, 16, -956]}
PALETTE = dict(r.split() for r in (HERE.parent / 'Q01/palette.txt').read_text().splitlines() if r.strip())
PALETTE['paint_center_white'] = PALETTE['paint_crossing']
PALETTE['q04_compacted'] = 'ac9b83'
BASE_SHA = {
    'Q16': 'a21ededeed595f9ee43cecde992a74f658b3fb630784f01a1e81878c9326acf6',
    'Q17': '5043a91473f23959e18a6462fcde3395c0d222b1789bb09f8b4bf6a243aac284'
}
GRID = district.source('Q01/grid.json')
GX, GZ, DX, DZ = (GRID[k] for k in ('min_x', 'min_z', 'dx', 'dz'))
NODES = district.native_nodes()


def height(x, z, tile=None):
    u, v = (x-GX)/DX, (z-GZ)/DZ
    # Reproduce the legacy Q16 interpolation in tile pixel coordinates.
    if tile == 'Q16':
        u, v = (u + 104) - 104, (v + 163) - 163
    i, j = math.floor(u), math.floor(v)
    u, v = u-i, v-j
    a, b, c, d = (NODES[p]*70/65535 for p in ((i,j), (i+1,j), (i,j+1), (i+1,j+1)))
    return a + u*(b-a) + v*(c-a) + max(0, u+v-1)*(a+d-b-c)


def native(window):
    x0, z0, x1, z1 = window.bounds
    for i in range(math.floor((x0-GX)/DX), math.ceil((x1-GX)/DX)):
        for j in range(math.floor((z0-GZ)/DZ), math.ceil((z1-GZ)/DZ)):
            a, b, c, d = [(GX+(i+u)*DX, GZ+(j+v)*DZ) for u, v in [(0,0), (1,0), (0,1), (1,1)]]
            yield Polygon([a, b, c])
            yield Polygon([b, c, d])


def strip(line, width):
    return line.buffer(width/2, cap_style='flat', join_style='mitre')


def south():
    # Q16 uses joined carriageways and removes existing building corners before clipping.
    window = BOUNDS['Q16']
    buildings = {w['id']: Polygon(w['xz']) for w in PLAN['Q16'] if w['kind'] == 'building'}
    roads = {w['id']: w for w in PLAN['Q16'] if w['kind'] != 'building'}
    corners = geo.union_all([buildings[k] for k in (128848227, 128848228, 274900719)])
    layers = defaultdict(list)
    for key, way in roads.items():
        if key in (172869995, 172869996):
            continue
        line = LineString(way['xz'])
        if key == 129297456:
            line = geo.line_merge(geo.union_all([LineString(roads[k]['xz'])
                                                  for k in (129297456, 172869995, 172869996)]))
        layers[way['material']].append(strip(line, way['width']) - corners)
    rough = [shape for k, pieces in layers.items() if k not in ('paving_asphalt','sidewalk_grey')
             for shape in pieces]
    layers['road_shoulder'] = [geo.union_all(rough).buffer(.65, join_style='mitre')
                               - geo.union_all(list(buildings.values()))]
    layers['terrain_grass'] = [window]
    areas = {}
    for k in ('paving_asphalt', 'gravel_road', 'q04_compacted', 'unpaved_estimate',
              'sidewalk_grey', 'road_shoulder', 'terrain_grass'):
        shape = geo.union_all(layers[k])
        areas[k] = window & shape
        window = window - shape
    return areas


def north():
    window = BOUNDS['Q17']
    ways = PLAN['Q17']
    buildings = geo.union_all([Polygon(w['xz']) for w in ways if w['kind'] == 'building'])
    layers = defaultdict(list)
    for way in ways:
        kind = way['kind']
        if kind == 'building':
            continue
        axis = LineString(way['xz'])
        if kind == 'tertiary':
            layers['paving_asphalt'].append(strip(axis, 7))
            for start, end, width in PLAN['paint_m']:
                layers['paint_center_white'].append(strip(substring(axis & window, start, end), width))
        elif kind == 'service':
            core = strip(axis, 3.6)
            layers['unpaved_estimate'].append(core)
            layers['road_shoulder'].append(core.buffer(.65, join_style='mitre') - buildings)
        elif kind in ('pedestrian', 'footway'):
            shape = Polygon(way['xz']) if kind == 'pedestrian' else strip(axis, 1.7)
            layers['sidewalk_grey'].append(shape)
        else:
            raise ValueError(kind)

    remaining = window
    areas = {}
    for key in ('paint_center_white', 'paving_asphalt', 'sidewalk_grey', 'unpaved_estimate', 'road_shoulder'):
        cover = geo.union_all(layers[key])
        areas[key] = remaining & cover
        remaining = remaining - cover
    areas['terrain_grass'] = remaining
    return areas


def triangulate(areas, tile):
    # Split every layer along the native DEM diagonals, before float32 export.
    window = BOUNDS[tile]
    if tile == 'Q16':
        lines = [window.boundary]
        lines += [part.boundary for shape in areas.values() for part in geo.get_parts(shape)
                  if part.geom_type == 'Polygon']
        lines += [t.boundary for t in native(window) if t.intersects(window)]
    else:
        lines = [window.boundary] + [t.boundary for t in native(window)]
        lines += [p.boundary for p in areas.values()]
    network = geo.union_all(lines, grid_size=1e-7)
    # At the diagonal's junction, rounding the extra split vertices to the
    # nearest float can shave a sliver off the original concrete. Round these
    # shared vertices outward on both surfaces, before computing their normals.
    adjustments = {}
    if tile == 'Q17':
        junction = areas['sidewalk_grey'].boundary & areas['unpaved_estimate'].boundary
        for x, z in geo.get_coordinates(junction):
            # 10 micrometres exceeds the combined half-ULPs of the two local axes.
            side = -1 if areas['sidewalk_grey'].contains(Point(x+1e-5, z)) else 1
            adjustments[(round(x, 7), round(z, 7))] = side * 1e-5
    groups = defaultdict(list)
    for patch in geo.get_parts(geo.polygonize(geo.get_parts(network))):
        sample = patch.representative_point()
        if not window.contains(sample):
            continue
        key, = [k for k, shape in areas.items() if shape.covers(sample)]
        for face in geo.get_parts(geo.constrained_delaunay_triangles(patch)):
            coords = list(face.exterior.coords)[:-1]
            if face.exterior.is_ccw:
                coords.reverse()
            coords = [(x + adjustments.get((round(x, 7), round(z, 7)), 0), z) for x, z in coords]
            groups[key].append([[x, height(x,z,tile), z] for x, z in coords])
    return groups


def bake(areas, tile):
    walk, indices, arrays, blocks = {}, [], [], []
    count = 0
    for key, faces in sorted(triangulate(areas, tile).items()):
        local = (np.array(faces)-ORIGINS[tile]).astype('<f4').astype(float)
        normals = np.cross(local[:,1]-local[:,0], local[:,2]-local[:,0])
        if normals[:,1].min() <= 0:
            raise ValueError('Reversed or collapsed face in ' + key)
        normals /= np.linalg.norm(normals, axis=1)[:,None]
        vertices = local.reshape(-1,3)
        indices.extend(walk.setdefault(tuple(p), len(walk)) for p in vertices)
        arrays.append(np.column_stack((vertices, np.repeat(normals, 3, axis=0))).astype('<f4').tobytes())
        ids = np.arange(count, count+len(vertices), dtype='<i4')
        blocks.append(bytes([len(key)]) + key.encode('ascii') + bytes.fromhex(PALETTE[key])
                      + struct.pack('<i', len(ids)) + ids.tobytes())
        count += len(vertices)
    header = struct.pack('<4siii', b'Q01M', 1, count, len(blocks))
    return header + b''.join(arrays+blocks), list(walk), indices



def add_park(areas, tile):
    observations = json.loads((HERE/'observations.json').read_bytes())
    park = Polygon(observations['park_xz'])
    pitch = Polygon(PLAN['pitch']['xz'])
    # Classify only the previously generic ground. Existing footways retain their full width.
    grass = areas['terrain_grass']
    if not park.covers(pitch) or not grass.buffer(1e-6).covers(pitch & BOUNDS[tile]):
        raise ValueError('Check pitch and adjacent paths')
    areas['stadium_grass'] = pitch & BOUNDS[tile]
    grass = grass - pitch
    if tile == 'Q17':
        additions = defaultdict(list)
        for record in observations['surfaces']:
            shape = Polygon(record['xz'])
            if not (shape.is_valid and park.covers(shape) and BOUNDS[tile].contains_properly(shape)):
                raise ValueError('Check bounds ' + record['id'])
            buildings = (Polygon(w['xz']) for w in PLAN[tile] if w['kind'] == 'building')
            if min(shape.distance(b) for b in buildings) < 1:
                raise ValueError('Check building proximity ' + record['id'])
            additions[record['material']].append(shape)
        for key in ('sand_road', 'unpaved_estimate'):
            patch = geo.union_all(additions.pop(key)) & grass
            areas[key] = patch if key not in areas else geo.union_all([areas[key], patch])
            grass = grass - patch
        if additions:
            raise ValueError('Unexpected surface material')
    areas['terrain_grass'] = grass
    return areas


def outputs(tile, base):
    original = base()
    if sha256(bake(original, tile)[0]).hexdigest() != BASE_SHA[tile]:
        raise ValueError(f'{tile} baseline differs. Check the source plan, DEM and pinned Python packages.')
    areas = add_park(original.copy(), tile)
    data, walk, indices = bake(areas, tile)
    manifest_path = TILES / (tile.lower() + '_override.json')
    manifest = json.loads(manifest_path.read_bytes())
    ground, = [m for m in manifest['modules'] if m['cache'] == manifest['terrain']]
    if manifest['quarter_id'] != tile or ground['origin_world'] != ORIGINS[tile]:
        raise ValueError('Wrong tile or origin')
    ground.update(vertices=len(indices), triangles=len(indices)//3)
    if tile == 'Q17':
        manifest.update(total_triangles=len(indices)//3, walk_vertices=walk, walk_triangles=indices)
    changes = {key: round(shape.area - original.get(key, Polygon()).area, 3)
               for key, shape in areas.items() if shape.area != original.get(key, Polygon()).area}
    print(tile, 'faces', ground['triangles'], 'area changes (m²)', changes)
    return {TILES / ground['cache']: data,
            manifest_path: (json.dumps(manifest, ensure_ascii=False, indent=1, allow_nan=False)+'\n').encode()}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--write', action='store_true')
    mode.add_argument('--check', action='store_true')
    args = parser.parse_args()
    expected = {**outputs('Q16', south), **outputs('Q17', north)}
    for path, contents in expected.items():
        if path.read_bytes() != contents:
            if args.check:
                raise SystemExit('Stale park output: ' + path.name)
            path.write_bytes(contents)
