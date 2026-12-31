"""Audit frozen T12 envelopes without changing the district or their source pack."""
import argparse
from hashlib import sha256
import json
from math import cos, radians, sin, tan
from pathlib import Path
import re
import struct

import numpy as np
import shapely as shp

KEYS = ['T12-' + s for s in 'S1 S2 S3 W1 W2 N1 N2'.split()]
BLEND = '944f59093830d61ecca4721b2e963070c86e6ae0025436a41d9ec0165dbeabf8'
BASE = '308c627be6149702612258d82ec5e3fb83acad2b'
HERE = Path(__file__).resolve().parent
REFERENCE = HERE.parents[2] / 'docs/District19/V12/checks.json'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def check_inventory(rows, placements):
    t12 = [r for r in rows if r['owner'] == 'T12' or r['key'].startswith('T12-')]
    require(sorted(r['key'] for r in t12) == sorted(KEYS), 'T12 inventory')
    require(sorted(p['id'] for p in placements) == sorted(KEYS), 'source inventory')
    for r in t12:
        k = r['key']
        p = next(p for p in placements if p['id'] == k)
        require(r['owner'] == 'T12' and r['kind'] == 'plant' and not r['parent']
                and r['mode'] == 'outline' and r['solid'] is False
                and p['status'] == 'hold' and p['parent'] == 'Q01 QC3'
                and r['epoch'] == p['epoch'] == '2024-09-20', k + ' state')
        require(p['world_xyz'] == r['origin'] and p['scale'] == [1, 1, 1]
                and r['yaw'] == p['yaw_degrees'] == 0, k + ' transform')
        m = r['mesh']
        require(m['file'] == k + '.bytes' and p['glb'] == 'assets/' + k + '.glb'
                and 'lower' not in m and len(m['materials']) == 1
                and m['materials'][0]['leaf'] and m['materials'][0]['both']
                and m['materials'][0]['indices'] == 3*m['triangles'], k + ' mesh')
        require(sum(x['mesh']['file'] == m['file'] for x in rows) == 1, k + ' reuse')


def points(details, row):
    m = row['mesh']
    data = (details / m['file']).read_bytes()
    require(sha256(data).hexdigest() == m['sha256'], m['file'])
    tag, n, size, batches = struct.unpack_from('<4sIII', data)
    require((tag, n, size, batches) == (b'TVD1', m['vertices'], 3*m['triangles'],
                                        len(m['materials'])), 'TVD1 header')
    pos = np.ndarray((n, 3), '<f4', data, 16, (36, 4)).astype(float)
    idx = np.frombuffer(data, '<u4', offset=16 + n*36)
    require(len(idx) == size and idx.max() < n and np.isfinite(pos).all(), 'TVD1 body')
    require(np.array_equal(pos.min(0), m['low']) and np.array_equal(pos.max(0), m['high']),
            'cache extents')
    a = radians(row['yaw'])
    return pos[np.unique(idx)] @ np.array([[cos(a), 0, -sin(a)], [0, 1, 0],
                                           [sin(a), 0, cos(a)]]) + row['origin']


def surfaces(folder, key):
    spec = read(folder / (key + '_override.json'))
    ground = next(m for m in spec['modules'] if m['cache'] == spec['terrain'])
    origin = ground['origin_world']
    walk = np.array(spec['walk_vertices']) + origin
    walk = walk[np.array(spec['walk_triangles']).reshape(-1, 3)]
    with (folder / ground['cache']).open('rb') as f:
        tag, version, n, count = struct.unpack('<4siii', f.read(16))
        require((tag, version, n) == (b'Q01M', 1, ground['vertices']), key)
        vertices = np.fromfile(f, '<f4', n*6).reshape(n, 6)[:, :3] + origin
        faces = []
        for _ in range(count):
            name = f.read(f.read(1)[0]).decode('ascii')
            f.read(3)
            size = struct.unpack('<i', f.read(4))[0]
            ids = np.fromfile(f, '<u4', size).reshape(-1, 3)
            if name not in ('road_worn', 'paint_crossing', 'paint_yellow'):
                faces.append(vertices[ids])
        require(not f.read(), key + ' trailing bytes')
    return walk, np.concatenate(faces)


def sample(tris, xz):
    """Barycentric Y on all faces overlapping the queried box. Reject missing or conflicting hits."""
    plan = tris[:, :, ::2]
    near = ((plan.min(1) <= xz.max(0)) & (plan.max(1) >= xz.min(0))).all(1)
    faces = tris[near]
    y = np.full(len(xz), np.nan)
    box = shp.box(*xz.min(0), *xz.max(0))
    top = -np.inf
    for a, b, c in faces:
        u, v = b - a, c - a
        det = u[0]*v[2] - u[2]*v[0]
        if abs(det) < 1e-12:
            continue
        clip = shp.Polygon([a[::2], b[::2], c[::2]]).intersection(box)
        if clip.is_empty:
            continue
        # A linear plane reaches its maximum at a vertex of the clipped polygon.
        dx, dz = (shp.get_coordinates(clip) - a[::2]).T
        high = a[1] + (u[1]*(dx*v[2]-dz*v[0]) + v[1]*(dz*u[0]-dx*u[2]))/det
        top = max(top, high.max())
        x, z = (xz - a[::2]).T
        s, t = (x*v[2] - z*v[0])/det, (z*u[0] - x*u[2])/det
        hit = (s >= -1e-8) & (t >= -1e-8) & (s+t <= 1+1e-8)
        h = a[1] + u[1]*s[hit] + v[1]*t[hit]
        require(not np.any(np.abs(y[hit] - h) > .001), 'conflicting terrain')
        y[hit] = h
    require(np.isfinite(y).all(), 'terrain coverage')
    return y, top


# June 2019 T02 pass 2. Relative C and B camera positions in the 57 facade frame.
# Refit with expanded and contracted facade ends. Rows include seven tips and one opening.
FITS = [
    ((8.40369751, -24.73794825), (21.33573552, -23.49495210)),
    ((8.17225329, -24.12865962), (20.53707155, -22.73510149)),
    ((8.65010568, -25.38509274), (22.20066091, -24.31614219)),
]
PICKS = dict(L=(541,136,488,304), P=(604,139,582,296), M=(694,169,661,319),
             R=(794,209,757,343), E=(831,307,814,457), T=(942,386,839,503),
             Gap=(649,268,649,412), R2=(824,245,815,384))


def ray(pixel, heading, vfov, pitch):
    u, v = (np.array(pixel) - [640, 360]) * [1, -1] * tan(radians(vfov/2))/360
    h, p = radians(heading), radians(pitch)
    d = cos(p) - v*sin(p)
    return np.array([d*sin(h) + u*cos(h), -d*cos(h) + u*sin(h)])


def stereo(parent):
    a = radians(-parent['yaw_y_deg'])
    frame = np.array([[cos(a), sin(a)], [sin(a), -cos(a)]])
    pairs = []
    for fit in FITS:
        c, b = np.array(fit) @ frame + parent['origin_world'][::2]
        result = {}
        for key, xy in PICKS.items():
            dc = ray(xy[:2], 14, 13, .2)
            db = ray(xy[2:], 348, 12, 3.3)
            depth = np.linalg.solve(np.column_stack((dc, -db)), b - c)
            require(min(depth) > 0, 'landmark behind camera')
            result[key] = (c + depth[0]*dc).round(5).tolist()
        pairs.append(result)
    return pairs


def check_selection(runtime, school):
    # The archive has no SchoolLook. Its successor adds one parking object in frame 2.
    token = r'"(?:\\.|[^"\\])*"|//[^\n]*|/\*.*?\*/'
    code = re.sub(token, lambda m: ' ' if m[0].startswith('/') else m[0], runtime, flags=re.S)
    code = ' '.join(line.strip() for line in code.splitlines())
    visible = 'Matches(mode)'
    if school:
        visible = ('(Matches(mode) || (SchoolLook.Active && Current==2 && '
                   'mode=="parking" && obj.name=="parking-clear"))')
    for rule in ('case "outline": return Current==6;',
                 f'foreach (var (obj,mode) in additions) obj.SetActive(enabled && {visible});',
                 '"Aerial study only  /  Unsupported crowns and western shrub"'):
        require(code.count(rule) == 1, 'recheck frame selection')


def audit(root, sources=None):
    stream = root / 'Assets/StreamingAssets'
    details = stream / 'Details'
    docs = root / 'docs/District15/Sources'
    rows = read(details / 'index.json')['objects']
    placement = read(docs / 'T12/placement.json')
    check_inventory(rows, placement)
    scripts = root / 'Assets/Scripts/Tavda'
    check_selection((scripts / 'TavdaStudies.cs').read_text(encoding='utf8'),
                    (scripts / 'SchoolLook.cs').is_file())
    if sources:
        require(digest(sources / 'T12/T12.blend') == BLEND, 'editable source')
        require(read(sources / 'T12/placement.json') == placement, 'local placement')
    parent = read(docs / 'T02/placements.json')['parents']['274846201']
    hits = stereo(parent)
    if sources:
        matched = read(sources / 'T02/pass2/correspondences.json')
        for key, xz in hits[0].items():
            require(np.linalg.norm(np.array(xz) - matched[key]['world'][::2]) < .0001,
                    'stereo replay ' + key)
    tips = np.array([p for h in hits for k, p in h.items() if k != 'Gap'])
    marks = shp.multipoints(tips).convex_hull
    lookup = {r['key']: r for r in rows}
    neighbors = {}
    for key in ('T02-E03', 'T02-N01', 'T02-N02', 'T02-SM1'):
        p = points(details, lookup[key])
        neighbors[key] = shp.multipoints(p[:, ::2]).convex_hull
    terrain = [np.concatenate(pair) for pair in zip(*(surfaces(stream / 'quarters', k)
                                                     for k in ('q01', 'q02')))]
    out, plot = [], {}
    for key in KEYS:
        row = lookup[key]
        m = row['mesh']
        if sources:
            require(digest(sources / 'T12/assets' / (key+'.glb')) == m['source'], key + ' GLB')
        pts = points(details, row)
        origin = row['origin']
        xz = np.vstack([origin[::2], pts[:, ::2]])
        (walk, top_w), (ground, top_g) = [sample(t, xz) for t in terrain]
        delta = np.max(abs(walk-ground))
        require(delta < .001 and abs(ground[0] - origin[1]) < .001, key + ' terrain')
        gap = pts[:, 1] - ground[1:]
        # A lower bound over entire triangles, including interiors between sampled vertices.
        lower = pts[:, 1].min() - max(top_g, top_w)
        require(lower > 0, key + ' needs a closer surface test')
        south = int(np.sum(pts[:, 2] >= -206))
        require((south > 0) == (key == 'T12-S3'), key + ' seam')
        hull = shp.multipoints(pts[:, ::2]).convex_hull
        distances = {k: round(hull.distance(h), 4) for k, h in neighbors.items()}
        require(min(distances.values()) > 0 and hull.disjoint(marks), key + ' review matches')
        plot[key] = (pts, gap)
        out.append(dict(id=key, epoch=row['epoch'], origin_xyz_m=origin, yaw_deg=0,
                        support_id=None, stem_base_xyz_m=None, disposition='hold',
                        glb_sha256=m['source'], tvd1_sha256=m['sha256'],
                        vertices=len(pts), triangles=m['triangles'], q02_vertices=south,
                        q02_overhang_m=round(max(0., float(pts[:, 2].max()+206)), 5),
                        pivot_minus_surface_m=round(float(origin[1]-ground[0]), 7),
                        max_walk_surface_delta_m=round(float(delta), 7),
                        min_vertex_gap_m=round(float(gap.min()), 5),
                        all_faces_gap_lower_bound_m=round(float(lower), 5),
                        gate_tip_hull_distance_m=round(hull.distance(marks), 4),
                        other_hull_distances_m=distances))
    return dict(revision=BASE, editable_source='T12/T12.blend', blend_sha256=BLEND,
                selection=dict(mode='outline', enabled_frame=6, solid=False),
                june_2019_gate_xz_fits_m=hits, crowns=out), plot


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--sources', type=Path, help='Optional read-only Tavda-Map archive root')
    parser.add_argument('--output', type=Path, help='Write a separate report and chart to this directory')
    args = parser.parse_args()
    report, plot = audit(args.root, args.sources)
    if args.output:
        from chart import chart
        args.output.mkdir(exist_ok=True, parents=True)
        (args.output / 'checks.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf8')
        chart(plot, report['crowns'], args.output / 'clearance.png')
    else:
        require(report == read(REFERENCE), 'result changed since District 19 review')
    print('PASS', len(report['crowns']), 'diagnostics,',
          sum(r['triangles'] for r in report['crowns']), 'triangles. All held.')


if __name__ == '__main__':
    main()
