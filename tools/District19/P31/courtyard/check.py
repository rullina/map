"""Replay P31 courtyard contacts against a frozen repo and Model16. No asset writes."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys

for key in ('OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ[key] = '1'
import numpy as np
import shapely as sh

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--base', type=Path, default=Path.cwd())
parser.add_argument('--model16', type=Path, default=Path('D:/Unity/Projects/Tavda-Map/Model16'))
parser.add_argument('--print', action='store_true', help='Emit a fresh snapshot to stdout')
args = parser.parse_args()
if not __debug__:
    raise SystemExit('Run without -O')
base, packs = args.base.resolve(), args.model16.resolve()
sys.path.insert(0, str(base / 'tools/District15'))
from geometry import GLB
from probe import load_part

stream = base / 'Assets/StreamingAssets'
quarters = stream / 'quarters'
details = stream / 'Details'
sites = ['P31', 'P31A', 'P33', 'Q01', 'Q01P']
digests = {}


def pin(path):
    key = path.relative_to(base).as_posix() if path.is_relative_to(base) else 'Model16/' + path.relative_to(packs).as_posix()
    digests[key] = hashlib.sha256(path.read_bytes()).hexdigest()
    return digests[key]


def read(path):
    pin(path)
    return json.loads(path.read_bytes())


def imported(site, layer):
    record, = read(packs / site / 'placement.json')['objects']
    assert record['yaw'] == 0 and record['epoch'] == '2024-09'
    path = packs / site / record[layer]
    pin(path)
    glb = GLB(path)

    def labels(i):
        node = glb.j['nodes'][i]
        for child in node.get('children', []):
            yield from labels(child)
        if 'mesh' in node:
            for _ in glb.j['meshes'][node['mesh']]['primitives']:
                yield node['name'].split(' |')[0]

    scene = glb.j['scenes'][glb.j.get('scene', 0)]
    labels_iter = (name for i in scene['nodes'] for name in labels(i))
    # Geometry-only pass uses the same transforms on both GLBs and bypasses texture writes.
    names, chunks = [], []
    for name, (_, v, idx) in zip(labels_iter, glb.meshes(collision_only=True), strict=True):
        names.append(name)
        chunks.append(v['pos'][idx] + record['world_xyz'])
    return np.concatenate(chunks), np.repeat(names, [len(t) for t in chunks])


def projections(triangles):
    # Preserve vertical faces projected to lines or points.
    return sh.convex_hull(sh.multipoints(triangles[:, :, [0, 2]]))


def hull(t):
    return sh.convex_hull(sh.multipoints(t.reshape(-1, 3)[:, [0, 2]]))


def mask(site):
    spec = read(packs / site / 'suppression.json')
    selected = set()
    if 'selection' in spec:
        for cache, block in spec['selection'].items():
            assert block['sha256'] == hashes[cache] and block['origin_world'] == origins[cache]
            for r in block['ranges']:
                selected.update((cache, r['material'], i) for i in range(r['first'], r['stop']))
    else:
        # The 50 Pushkina proposal includes partial cuts. Test its full conservative envelope.
        assert site == 'Q01' and all(hashes[k] == v for k, v in spec['source_sha256'].items())
        for block, ranges in [('proxy', spec['proxy']['faces']), ('frontage', spec['frontage']['candidate_faces'])] + [
                ('plants', p['faces']) for p in spec['plants']['candidates'].values()]:
            for mat, (first, end) in ranges.items():
                selected.update((spec[block]['cache'], mat, i) for i in range(first, end + 1))
    return selected


for relative in ('tools/District15/geometry.py', 'tools/District15/probe.py',
                 'Assets/Scripts/Tavda/TavdaQuarterMesh.cs', 'Assets/Scripts/Tavda/TavdaWorldBootstrap.cs'):
    pin(base / relative)
modules = read(quarters / 'q01_override.json')['modules']
origins = {m['cache']: m['origin_world'] for m in modules if m['cache'] != 'q01_ground.bytes'}
for alt in ['plants-strip.bytes', 'plants-gate.bytes']:
    origins[alt] = origins['q01_vegetation.bytes']
paths = {k: (details if k.startswith('plants-') else quarters) / k for k in origins}
hashes = {k: pin(p) for k, p in paths.items()}
masks = {site: mask(site) for site in sites}
shared = {s: len(masks['P31'] & masks[s]) for s in sites[1:]}
assert not any(shared.values())
fence = 'q01_static_details.bytes'
dark = 'metal_fence_dark'
assert all((fence, dark, i) not in m for m in masks.values() for first in (5466, 5546) for i in range(first, first + 10))

layers = ['glb', 'collision']
p31 = {layer: imported('P31', layer) for layer in layers}
trees = {k: sh.STRtree(projections(t)) for k, (t, _) in p31.items()}
both = np.concatenate([t for t, _ in p31.values()])
xz = both[:, :, [0, 2]]
lo, hi = xz.min((0, 1)), xz.max((0, 1))
house = hull(both)
touches = {}
for cache, path in paths.items():
    verts, groups = load_part(path)
    for mat, _, idx in groups:
        t = verts[idx, :3] + origins[cache]
        if cache == fence and mat == dark:
            west, east = t[5546:5556], t[5466:5476]
        if cache == fence and mat == 'fence_steel':
            panel = t[1056:1062]
        plan = t[:, :, [0, 2]]
        near = np.flatnonzero(((plan.min(1) <= hi) & (plan.max(1) >= lo)).all(1))
        keep = np.array([i for i in near if (cache, mat, i) not in masks['P31']], dtype=int)
        if not len(keep):
            continue
        q = projections(t[keep])
        for layer, tree in trees.items():
            a, b = tree.query(q, predicate='intersects')
            if not len(a):
                continue
            indices = keep[a]
            new, names = p31[layer]
            clearance = t[indices, :, 1].min(1) - new[b, :, 1].max(1)
            if mat == dark:
                assert cache == fence and min(indices) >= 5546 and max(indices) < 5556
                assert set(names[b]) <= {'F01', 'Y04'}
            else:
                assert mat == 'foliage_green' and layer == 'glb' and set(names[b]) == {'Y04'}
                assert min(clearance) > 0 and all((cache, mat, i) in masks['P31A'] for i in indices)
            touches[cache + '/' + mat + '/' + layer] = dict(
                faces=np.unique(indices).tolist(), components=sorted(set(names[b].tolist())),
                **({'min_y_gap_lower_bound_m': float(min(clearance))} if mat != dark else {}))
assert len(touches) == 5

gaps = {}
for site in sites[1:]:
    nearby = []
    for layer in layers:
        t, _ = imported(site, layer)
        nearby.append(hull(t))
        if site == 'P31A':
            # Only the nearest joint. All farther faces have a bounding box gap above 1 m.
            a = t[:, :, [0, 2]]
            bounds = np.array(hull(east).bounds)
            match = ((a.min(1) <= bounds[2:] + 1) & (a.max(1) >= bounds[:2] - 1)).all(1)
            d = sh.distance(projections(t[match]), hull(east)).min()
            assert 0 < d < 1
            gaps['east_post_to_P31A_' + layer] = float(d)
    gap = house.distance(sh.union_all(nearby).convex_hull)
    assert gap > 0
    gaps['combined_hull_to_' + site] = gap
for layer, tree in trees.items():
    for name, t in [('east_post', east), ('west_steel_without_post', panel)]:
        _, distances = tree.query_nearest(projections(t), return_distance=True)
        gaps[name + '_to_P31_' + layer] = float(distances.min())

# Legacy post is open at the bottom. Compute upright prism envelopes, never a PhysX volume.
solid, names = p31['collision']
post = solid[760:772]
assert set(names[760:772]) == {'F01'}
for t in (post, west):
    vertices = np.unique(t.reshape(-1, 3), axis=0)
    assert vertices.shape == (8, 3) and len(np.unique(vertices[:, 1])) == 2
    assert len(np.unique(vertices[:, [0, 2]], axis=0)) == 4
joint = hull(west).intersection(hull(post))
bottom = max(t[:, :, 1].min() for t in (post, west))
top = min(t[:, :, 1].max() for t in (post, west))
assert top > bottom and joint.area > 0 and hull(west).intersects(hull(panel))
x, z = joint.representative_point().coords[0]
old = lambda t: dict(world_bounds=[t.min((0, 1)).tolist(), t.max((0, 1)).tolist()],
                     xyz_f64_sha256=hashlib.sha256(t.astype('<f8').tobytes()).hexdigest())
data = dict(feature='274846129', epoch='2024-09', base='308c627be6149702612258d82ec5e3fb83acad2b',
            scope='World metres XYZ, yaw 0. All Q01 modules except ground. Vegetation buffers tested independently.',
            indexing='Zero-based faces within each original material. GLB collision uses importer primitive order. Stops exclusive.',
            neighboring_mask_intersection_counts=shared, plan_gaps_m=gaps, retained_projected_contacts=touches,
            west=dict(legacy_dark_5546_5556=old(west), P31_F01_collision_760_772=old(post),
                      joint_plan_m2=joint.area, y_interval_m=[bottom, top], interior_xyz=[x, (bottom + top) / 2, z],
                      prism_overlap_m3=joint.area * (top - bottom),
                      decision='Hold west join. Keep original until HQ resolves intersecting uprights and adjacent steel [1056,1062) end gap.'),
            east=dict(legacy_dark_5466_5476=old(east),
                      decision='Retain shared post once. Preserve the pale strip. Only P31A may mask tree 252.'),
            sha256=digests)
snapshot = json.dumps(data, sort_keys=True, indent=2, allow_nan=False)
if args.print:
    print(snapshot)
elif snapshot != Path(__file__).with_name('contacts.json').read_text(encoding='utf-8').strip():
    raise SystemExit('Changed courtyard evidence. Diff --print against contacts.json before assembly.')
else:
    print('P31 courtyard evidence reproduced. West joint remains on hold.')
