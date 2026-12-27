"""Check P33 ranges and access. Run python -B exclusions.py BASE MODEL16/P33."""
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
import shapely as sh

assert __debug__
root, pack = map(Path, sys.argv[1:3])
sys.path.insert(0, str(root/'tools/District15'))
from common import QUARTERS, STREAM, read, sha
from geometry import GLB
from probe import load_part

q01 = root/'tools/Q01'
old = read(pack/'suppression.json')['selection']
place, = read(pack/'placement.json')['objects']
origin = np.array(place['world_xyz'])
source = read(q01/'source.json')
csv = (q01/'plants.csv').read_text(encoding='utf8').splitlines()
modules = {x['cache']:x for x in read(QUARTERS/'q01_override.json')['modules']}
variants = {x['file']:x for x in read(STREAM/'Details/index.json')['parts'] if x['target']=='Q01/q01_vegetation'}
assert set(variants) == {'plants-strip.bytes', 'plants-gate.bytes'}
house, fence, trees = 'q01_g3_ne_row.bytes', 'q01_static_details.bytes', 'q01_vegetation.bytes'
assert set(old) == {house, fence, trees, *variants}
building = sh.Polygon(source['buildings']['274846134']['points'])
line = sh.LineString(source['extra']['93323567']['points'][-3:-1])
assert place['replace'] == ['274846134'] and place['yaw'] == 0


def model(path):
    glb = GLB(path)
    parts = glb.meshes(collision_only=True)
    found = {}
    for i in glb.j['scenes'][glb.j['scene']]['nodes']:
        node = glb.j['nodes'][i]
        assert not node.get('children')
        chunks = []
        for _ in glb.j['meshes'][node['mesh']]['primitives']:
            _, v, ids = next(parts)
            chunks.append(v['pos'][ids]+origin)
        found[node['name'][4:]] = np.vstack(chunks)
    return found


visual, solid = (model(pack/place[k]) for k in ('glb', 'collision'))
yard = sh.union_all(sh.polygons(visual['G1 ground by terrain triangle'][:, :, ::2]))
plants, result, left, removed = {}, {}, {}, {}
paths = [q01/'plants.csv', root/'Assets/Scripts/Tavda/TavdaQuarterMesh.cs', pack/'suppression.json']
for file in (house, fence, trees, *sorted(variants)):
    meta = old[file]
    spec = variants[file] if file in variants else modules[file]
    assert spec.get('solid', True) and spec.get('origin', spec.get('origin_world')) == meta['origin_world']
    path = (STREAM/'Details' if file in variants else QUARTERS)/file
    assert sha(path) == meta['sha256']
    vertices, groups = load_part(path)
    world = vertices[:, :3] + meta['origin_world']
    assert len(vertices) == spec['vertices'] and sum(len(g[2]) for g in groups) == spec['triangles']
    spans, original, filtered, physical, counts = [], [], [], [], [0, 0]
    for sub, (k, _, ids) in enumerate(groups):
        assert 0 <= ids.min() <= ids.max() < len(vertices)
        # TavdaQuarterMesh.Solid branches applicable to these five pinned caches.
        collides = k != 'glass_s1' and not k.startswith(('trim_window', 'bush_', 'foliage_'))
        tri = world[ids]
        xz = tri[:, :, ::2]
        cut = np.zeros(len(ids), dtype=bool)
        for row in meta['ranges']:
            if k != row['material']:
                continue
            a, b = row['first'], row['stop']
            assert 0 <= a < b <= len(ids) and not cut[a:b].any()
            assert hashlib.sha256(tri[a:b].astype('<f8').tobytes()).hexdigest() == row['xyz_f64_sha256']
            cut[a:b] = True
            phy = [len(physical)+a, len(physical)+b] if collides else None
            spans.append(dict(id=row['id'], submesh=sub, material=k, visual=[a,b], physical=phy))
            if file not in (fence, house):
                num = int(row['id'].split(':')[1])
                kind, x, z, _, size = csv[num-1].split(',')
                assert kind == 'tree' and num in (130, 247)
                base = sh.Point(float(x), float(z))
                distances = np.linalg.norm(xz[a:b] - [float(x), float(z)], axis=2)
                if collides:
                    assert k == 'bark_trunk' and b-a == 19 and abs(distances-.07*float(size)).max() < .0015
                else:
                    assert b-a == 102 and (distances.min(1) < .001).sum() == 14 and distances.max() < 1.42*float(size)
                area = sh.union_all(sh.polygons(xz[a:b])).intersection(yard).area
                info = plants.setdefault(num, dict(csv_xz=[float(x), float(z)], center_to_G1_m=base.distance(yard)))
                assert info.setdefault(k+'_G1_overlap_m2', area) == area
        if file == house:
            near = sh.intersects_xy(building.buffer(1.5), *xz.reshape(-1,2).T).reshape(-1,3)
            assert np.array_equal(near.any(1), cut) and np.array_equal(near.all(1), cut)
            if k == 'plinth_s1_grey':
                assert sh.MultiPoint(xz[cut].reshape(-1,2)).convex_hull.hausdorff_distance(building) < .001
        elif file == fence:
            faces = sh.points(xz.mean(1))
            along = sh.line_locate_point(line, faces)
            east, west = [line.project(sh.Point(p)) for p in ((-1078.54,-263.80), (-1095.74,-268.97))]
            expected = (sh.distance(line, faces) < .08) & (along > east+.1) & (along < west-.1)
            assert np.array_equal(cut, expected)
        else:
            candidates = np.flatnonzero((xz.max(1) > yard.bounds[:2]).all(1) & (xz.min(1) < yard.bounds[2:]).all(1))
            hits = candidates[sh.intersects(sh.polygons(xz[candidates]), yard)]
            assert cut[hits].all()
        counts[0] += int(cut.sum())
        if collides:
            counts[1] += int(cut.sum())
            original.append(ids)
            filtered.append(ids[~cut])
            physical.extend(cut)
        if file not in variants:
            local = ((xz.min(1) < [-1068,-238]) & (xz.max(1) > [-1110,-325])).all(1)
            if (local & ~cut).any():
                left[file+'/'+k] = tri[local & ~cut]
            if cut.any() and collides:
                removed[file+'/'+k] = tri[cut]
    before = np.vstack(original)
    keep = np.ones(len(before), dtype=bool)
    for s in spans:
        if s['physical']:
            a, b = s['physical']
            keep[a:b] = False
    assert np.array_equal(before[keep], np.vstack(filtered)) and np.array_equal(~keep, physical)
    assert counts == {house:[244,88], fence:[96,96]}.get(file, [242,38])
    result[file] = dict(sha256=meta['sha256'], origin_world=meta['origin_world'], removed_visual_physical=counts,
                        total_visual_physical=[spec['triangles'],len(before)], spans=spans)


def ray(a, b, groups):
    hits = []
    for name, t in groups.items():
        p, u, v = t.transpose(1,0,2)
        h = np.cross(b-a, v-p)
        det = np.sum(h*(u-p),1)
        w = np.cross(a-p, u-p)
        inv = np.divide(1., det, where=det>1e-11, out=np.zeros_like(det))
        s = np.sum((a-p)*h,1)*inv
        r = np.sum(w*(b-a),1)*inv
        m = np.sum(w*(v-p),1)*inv
        keep = (s>=-1e-9) & (r>=-1e-9) & (r+s<=1+1e-9) & (m>0) & (m<=1)
        if keep.any():
            hits.append((m[keep].min(),name))
    if hits:
        t, key = min(hits)
        return [key,(a+t*(b-a)).tolist()]


basis = np.array([[9.495,3.105],[3.105,-9.495]]) / np.hypot(9.495,3.105)


def xyz(x, d, height):
    X, Z = [x,d] @ basis
    return origin + [X,height,Z]


tests = [
    ('F01', (-.5,-14), (-.5,-10), 1.3),
    ('F02', (-7,-11), (-4,-11), 1.3),
    ('F03', (5,-10.04), (3,-10.04), 1.3),
    ('F04', (7.45,-11), (7.45,-8), 1.3),
    ('F05', (4.04,-10.2), (4.04,-9), 1.8),
    ('F06', (-8.04,-15), (-8.04,-8), 1.3),
    ('V1', (1.66,-11.18), (3.3,-11.18), 1.3),
    ('east', (5.42,-27), (5.42,-8.6), 1.3),
    ('west inside', (-8,-8), (-8,4), 1.3),
    ('riser 1', (5.42,-9.18), (5.42,-8.25), .59),
    ('riser 2', (5.42,-8.38), (5.42,-7.95), .76),
    ('door', (5.42,-9.18), (5.42,-7.4), 1.72),
]
rays = {}
for key, u, v, h in tests:
    a, b = xyz(*u,h), xyz(*v,h)
    r = rays[key] = dict(start=a.tolist(), end=b.tolist(), solid=ray(a,b,solid),
                         visible=ray(a,b,visual), retained=ray(a,b,left), removed_solid=ray(a,b,removed))
    assert not r['retained']
    if key in ('east', 'west inside'):
        assert not r['solid'] and not r['visible']
        continue
    face = 'H13' if key.startswith('riser') else 'H11' if key=='door' else key
    assert r['visible'][0].startswith(face)
    if key == 'F05':
        assert not r['solid']
    else:
        assert r['solid'][0].startswith('C E annex' if face.startswith('H') else 'C '+key)
assert rays['east']['removed_solid'][0].endswith('metal_fence_dark')
for key, x, z in [('east post',-1078.54,-263.80), ('west post',-1095.74,-268.97)]:
    a, b = np.array([x,35.8,z+.5]), np.array([x,35.8,z-.5])
    hit = ray(a,b,left)
    assert hit[0].endswith('metal_fence_dark') and not ray(a,b,solid)
    rays[key] = dict(start=a.tolist(), end=b.tolist(), retained=hit)

district = read(QUARTERS/'district.json')
points = np.asarray(district['walk_vertices'], 'f4') + district['origin_world']
t = points[np.array(district['walk_triangles']).reshape(-1,3)]
floor = {'walk':t[((t[:,:,::2].min(1)<[-1068,-238]) & (t[:,:,::2].max(1)>[-1110,-325])).all(1)]}
route = sh.LineString([xyz(5.42,d,0)[::2] for d in (-27,-9.18)])


def margin(groups):
    t = np.vstack(list(groups.values()))[:,:,::2]
    return float(sh.distance(route, sh.convex_hull(sh.multipoints(t))).min())


def down(d, groups):
    return ray(xyz(5.42,d,25), xyz(5.42,d,-10), groups)[1]


walk = [down(d,floor)[1] for d in np.linspace(-27,-9.18,181)]
steps = []
for d in (-8.38,-8.03):
    c = down(d,solid)
    v = down(d,{'threshold':visual['H13 threshold estimate']})
    assert np.linalg.norm(np.array(c)-v) < .00001
    steps.append(dict(top_xyz=c, above_walk_m=c[1]-down(d,floor)[1]))
assert margin(solid) > .63 and margin(left) > 1.89 and np.ptp(walk) < .001
access = dict(start_xz=xyz(5.42,-27,0)[::2].tolist(), end_xz=xyz(5.42,-9.18,0)[::2].tolist(),
              samples=len(walk), walk_y=[min(walk),max(walk)], new_gap_m=margin(solid),
              retained_three_original_caches_gap_m=margin(left), steps=steps)
data = dict(feature='274846134', units='metres', frame='Unity XYZ',
            indexing='Zero-based [first,stop) triangles before masks. Visual per submesh. Physical per cache after Solid(), null for visual-only.',
            modes='One plant cache. Studies off uses q01_vegetation. Enabled frame 2 uses plants-gate, others plants-strip.',
            source='OSM-derived geodata © OpenStreetMap contributors, ODbL 1.0. Model16 P33 study, September 2024.',
            additional_sha256={p.name:sha(p) for p in paths}, G1_area_m2=yard.area,
            plants=plants, caches=result, approach=access, rays=rays)
if '--emit' in sys.argv:
    print(json.dumps(data, indent=1, allow_nan=False))
else:
    assert json.loads(json.dumps(data)) == read(Path(__file__).with_suffix('.json'))
    print('PASS P33 masks and access. 582 visual and 222 physical triangles per active edition.')
