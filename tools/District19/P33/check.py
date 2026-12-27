"""Offline P33 validation. Supply the unchanged repository, Model16/P33 and an isolated scratch directory."""
import re
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile

for key in ('OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ[key] = '1'
import numpy as np
import shapely as sh
from PIL import Image

parser = argparse.ArgumentParser(description=__doc__)
for key in ('repo', 'source', 'scratch'):
    parser.add_argument(key, type=Path)
args = parser.parse_args()
repo, src = args.repo.resolve(), args.source.resolve()
sys.path.insert(0, str(repo/'tools/District16'))
import check_parcels as parcels
import geometry
from common import sha, read, QUARTERS, STREAM
from probe import load_part

assert __debug__ and repo == parcels.ROOT
placement = read(src/'placement.json')
obj, = placement['objects']
origin = np.asarray(obj['world_xyz'])
q = read(QUARTERS/'q01_override.json')
source = read(repo/'tools/Q01/source.json')
feature = '274846134'
assert (placement['cell'], obj['id'], obj['epoch'], obj['yaw'], obj['replace']) == (
    'Q01', 'P33-'+feature, '2024-09', 0, [feature])
assert q['house_ids'].count(int(feature)) == 1
assert np.array_equal(origin[::2], np.mean(source['buildings'][feature]['points'][:-1], axis=0))
assert origin[1] == 34.5 and sha(src/'placement.json') in (src/'READY.txt').read_text()
inputs = [src/f for f in ('placement.json', 'materials.json', 'suppression.json', 'evidence.md',
                           'review.jpg', 'previews/views.json', obj['blend'], obj['glb'], obj['collision'])]
inputs += [repo/f for f in ('tools/District15/geometry.py', 'tools/District15/common.py',
                            'tools/District15/probe.py', 'tools/District16/check_parcels.py',
                            'tools/Q01/source.json', 'Assets/Scripts/Tavda/TavdaParcels.cs',
                            'Assets/Scripts/Tavda/TavdaWorldBootstrap.cs', 'Assets/Scripts/Tavda/TavdaStudies.cs')]
inputs += [QUARTERS/'district.json', QUARTERS/'q01_override.json', STREAM/'Details/index.json']
results = dict(base='308c627be6149702612258d82ec5e3fb83acad2b', cell='Q01', id=obj['id'],
               epoch=obj['epoch'], world_xyz=origin, yaw=0, geometry_only=True,
               unity=False, accepted=False)
materials = read(src/'materials.json')


def surfaces(tris):
    """Check opposite directed edges after exact weld and signed volume per connected shell."""
    xyz, ids = np.unique(tris.reshape(-1, 3), axis=0, return_inverse=True)
    f = ids.reshape(-1, 3)
    edges = np.stack([f, np.roll(f, 1, axis=1)], axis=2).reshape(-1, 2)
    keys = edges[:, 0]*len(xyz) + edges[:, 1]
    assert np.array_equal(np.sort(keys), np.sort(edges[:, 1]*len(xyz) + edges[:, 0]))
    labels = np.arange(len(xyz))
    while True:
        old = labels.copy()
        np.minimum.at(labels, edges[:, 0], old[edges[:, 1]])
        labels = labels[labels]
        if np.array_equal(old, labels):
            break
    part, inv = np.unique(labels[f[:, 0]], return_inverse=True)
    a, b, c = (tris - xyz[part[inv], None]).transpose(1, 0, 2)
    volumes = np.bincount(inv, weights=(a*np.cross(b, c)).sum(axis=1)/6)
    assert min(volumes) > 0, min(volumes)
    return volumes.tolist()


def audit(key, folder):
    visual = key == 'glb'
    path = src/obj[key]
    mesh = geometry.GLB(path)
    row = geometry.bake(path, path.stem, 'building' if visual else 'collision')
    baked = parcels.payload(row, origin)
    assert len(baked) == (80458 if visual else 248)
    assert np.all(baked[:, :, [0, 2]] >= [-1369, -506]) and np.all(baked[:, :, [0, 2]] < [-1069, -206])
    if visual:
        assert len(row['materials']) == 23
        maps = []
        for mat in row['materials']:
            name = mat['name'].removeprefix('P33 ')
            spec = materials[name]
            assert mat['both'] == (spec['family'] == 'leaf') and mat['cutoff'] == 0
            assert abs(mat['metallic']-spec['metallic']) < 1e-6 and abs(mat['rough']-spec['roughness']) < 1e-6
            for field, suffix in [('albedo', ''), ('normal', '-N')]:
                filename = src/'maps'/(name+suffix+'.png')
                with Image.open(filename) as orig, Image.open(folder/'Textures'/mat[field]) as tex:
                    assert np.array_equal(np.asarray(orig.convert('RGB')), np.asarray(tex.convert('RGB')))
                maps.append((filename.name, sha(filename), mat[field]))
        assert len(set(x[2] for x in maps)) == 46
        results['maps'] = dict(verified=len(maps), sorted_register_sha256=hashlib.sha256(
            json.dumps(sorted(maps), separators=(',', ':')).encode()).hexdigest())
    nodes = {}
    agreement, volumes = [], []
    stream = iter(mesh.meshes(collision_only=not visual))
    for k in mesh.j['scenes'][mesh.j['scene']]['nodes']:
        node = mesh.j['nodes'][k]
        assert not node.get('children') and np.array_equal(geometry.pose(node), np.eye(4))
        name = node['name'].removeprefix('P33 ')
        ts = []
        for prim in mesh.j['meshes'][node['mesh']]['primitives']:
            mat, v, f = next(stream)
            assert (v['color'] == 255).all()
            tri = v['pos'][f].astype(float)
            a, b, c = tri.transpose(1, 0, 2)
            normal = geometry.unit(np.cross(b-a, c-a))
            agreement.append(float((normal*v['norm'][f].mean(axis=1)).sum(axis=1).min()))
            if visual:
                tang = mesh.array(prim['attributes']['TANGENT'])
                assert np.isfinite(tang).all() and np.all(abs(tang[:, 3]) == 1)
                uv = v['uv'][f].astype(float)
                assert np.all(abs(np.linalg.det(uv[:, 1:] - uv[:, :1])) > 1e-14)
            ts.append(tri)
        t = np.concatenate(ts)
        if name.startswith('G1 '):
            assert np.all(np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0])[:, 1] > 0)
        elif not name.startswith('V1 leaves'):
            volumes.extend(surfaces(t))
        nodes[name] = t + origin
    assert min(agreement) > 0 and sum(map(len, nodes.values())) == len(baked)
    results[key] = dict(tvd1_sha256=row['sha256'], vertices=row['vertices'], triangles=len(baked),
                        nodes=len(nodes), materials=len(row['materials']), degenerate=row['degenerate'],
                        opposed=row['opposed'], min_signed_mean_normal_dot=min(agreement),
                        closed_components=len(volumes), min_volume_m3=min(volumes),
                        bounds_xyz=[baked.min((0, 1)), baked.max((0, 1))])
    return nodes


with tempfile.TemporaryDirectory(dir=args.scratch) as tmp:
    geometry.TARGET = parcels.DETAILS = Path(tmp)
    vis, col = (audit(key, Path(tmp)) for key in ('glb', 'collision'))

walk = read(QUARTERS/'district.json')
eye = np.array(obj['front_eye'])
eye_height = parcels.eye_height(walk, eye)
view = read(src/'previews/views.json')[0]
assert obj['front_eye'] == view['eye'] and obj['target'] == view['target']
assert abs(eye_height-1.72) < .001
results['camera'] = dict(front_eye=eye, target=obj['target'], verticalFov=view['vertical'],
                         walk_y=eye[1]-eye_height, above_walk_m=eye_height, correction=None)
walk_xyz = np.array(walk['walk_vertices']) + walk['origin_world']
walk_tri = walk_xyz[np.array(walk['walk_triangles']).reshape(-1, 3)]
low, high = results['glb']['bounds_xyz']


def near(t, radius=0):
    return t[((t.max(1)[:, ::2] >= low[::2]-radius) & (t.min(1)[:, ::2] <= high[::2]+radius)).all(1)]


local_walk = near(walk_tri)
def grade(p):
    a, b, c = local_walk.transpose(1, 0, 2)
    inv = np.linalg.inv(np.stack([(b-a)[:, ::2], (c-a)[:, ::2]], axis=1))
    uv = np.einsum('pni,nij->pnj', (p[:, None]-a)[:, :, ::2], inv)
    valid = (uv.min(2) >= -1e-7) & (uv.sum(2) <= 1.0000001)
    assert valid.any(1).all()
    y = a[:, 1] + uv[:, :, 0]*(b-a)[:, 1] + uv[:, :, 1]*(c-a)[:, 1]
    return p[:, 1] - (y*valid).sum(1)/valid.sum(1)


skin = vis['G1 ground by terrain triangle']
tops = np.vstack([skin.reshape(-1, 3), skin.mean(1)])
offsets = grade(tops)
assert max(abs(offsets - .016)) < .001
bottoms = {}
for name, tri in {**vis, **col}.items():
    if name.startswith(('C ', 'H13 ', 'V1 scaffold', 'G30 ', 'G31 ')) or name.endswith(('plinth', 'rails')):
        vs = np.unique(tri.reshape(-1, 3), axis=0)
        delta = grade(vs[vs[:, 1] <= vs[:, 1].min()+.01])
        bottoms[name] = [float(min(delta)), float(max(delta))]
        assert max(delta) < .001, (name, delta)
results['terrain'] = dict(skin_samples=len(tops), skin_offset_m=[offsets.min(), offsets.max()],
                          low_vertex_groups=len(bottoms), low_vertex_max_m=max(v[1] for v in bottoms.values()))

# Include vertical triangles as projected edges. Degenerate polygons alone lose walls.
def plan(t):
    if not len(t):
        return sh.GeometryCollection()
    flat = t[:, :, ::2]
    polys = sh.polygons(flat)
    real = sh.area(polys) > 1e-10
    edges = sh.linestrings(np.concatenate((flat[~real], flat[~real, :1]), axis=1))
    return sh.union_all([sh.union_all(polys[real]), sh.union_all(edges)])


solid = plan(np.vstack(list(col.values())))
yard = plan(skin)
# Project all visible triangles, including overhangs and tree, for residual tests.
# Use a coarse hull only to reject distant objects.
visible = np.vstack(list(vis.values()))
hull = sh.MultiPoint(visible.reshape(-1, 3)[:, ::2]).convex_hull
ranges = read(src/'suppression.json')['selection']
index = read(STREAM/'Details/index.json')
modules = [(QUARTERS/x['cache'], x['origin_world']) for x in q['modules']]
modules += [(STREAM/'Details'/x['file'], x['origin']) for x in index['parts'] if x['target'].startswith('Q01/')]
remaining, roads, contacts = {}, {}, {}
for path, base in modules:
    inputs.append(path)
    vertices, groups = load_part(path)
    xyz = vertices[:, :3] + base
    sel = ranges.get(path.name, {})
    if sel:
        assert sha(path) == sel['sha256'] and base == sel['origin_world']
    after = []
    for name, _, faces in groups:
        mask = np.ones(len(faces), bool)
        for item in sel.get('ranges', []):
            if name != item['material']:
                continue
            s = slice(item['first'], item['stop'])
            assert mask[s].all() and len(mask[s]) == item['count']
            assert hashlib.sha256(xyz[faces[s]].astype('<f8').tobytes()).hexdigest() == item['xyz_f64_sha256']
            mask[s] = False
        if path.name == q['terrain']:
            continue
        local = near(xyz[faces[mask]], 6)
        if len(local):
            shape = plan(local)
            if path.name == 'q01_roads_seams_nw.bytes':
                if shape.distance(hull) < 6:
                    roads[name] = dict(visual_hull_gap_m=hull.distance(shape), solid_gap_m=solid.distance(shape))
                continue
            after.append(local)
            if hull.intersects(shape):
                left, right = sh.bounds(shape).reshape(2, 2)
                clipped = visible[((visible.max(1)[:, ::2] >= left) & (visible.min(1)[:, ::2] <= right)).all(1)]
                selected = sh.intersects(sh.envelope(sh.polygons(clipped[:, :, ::2])), shape)
                overlap = plan(clipped[selected]).intersection(shape)
                if not overlap.is_empty or solid.intersects(shape):
                    contacts[path.name+'/'+name] = dict(visual_m2=overlap.area, solid_m2=solid.intersection(shape).area,
                                                          bounds_xz=overlap.bounds if not overlap.is_empty else None)
    if after:
        remaining[path.name] = np.vstack(after)
assert 'gravel_road' in roads and 'road_shoulder' in roads and min(v['visual_hull_gap_m'] for v in roads.values()) > 0
results['road_lower_bounds'] = roads
results['modules'] = dict(scanned=len(modules), nearby_after_exclusions=sorted(remaining),
                          projected_contacts=contacts)

# Resolve the only near-zero contacts at the two retained joints.
assert set(contacts) == {'q01_static_details.bytes/metal_fence_dark'}
verts, groups = load_part(QUARTERS/'q01_static_details.bytes')
fence = next(f for m, _, f in groups if m == 'metal_fence_dark')
posts = verts[fence, :3] + ranges['q01_static_details.bytes']['origin_world']
results['joints'] = {}
for side, i, prefix in [('west', 5346, 'F06 '), ('east', 5276, 'F04 ')]:
    post = plan(posts[i:i+10])
    new = plan(np.vstack([v for k, v in vis.items() if k.startswith(prefix)]))
    gap = post.distance(solid)
    results['joints'][side] = dict(first=i, stop=i+10, visual_intersection_m2=post.intersection(new).area,
                                  solid_gap_m=gap, post_center_xz=list(post.centroid.coords[0]))
    assert post.intersection(new).area < .002 and not post.intersects(solid)
assert abs(sum(x['visual_intersection_m2'] for x in results['joints'].values()) -
           next(iter(contacts.values()))['visual_m2']) < 1e-9
results['neighbor_packs'] = {}
for sibling, prefixes in [('P31A', ('Y01','Y02','Y03','Y04','Y06','G01','G02')), ('Q01P', 'Q01P G1 ')]:
    folder = src.parent/sibling
    other, = read(folder/'placement.json')['objects']
    inputs.extend([folder/'placement.json', folder/other['glb'], folder/other['collision']])
    assert not other['yaw'] and other['epoch'] == obj['epoch']
    mesh = geometry.GLB(folder/other['glb'])
    spans = []
    for node in mesh.j['nodes']:
        if not node['name'].startswith(prefixes):
            continue
        assert np.array_equal(geometry.pose(node), np.eye(4))
        for prim in mesh.j['meshes'][node['mesh']]['primitives']:
            ids = mesh.array(prim['indices']).reshape(-1, 3)
            spans.append(mesh.array(prim['attributes']['POSITION'])[ids] + other['world_xyz'])
    other_solid = plan(np.vstack([v['pos'][f]+other['world_xyz'] for _, v, f in
                                  geometry.GLB(folder/other['collision']).meshes(collision_only=True)]))
    dist = yard.distance(plan(np.vstack(spans)))
    assert dist > 0 and solid.disjoint(other_solid)
    results['neighbor_packs'][sibling] = dict(skin_gap_m=dist, collider_gap_m=solid.distance(other_solid))

# Check the adjacent Pushkina 35 mesh bounds in the active eastern prefab.
east = STREAM/'East/index.json'
site, = [s for s in read(east)['sites'] if s['way'] == 274846138]
root = repo/'Assets/TavdaEast'
prefab = root/'Resources/East/Q04_274846138.prefab'
inputs += [east, prefab]
text = prefab.read_text()
boxes = []
yaw = np.deg2rad(site['yaw'])
c, s = np.cos(yaw), np.sin(yaw)
for field, identity in [('Position', 'x: 0, y: 0, z: 0'), ('Rotation', 'x: 0, y: 0, z: 0, w: 1'),
                        ('Scale', 'x: 1, y: 1, z: 1')]:
    values = re.findall('m_Local'+field+r': \{(.*?)\}', text)
    assert sum(x != identity for x in values) == (0 if field == 'Scale' else 1)
for f in sorted((root/'Q04_274846138').glob('*.asset')):
    inputs.append(f)
    pattern = r'm_Center: \{x: (.*?), y: .*?, z: (.*?)\}\s+m_Extent: \{x: (.*?), y: .*?, z: (.*?)\}'
    x, z, w, h = map(float, re.findall(pattern, f.read_text())[-1])
    boxes.append(site['x'] + c*x + s*z - abs(c*w) - abs(s*h))
assert len(boxes) == 37 and min(boxes) > high[0]
results['east'] = dict(q04_border_gap_m=-1069-high[0], pushkina35_mesh_boxes=len(boxes),
                       pushkina35_x_gap_lower_bound_m=min(boxes)-high[0])


def first_hit(start, end, nodes):
    d = end-start
    hits = []
    for name, t in nodes.items():
        a, b, c = t.transpose(1, 0, 2)
        e, f = b-a, c-a
        h = np.cross(d, f)
        det = (e*h).sum(1)
        inv = np.divide(1., det, out=np.zeros_like(det), where=det > 1e-12)
        r = start-a
        j = np.cross(r, e)
        u, v, w = (r*h).sum(1)*inv, (j*d).sum(1)*inv, (j*f).sum(1)*inv
        valid = w[(u >= 0) & (v >= 0) & (u+v <= 1) & (w > 0) & (w <= 1)]
        if len(valid):
            hits.append((float(min(valid)), name))
    pos, name = min(hits)
    return dict(name=name, xyz=start+d*pos)


results['probes'] = {}
for label, a, b in [('roof', origin+[0, 16, 0], origin), ('camera_axis', eye, eye+2*(obj['target']-eye))]:
    hit = dict(start=a, end=b, visual=first_hit(a, b, vis), collision=first_hit(a, b, col))
    assert hit['collision']['name'].endswith('house')
    results['probes'][label] = hit
results['inputs_sha256'] = {p.relative_to(repo if p.is_relative_to(repo) else src.parent).as_posix(): sha(p)
                            for p in inputs if p.suffix != '.asset'}
results['east']['mesh_set_sha256'] = hashlib.sha256(''.join(
    f.name+sha(f) for f in inputs if f.suffix == '.asset').encode()).hexdigest()
report = json.dumps(results, allow_nan=False, indent=2, default=lambda a: a.tolist())
pin = Path(__file__).with_name('findings.json')
if pin.exists():
    assert json.loads(report) == read(pin), 'P33 inputs or results changed. Review before using exclusions.'
print(report)
