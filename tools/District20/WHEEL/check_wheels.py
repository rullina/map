"""Read-only replay. Pass the pinned or joined Map root. Redirect stdout for CSV evidence."""
import csv
import hashlib
import json
import math
from pathlib import Path
import sys

import numpy as np
from shapely import Polygon, box, union_all

HERE = Path(__file__).resolve().parent
MM = .001
EPS = 2e-6


def read(path):
    return json.loads(path.read_bytes())


def check_inputs(root, fixture=None):
    # Only the joined fixture can replace these four pins. Check the relevant
    # register and origins separately so unrelated studies may change.
    replacements = {}
    if fixture:
        quarters = root/'Assets/StreamingAssets/quarters'
        origins = fixture['origins']
        rows = [v for v in read(quarters/'q01_override.json')['modules'] if v['cache'] in origins]
        assert len(rows) == 2 and {v['cache']: v['origin_world'] for v in rows} == origins
        replacements = {'tools/District15/geometry.py': fixture['geometry'],
                        'Assets/StreamingAssets/quarters/district.json': fixture['district']}
    for line in (HERE/'sources.sha256').read_text().splitlines():
        expected, path = line.split('  ')
        if fixture and path in ('Assets/StreamingAssets/Details/index.json',
                                'Assets/StreamingAssets/quarters/q01_override.json'):
            continue
        expected = replacements.get(path, expected)
        raw = (root/path).read_bytes()
        if not path.endswith('.bytes'):
            raw = raw.replace(b'\r\n', b'\n')
        assert hashlib.sha256(raw).hexdigest() == expected, f'Changed input {path}'


def meshes(q):
    from probe import load_part
    config = read(q/'q01_override.json')
    origin = {v['cache']: v['origin_world'] for v in config['modules']}
    render, labels = [], []
    for name in ('q01_ground.bytes', 'q01_roads_seams_nw.bytes'):
        v, groups = load_part(q/name)
        for mat, _, idx in groups:
            render.append(v[idx, :3].astype(float) + origin[name])
            labels.extend([mat]*len(idx))
    district = read(q/'district.json')
    points = np.asarray(district['walk_vertices'], '<f4').astype(float) + district['origin_world']
    walk = points[np.asarray(district['walk_triangles']).reshape(-1, 3)]
    return [(np.vstack(render), np.asarray(labels)), (walk, None)]


def grade_bounds(mesh, points):
    """Enclose Y over the whole XZ box. A plane attains extrema at clipped corners."""
    terrain, labels = mesh
    xz = terrain[:, :, ::2]
    lo, hi = points[:, ::2].min(0), points[:, ::2].max(0)
    region = box(*lo, *hi)
    hits = ((xz.min(1) <= hi) & (xz.max(1) >= lo)).all(1)
    covered, levels = [], []
    for i in np.flatnonzero(hits):
        poly = Polygon(xz[i]).intersection(region)
        if poly.area == 0:
            continue
        if labels is not None:
            assert labels[i] == 'gravel_road', labels[i]
        covered.append(poly)
        plane = np.linalg.solve(xz[i, 1:] - xz[i, 0], terrain[i, 1:, 1] - terrain[i, 0, 1])
        levels.extend(terrain[i, 0, 1] + (np.asarray(poly.exterior.coords)-xz[i, 0]) @ plane)
    assert covered and region.difference(union_all(covered)).area < 1.e-10, 'Missing ground'
    return min(levels), max(levels)


def check_contact(patch, bounds):
    for low, high in bounds:
        assert patch.min()-high > -MM and patch.max()-low < MM, 'Contact outside 1 mm'


def closed(tri):
    points, ids = np.unique(tri.reshape(-1, 3), axis=0, return_inverse=True)
    ids = ids.reshape(-1, 3)
    n = len(points)
    edges = np.column_stack((ids.ravel(), np.roll(ids, -1, axis=1).ravel()))
    a, b = edges.T
    directed = np.sort(a*n+b)
    assert np.all(np.diff(directed)>0) and np.array_equal(directed, np.sort(b*n+a))
    assert n - len(edges)//2 + len(tri) == 2
    a, b, c = (tri-points.mean(0)).transpose(1, 0, 2)
    assert np.sum(a*np.cross(b, c)) > 0, 'Inside-out wheel'
    return points


def validate(batches):
    from geometry import LAYOUT
    assert [m['name'] for m, _, _ in batches] == ['V01_rubber', 'V01_unresolved_disc']
    digest = hashlib.sha256()
    groups = []
    for mat, v, idx in batches:
        assert v.dtype == LAYOUT and idx.shape[1] == 3 and 0 <= idx.min() <= idx.max() < len(v)
        assert not any(mat[k] for k in ('albedo', 'normal', 'cutoff', 'both'))
        assert np.all(v['color'][:, 3] == 255) and np.isfinite(v['uv']).all()
        assert np.isfinite(v['pos']).all() and np.max(abs(np.linalg.norm(v['norm'], axis=1)-1)) < EPS
        tri = v['pos'][idx].astype(float)
        a, b, c = tri.transpose(1, 0, 2)
        cross = np.cross(b-a, c-a)
        assert np.all(np.linalg.norm(cross, axis=1)>1e-12)
        assert np.all(np.sum(cross[:, None, :]*v['norm'][idx], axis=2)>0)
        digest.update(json.dumps(mat, sort_keys=True).encode())
        digest.update(v.tobytes())
        digest.update(idx.astype('<u4').tobytes())
        groups.append(np.split(tri, 4))
    return digest.hexdigest(), list(zip(*groups))


def rotation(degrees):
    a = math.radians(degrees)
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, -s], [0, 1, 0], [s, 0, c]])


def check_pose(patch, station):
    assert np.max(abs(patch.mean(0) - station['unity_xyz'])) < EPS, 'Wrong wheel station'


def rejected(fn, *args):
    try:
        fn(*args)
    except (AssertionError, ValueError):
        return
    raise AssertionError(f'Negative control passed {fn.__name__}')


def measure(record, station, parts, terrain, controls):
    tire, metal = parts
    tri = np.vstack(parts)
    points = closed(tri)
    x, base, z = station['x'], station['base'], -station['y']
    center = [x, base+.305, z]
    shape = tire.reshape(-1, 3)-center
    extent = [.097, .305, .305]
    assert np.max(abs(shape.max(0)-extent)) < EPS and np.max(abs(shape.min(0)+extent)) < EPS
    assert np.linalg.norm(shape[:, 1:], axis=1).max() < .307
    tip = np.min(metal[:, :, 0]*np.sign(x))
    assert abs(abs(x)-tip-.145) < EPS and abs(record['width']/2-.265-tip-.007) < EPS
    assert np.abs(points[:, 0]).max() < record['width']/2
    low = points[:, 1].min()
    patch = points[points[:, 1] < low+EPS]
    faces = tire[np.all(tire[:, :, 1] < low+EPS, axis=1)]
    a, b, c = faces.transpose(1, 0, 2)
    area = -np.cross(b-a, c-a)[:, 1].sum()/2
    assert len(patch) == 18 and len(faces) == 12 and .0055 < area < .0057
    assert np.max(abs(patch.mean(0)-[x, base, z])) < EPS
    rot, origin = rotation(record['unity_yaw_deg']), record['unity_xyz']
    world = points@rot+origin
    contact = patch@rot+origin
    check_pose(contact, station)
    bounds = [grade_bounds(mesh, world) for mesh in terrain]
    check_contact(contact[:, 1], bounds)
    if controls:
        rejected(check_contact, contact[:, 1]+.002, bounds)
        rejected(check_contact, contact[:, 1]-.002, bounds)
        rejected(check_pose, patch@rot@rot+origin, station)
        rejected(closed, tri[:-1])
        rejected(closed, tri[:, ::-1])
        flipped = tri.copy()
        flipped[0] = flipped[0, ::-1]
        rejected(closed, flipped)
    return [f'{x:.7f}' for x in contact.mean(0)] + [len(patch), f'{area*1e6:.2f}'] + [
        f'{(low+origin[1]-height)*1000:.6f}' for pair in bounds for height in reversed(pair)]


def main(root, mode=None):
    if not __debug__:
        raise RuntimeError('Run without -O')
    stream = root/'Assets/StreamingAssets'
    cells = read(stream/'quarters/district.json')['cells']
    use_joined = mode == '--joined' or (mode is None and len(cells) == 25)
    fixture = read(HERE/'joined.json') if use_joined else None
    if use_joined:
        assert fixture and len(cells) == len(set(cells)) == 25 and 'Q32' in cells
    check_inputs(root, fixture)
    sys.path[:0] = [str(HERE.parents[1]), str(root/'tools/District15')]
    from District20.WHEEL.wheels import build_wheels
    records = {s['id']: s for s in read(root/'docs/District15/Sources/V01/placement.json')['objects']}
    objects = read(stream/'Details/index.json')['objects']
    vehicles = {s['key']: s for s in objects if s['owner']=='V01'}
    ids = [f'V01-{i:02d}' for i in range(1, 7)]
    assert sorted(k for k, v in vehicles.items() if v['mode']=='parking') == ids
    assert vehicles['V01-07']['mode'] == 'edge'
    extra = []
    if use_joined:
        from District20.WHEEL import joined
        assert sorted(fixture['cars']) == ids
        joined.inventory(objects, fixture)
        changed = [dict(vehicles[k]) for k in ids+['V01-07']]
        changed[0]['collision'] = changed[1]['collision']
        rejected(joined.inventory, changed, fixture)
        extra = ['solid_render_low_mm', 'solid_render_high_mm', 'solid_walk_low_mm', 'solid_walk_high_mm']
    rejected(build_wheels, records['V01-07'])
    rejected(build_wheels, dict(records[ids[0]], capture='2019-06'))
    rejected(build_wheels, dict(records[ids[0]], evidence='unknown'))
    rejected(build_wheels, dict(records[ids[0]], scale=[1, 1, 2]))
    rejected(build_wheels, dict(records[ids[0]], wheels=[]))
    terrain = meshes(stream/'quarters')
    out = csv.writer(sys.stdout, lineterminator='\n')
    out.writerow(['id', 'station', 'world_x_m', 'world_y_m', 'world_z_m', 'patch_vertices',
                  'area_mm2', 'render_gap_low_mm', 'render_gap_high_mm', 'walk_gap_low_mm',
                  'walk_gap_high_mm', 'car_batch_sha256', *extra])
    for key in ids:
        record, item = records[key], vehicles[key]
        assert item['origin'] == record['unity_xyz'] and item['yaw'] == record['unity_yaw_deg']
        assert item['epoch'] == record['capture'] == '2024-09-20'
        generated = build_wheels(record)
        digest, wheels = validate(generated)
        assert digest == validate(build_wheels(record))[0], 'Non-deterministic wheel output'
        if use_joined:
            actual, solid = joined.installed(stream/'Details', item, generated, rejected)
            _, wheels = validate(actual)
        for i, (station, parts) in enumerate(zip(record['wheels'], wheels, strict=True)):
            result = measure(record, station, parts, terrain, key==ids[0] and i==0)
            gaps = []
            if use_joined:
                world, support = joined.solid_patch(solid, station, parts[0], rotation(item['yaw']), item['origin'])
                check_pose(support, station)
                limits = [grade_bounds(mesh, world) for mesh in terrain]
                check_contact(support[:, 1], limits)
                gaps = [f'{(support[:, 1].min()-h)*1000:.6f}' for pair in limits for h in reversed(pair)]
            out.writerow([key, i, *result, digest, *gaps])
    if use_joined:
        print('PASS | 25 cells, six installed visuals, 24 visual and 24 solid contacts, 15 controls', file=sys.stderr)
    else:
        print('PASS | six records, 24 wheels, two runs, eleven negative controls', file=sys.stderr)


if __name__ == '__main__':
    if len(sys.argv) not in (2, 3) or (len(sys.argv) == 3 and sys.argv[2] not in ('--pinned', '--joined')):
        raise SystemExit('usage: check_wheels.py ROOT [--pinned | --joined]')
    main(Path(sys.argv[1]).resolve(), sys.argv[2] if len(sys.argv) == 3 else None)
