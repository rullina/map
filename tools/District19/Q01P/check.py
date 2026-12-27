"""Offline Q01P replay against Map HQ Base. See docs/District19/Q01P/review.md."""
import argparse
import hashlib
import io
import json
import struct
import sys
from pathlib import Path
from unittest.mock import patch

import numpy as np
import shapely as sh
from PIL import Image

from exclusion import ROW, FENCE, PLANTS, split, solid

if not __debug__:
    raise RuntimeError('Assertions required')
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('base', type=Path)
parser.add_argument('pack', type=Path)
args = parser.parse_args()
sys.path[:0] = [str(args.base/'tools'/d) for d in ('District15', 'District16')]
import geometry
from common import ROOT, STREAM, QUARTERS as Q, read, sha
from probe import load_part
from check_parcels import eye_height, project

assert ROOT == args.base.resolve()
assert sha(ROOT/'Assets/Scripts/Tavda/TavdaQuarterMesh.cs') == 'ba9bb5128ed615e6e5b9454be564ad79d83e38734b4e9e1212552d6e0a182baa'
P, S = args.pack.resolve(), STREAM/'Details'
pins = {}
def pin(p):
    label = ('Model16/'+p.relative_to(P.parent).as_posix() if p.is_relative_to(P.parent)
             else p.relative_to(ROOT).as_posix())
    pins[label] = sha(p)
    return p

for file in ('tools/District15/geometry.py', 'tools/District15/probe.py',
             'tools/District16/check_parcels.py', 'Assets/Scripts/Tavda/TavdaQuarterMesh.cs',
             'Assets/Scripts/Tavda/TavdaStudies.cs', 'Assets/Scripts/Tavda/TavdaParcels.cs'):
    pin(ROOT/file)
manifest = read(pin(Q/'q01_override.json'))
district = read(pin(Q/'district.json'))
index = read(pin(S/'index.json'))
meta = read(pin(P/'placement.json'))
o, = meta['objects']
origin = np.array(o['world_xyz'])
feature = '274846184'
assert meta['cell'] == 'Q01' and o['id'] == 'Q01P-'+feature and o['feature'] == feature
assert o['replace'] == [feature] and o['yaw'] == 0 and o['epoch'] == '2024-09'
assert o['world_xyz'] == [-1095.665, 35.5, -238.405] and manifest['house_ids'].count(int(feature)) == 1
source = read(pin(ROOT/'tools/Q01/source.json'))
wall = np.array(source['buildings'][feature]['points'][:-1])
assert np.linalg.norm(wall.mean(0)-origin[::2]) < 1e-9
c, s = (wall[0]-wall[1])/np.linalg.norm(wall[0]-wall[1])
basis = np.array([[c, s], [s, -c]])
assert sha(pin(P/'SHA256.txt')) == '9a0bc117d2be1b37a76b3c1eafe2d40c6504e5914c2ec1ec8e5534cd9ddcb118'
assert sha(P/'placement.json') == 'f1c739f75c864d912559f4e6ddb38a3e3ec54c6e57fcb6c732e43ef1a5d632a0'
assert sha(P/'placement.json') in (P/'READY.txt').read_text('utf-8-sig')
hashes = {line[66:]: line[:64] for line in (P/'SHA256.txt').read_text().splitlines()}
for file in (o['blend'], o['glb'], o['collision'], 'placement.json', 'suppression.json', 'materials.json'):
    assert sha(pin(P/file)) == hashes[file]
materials = read(P/'materials.json')
selectors = read(P/'suppression.json')['selection']
neighbor = read(pin(P.parent/'Q01/suppression.json'))
assert pin(ROOT/'tools/Q01/plants.csv').read_text().splitlines()[285] == 'bush,-1105.167,-246.484,35.736,1.393'


def unpack(raw, info):
    tag, n, count, batches = struct.unpack_from('<4sIII', raw)
    assert (tag, n, count, batches) == (b'TVD1', info['vertices'], 3*info['triangles'], len(info['materials']))
    assert hashlib.sha256(raw).hexdigest() == info['sha256'] and len(raw) == 16+36*n+count*4
    v = np.frombuffer(raw, geometry.LAYOUT, n, 16)
    f = np.frombuffer(raw, '<u4', offset=16+36*n).reshape(-1, 3)
    assert f.max() < n and sum(m['indices'] for m in info['materials']) == count
    return v, f


def bake(key):
    path = P/o[key]
    mesh = geometry.GLB(path)
    visual = key == 'glb'
    data = {}
    def digest(p):
        return hashlib.sha256(data[p]).hexdigest() if p in data else sha(p)
    # Exercise the production baker, including its texture sink, entirely in memory.
    with patch.object(geometry, 'save', data.__setitem__), patch.object(geometry, 'sha', digest):
        info = geometry.bake(path, path.stem, 'building' if visual else 'collision')
    v, f = unpack(data[geometry.TARGET/info['file']], info)
    assert not info['opposed'] and not info['degenerate'] and np.isfinite(v['uv']).all()
    assert len(f) == (98289 if visual else 376)
    t = v['pos'][f].astype(float)
    normal = np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0])
    dot = (geometry.unit(normal)*v['norm'][f].mean(1)).sum(1)
    assert dot.min() > .9999
    if visual:
        assert len(info['materials']) == 20 and len(mesh.j['images']) == 40
        assert (v['color'] == 255).all()
        for m in info['materials']:
            name = m['name'].split(' ', 1)[1]
            assert not (m['both'] or m['cutoff'] or m['leaf'])
            assert abs(m['rough']-materials[name]['roughness']) < 1e-6
            assert abs(m['metallic']-materials[name]['metallic']) < 1e-6
            for slot, suffix in [('albedo', ''), ('normal', '-N')]:
                raw = data[geometry.TARGET/'Textures'/m[slot]]
                assert hashlib.sha256(raw).hexdigest()[:24]+'.bytes' == m[slot]
                with Image.open(io.BytesIO(raw)) as im, Image.open(P/'maps'/(name+suffix+'.png')) as ref:
                    assert im.size == (512, 512) and im.convert('RGB').tobytes() == ref.convert('RGB').tobytes()
    parts = {}
    for node in mesh.j['nodes']:
        assert np.array_equal(geometry.pose(node), np.eye(4)) and '52N' not in node['name']
        name = node['name'][5:]
        faces = []
        for prim in mesh.j['meshes'][node['mesh']]['primitives']:
            attr = prim['attributes']
            ids = mesh.array(prim['indices']).reshape(-1, 3)
            if visual:
                uv = mesh.array(attr['TEXCOORD_0'])[ids].astype(float)
                u, w = uv[:, 1]-uv[:, 0], uv[:, 2]-uv[:, 0]
                assert np.all(abs(u[:, 0]*w[:, 1]-u[:, 1]*w[:, 0]) > 1e-14)
            faces.append(mesh.array(attr['POSITION'])[ids].astype(float))
        tri = np.concatenate(faces)
        a, b, d = tri.transpose(1, 0, 2)
        if name.startswith('G1 '):
            assert (np.cross(b-a, d-a)[:, 1] > 0).all()
        else:
            assert (a*np.cross(b, d)).sum() > 0, name
            # Opposite directed edges must balance after welding coincident splits.
            _, vertex = np.unique(tri.reshape(-1, 3), axis=0, return_inverse=True)
            ids = vertex.reshape(-1, 3).astype('i8')
            edges = np.roll(ids, 1, axis=1)
            assert np.array_equal(np.sort((ids << 32 | edges).ravel()),
                                  np.sort((edges << 32 | ids).ravel())), name
        parts[name] = tri+origin
    assert len(parts) == (38 if visual else 6)
    world = t+origin
    low, high = world.min((0, 1)), world.max((0, 1))
    assert (low[::2] >= [-1369, -506]).all() and (high[::2] < [-1069, -206]).all()
    return parts, dict(tvd1=info['sha256'], triangles=len(t), nodes=len(parts),
                       min_normal_dot=float(dot.min()), bounds=[low, high])


visual, render = bake('glb')
collision, physics = bake('collision')
body = np.concatenate(list(collision.values()))
plan = project(body)
v_all = np.concatenate(list(visual.values()))
hull = sh.convex_hull(sh.linestrings(v_all.reshape(-1, 3)[:, ::2]))
# Conservative visual footprint by part, exact for the draped ground triangles.
envelope = sh.union_all([project(t) if name.startswith('G1 ') else
                         sh.convex_hull(sh.linestrings(t.reshape(-1, 3)[:, ::2]))
                         for name, t in visual.items()])

def triangle_bounds(t):
    return t.min((0, 1)), t.max((0, 1))


def residuals():
    modules = {m['cache']: m['origin_world'] for m in manifest['modules']}
    modules.update({p['file']: p['origin'] for p in index['parts'] if p['target'].startswith('Q01/')})
    cuts, previous, roads, conflicts = {}, [], {}, {}
    bush = None
    raw_trunk = 0.0
    lo, hi = triangle_bounds(v_all)
    for name, position in modules.items():
        path = pin((Q if name.startswith('q01') else S)/name)
        vertices, rows = load_part(path)
        xyz = vertices[:, :3]+position
        if name in selectors:
            rule = selectors[name]
            assert sha(path) == rule['sha256']
            rows, old, cuts[name] = split(name, vertices, rows, rule, position, basis, origin)
            if name in PLANTS:
                selection = xyz[old[0][2]]
                if bush is None:
                    bush = selection
                assert np.array_equal(selection, bush)
            else:
                adjacent = neighbor['proxy']['faces'] if name == ROW else neighbor['frontage']['candidate_faces']
                for key, a, b, _ in cuts[name]['ranges']:
                    if key in adjacent:
                        first, last = adjacent[key]
                        assert b <= first or a > last
            if name == ROW:
                proxy = np.concatenate([xyz[f] for k, _, f in old if solid(k)])
                adjacent_roofs = np.concatenate([xyz[f] for k, _, f in rows if solid(k)])
            if name == FENCE:
                old_fence = np.concatenate([xyz[f] for k, _, f in old if solid(k)])
        if name == manifest['terrain']:
            continue
        for key, _, faces in rows:
            t = xyz[faces]
            local = ((t.max(1)[:, ::2] >= lo[::2]-7) & (t.min(1)[:, ::2] <= hi[::2]+7)).all(1)
            if not local.any():
                continue
            if name == 'q01_roads_seams_nw.bytes':
                roads[key] = project(t[local])
            elif name in PLANTS and not solid(key):
                if key == 'bush_green' and name == PLANTS[0]:
                    for a in range(0, len(t), 30):
                        if local[a:a+30].any():
                            area = project(t[a:a+30]).intersection(plan).area
                            if area > 1e-7:
                                first = a + (30 if a >= 1860 else 0)
                                conflicts[str(first)] = area
                elif name != PLANTS[0]:
                    assert project(t[local]).disjoint(envelope)
            else:
                if name == PLANTS[0]:
                    trunks = project(t[local])
                    assert trunks.disjoint(plan)
                    for node, tris in visual.items():
                        if not node.startswith('G1 '):
                            assert trunks.disjoint(sh.convex_hull(sh.linestrings(tris.reshape(-1, 3)[:, ::2])))
                    raw_trunk += trunks.intersection(envelope).area
                else:
                    previous.append(t[local])
    for plant in neighbor['plants']['candidates'].values():
        if 'bush_green' in plant['faces']:
            first, last = plant['faces']['bush_green']
            assert last < 1860 or first >= 1890
    assert raw_trunk > 0 and list(conflicts) == ['3000']
    assert 'T13,324,bush,-1113.081,-227.767,35.999,0.713,bush_green,30,3000,3029,' in pin(ROOT/'docs/District15/plant-mask.csv').read_text()
    assert set(cuts) == {ROW, FENCE, *PLANTS}
    retained = np.concatenate(previous)
    rem = project(retained)
    assert rem.disjoint(plan) and rem.disjoint(envelope)
    road = source['roadways']['46033690']
    assert road['width_m'] == 6
    axis = sh.LineString(road['points'])
    assert {'gravel_road', 'road_shoulder'} <= roads.keys()
    for report, shape in ((render, hull), (physics, plan)):
        report['road_margin_m'] = shape.distance(axis)-3
        report['cache_gap_m'] = {k: shape.distance(r) for k, r in roads.items()}
        assert min(report['cache_gap_m'].values()) > 0 and report['road_margin_m'] > 0
    return cuts, proxy, old_fence, adjacent_roofs, retained, dict(solid_gap_m=plan.distance(rem), visual_bound_gap_m=envelope.distance(rem),
                                       raw_trunk_envelope_m2=raw_trunk, raw_bush_overlap_m2_by_original_first=conflicts)


cuts, proxy, old_fence, adjacent_roofs, retained, previous = residuals()


def plants():
    report = {}
    for item in index['objects']:
        if item['key'] not in ('T13-A', 'T13-B', 'T15-52S'):
            continue
        assert not item['solid'] and item['yaw'] == 0
        mesh = item['mesh']
        v, f = unpack(pin(S/mesh['file']).read_bytes(), mesh)
        xyz = v['pos'].astype(float)+item['origin']
        plant = sh.convex_hull(sh.linestrings(xyz[:, ::2]))
        summary = report[item['key']] = dict(mode=item['mode'], triangles=len(f), solid=False,
                                              origin=item['origin'], source=mesh['source'])
        if item['owner'] == 'T13':
            summary['plan_hull_gap_m'] = plant.distance(plan)
            assert summary['plan_hull_gap_m'] > 0
            continue
        assert item['mode'] == 'outline' and len(f) == 380744
        # Bound each canopy triangle over the divider by its lowest vertex.
        # Test opposite ends separately so the high end cannot mask the low end.
        house = sh.convex_hull(sh.linestrings(np.concatenate(
            [t for n, t in visual.items() if n[0].isdigit()]).reshape(-1, 3)[:, ::2]))
        summary['house_hull_gap_m'] = plant.distance(house)
        assert summary['house_hull_gap_m'] > 0
        crown = xyz[f]
        gaps = {}
        for name, t in {**collision, **visual}.items():
            if not name.startswith(('C F2', 'F2 ')):
                continue
            edge = sh.convex_hull(sh.linestrings(t.reshape(-1, 3)[:, ::2]))
            lo, hi = triangle_bounds(t)
            leaves = crown[((crown.max(1)[:, ::2] >= lo[::2]) & (crown.min(1)[:, ::2] <= hi[::2])).all(1)]
            sh.prepare(edge)
            leaves = leaves[sh.intersects(edge, sh.polygons(leaves[:, :, ::2]))]
            # For any plan intersection the two Z intervals must overlap.
            a, b = leaves[:, :, 2].min(1), leaves[:, :, 2].max(1)
            lower = leaves[:, :, 1].min(1)
            gaps[name] = min(lower[(a <= z+1) & (b >= z)].min() -
                             t[(t[:, :, 2].min(1) <= z+1) & (t[:, :, 2].max(1) >= z), :, 1].max()
                             for z in range(int(np.floor(a.min())), int(np.ceil(b.max())))
                             if ((a <= z+1) & (b >= z)).any())
        assert len(gaps) == 3 and min(gaps.values()) > 0
        summary['F2_vertical_lower_bound_m'] = gaps
    assert len(report) == 3
    return report


def heights():
    v = np.array(district['walk_vertices'])+district['origin_world']
    walk = v[np.array(district['walk_triangles']).reshape(-1, 3)]
    low, high = triangle_bounds(v_all)
    walk = walk[((walk.max(1)[:, ::2] >= low[::2]) & (walk.min(1)[:, ::2] <= high[::2])).all(1)]
    a, b, d = walk.transpose(1, 0, 2)
    inverse = np.linalg.inv(np.stack(((b-a)[:, ::2], (d-a)[:, ::2]), axis=1))
    contacts = {}
    for n, t in {**visual, **collision}.items():
        if not (n.startswith(('G1 ', 'C', '01 ', 'B1 ', 'Y2 ', 'G4 ')) or 'posts rails' in n):
            continue
        points = np.unique(t.reshape(-1, 3), axis=0)
        weights = np.einsum('nki,kij->nkj', (points[:, None]-a)[:, :, ::2], inverse)
        inside = (weights.min(2) >= -1e-7) & (weights.sum(2) <= 1.0000001)
        assert inside.any(1).all()
        ground = a[:, 1]+weights[:, :, 0]*(b-a)[:, 1]+weights[:, :, 1]*(d-a)[:, 1]
        delta = points[:, 1]-np.where(inside, ground, -np.inf).max(1)
        if n.startswith('G1 '):
            assert np.max(abs(delta-.016)) < .001
        else:
            if n.startswith('C F'):
                delta = delta[delta < .25]
            elif 'posts rails' in n:
                delta = delta[delta < -.148]
            else:
                delta = delta[points[:, 1] <= points[:, 1].min()+.012]
            assert delta.max() < .001, (n, delta.max())
        contacts[n] = [len(delta), delta.min(), delta.max()]
    eye = o['front_eye']
    height = eye_height(district, eye)
    assert abs(height-1.72) < .001
    return contacts, dict(front_eye=eye, target=o['target'], height_m=height,
                          exact_y_at_1_72=eye[1]-height+1.72, correction=None)


def point(u, north):
    x, z = origin[::2]+np.array([u, north])@basis
    return np.array([x, origin[1]+1.3, z])


def hit(start, end, triangles):
    a, b, c = triangles.transpose(1, 0, 2)
    direction = end-start
    h = np.cross(direction, c-a)
    det = ((b-a)*h).sum(1)
    inv = np.divide(1., det, out=np.zeros_like(det), where=det > 1e-10)
    q = np.cross(start-a, b-a)
    u = inv*((start-a)*h).sum(1)
    w = inv*(q*direction).sum(1)
    r = inv*((c-a)*q).sum(1)
    hits = r[(u >= 0) & (w >= 0) & (u+w <= 1) & (r > 0) & (r <= 1)]
    return start+hits.min()*direction if len(hits) else None


def probes():
    segments = dict(east=((3.84, .07), (2.6, .07)), north=((.17, 7), (.17, 4)),
                    south=((0, -7), (0, -5)), west=((-4.74, .4), (-2, .4)),
                    F1=((-14, 13), (-14, 7)), F2=((8, -4.5), (3.87, -4.5)),
                    passage=((-4.78, 14), (-4.78, -6.5)))
    results = {}
    for key, (a, b) in segments.items():
        start, end = point(*a), point(*b)
        new = hit(start, end, body)
        old = hit(start, end, proxy)
        assert (new is None) == (key == 'passage'), key
        assert hit(start, end, retained) is None
        results[key] = dict(start=start, end=end, old_house=old, old_fence=hit(start, end, old_fence), new_solid=new)
    assert results['F1']['old_fence'] is not None
    assert all(results[k]['old_house'] is not None for k in ('east', 'north', 'south', 'west'))
    start, end = origin+[0, 10, 0], origin+[0, 1, 0]
    old, new = hit(start, end, proxy), hit(start, end, body)
    assert old is not None and new is not None and abs(old[1]-new[1]) > .05
    assert hit(start, end, retained) is None
    results['roof'] = dict(start=start, end=end, old_house=old, new_solid=new)
    start, end = np.array([-1140.08, 47., -249.8]), np.array([-1140.08, 34., -249.8])
    old = hit(start, end, np.concatenate((adjacent_roofs, proxy)))
    kept = hit(start, end, adjacent_roofs)
    assert kept is not None and np.array_equal(old, kept) and hit(start, end, body) is None
    results['retained_274846178'] = dict(start=start, end=end, original=old, retained=kept)
    path = sh.LineString([point(*p)[::2] for p in segments['passage']])
    assert path.distance(plan) > .4
    return results, path.distance(plan)


contact, camera = heights()
rays, clearance = probes()


result = dict(base='308c627be6149702612258d82ec5e3fb83acad2b', cell='Q01', feature=feature,
              disposition='conditional', scope='offline only, filtered vegetation, 52S unchanged',
              world_xyz=origin, yaw=0, epoch=o['epoch'], camera=camera, visual=render, collision=physics,
              format='Zero-based triangles [first,stop) before masking. Each row is [material,first,stop,flat collider span or null]. Counts are [visible,physical]. Choose one plant buffer.',
              masks=cuts, previous=previous, plants=plants(), probes=rays, west_plan_gap_m=clearance,
              east_plan_gap_m=project(collision['C01 Main shell']).distance(project(collision['C F2 Divider east'])),
              contact_count_min_max_m=contact, sha256=pins)
print(json.dumps(result, default=lambda x: x.tolist(), allow_nan=False, sort_keys=True, separators=(',', ':')))
