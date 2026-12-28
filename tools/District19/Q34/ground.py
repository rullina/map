"""Q34 desktop geometry probes. Inputs are world XYZ triangles grouped by node."""
import hashlib
import json
from math import cos, radians, sin
from pathlib import Path
import struct

import numpy as np
import shapely as sh


def surfaces(quarters):
    """Mirror TavdaQuarterMesh.Read and ReadFloor. Preserve the two different origins."""
    tile = json.loads((quarters / 'q34_override.json').read_bytes())
    part, = tile['modules']
    district = json.loads((quarters / 'district.json').read_bytes())
    assert 'Q34' in district['cells'] and part['cache'] == 'q34_ground.bytes'
    walk = np.asarray(district['walk_vertices'], '<f4').astype(float) + district['origin_world']
    faces = walk[np.asarray(district['walk_triangles']).reshape(-1, 3)]
    groups = {}
    with (quarters / part['cache']).open('rb') as f:
        magic, version, n, count = struct.unpack('<4sIII', f.read(16))
        assert (magic, version, n) == (b'Q01M', 1, part['vertices'])
        points = np.fromfile(f, '<f4', n*6).reshape(n, 6)[:, :3].astype(float) + part['origin_world']
        for _ in range(count):
            name = f.read(f.read(1)[0]).decode()
            f.read(3)
            lengths, = struct.unpack('<I', f.read(4))
            groups[name] = points[np.fromfile(f, '<u4', lengths).reshape(-1, 3)]
        assert not f.read() and sum(map(len, groups.values())) == part['triangles']
    return groups, faces, [part['origin_world'], district['origin_world']]


def nearby(tri):
    # Restrict only the barycentric search to an envelope covering the lot and cameras.
    x, _, z = tri.transpose(2, 0, 1)
    return tri[(x.min(1) <= -330) & (x.max(1) >= -390) & (z.min(1) <= -320) & (z.max(1) >= -380)]


def height(tri, xz):
    x, z = np.atleast_2d(xz).T
    out = np.full(len(x), np.nan)
    for a, b, c in tri:
        dx, dz = x-a[0], z-a[2]
        p, q = b-a, c-a
        det = p[0]*q[2] - p[2]*q[0]
        if det == 0:
            continue
        u = (dx*q[2]-dz*q[0])/det
        v = (dz*p[0]-dx*p[2])/det
        ok = (u >= -1e-9) & (v >= -1e-9) & (u+v <= 1+1e-9)
        out[ok] = a[1]+u[ok]*p[1]+v[ok]*q[1]
    if not np.isfinite(out).all():
        raise ValueError(f'Uncovered probe {np.asarray(xz)[np.isnan(out)][0]}')
    return out


def site(origin, u, v):
    # Model16/Q34/site34.py defines u along the frontage and v toward the rear.
    s, c = sin(radians(17.8)), cos(radians(17.8))
    return [origin[0]+s*u-c*(v-7.34), origin[2]-c*u-s*(v-7.34)]


def roads(groups, models):
    """Node hulls prune candidates. Final gaps use individual projected triangles."""
    result = {}
    for label, names in [('carriageway', ('gravel_road', 'paving_asphalt', 'unpaved_estimate')),
                         ('shoulder', ('road_shoulder',)), ('path', ('sidewalk_grey',))]:
        area = sh.union_all(sh.polygons(np.concatenate([groups[k] for k in names])[:, :, [0, 2]]))
        result[label] = {}
        for layer, nodes in models.items():
            candidates = []
            for name, triangles in nodes.items():
                xz = triangles[:, :, [0, 2]]
                lower = sh.distance(sh.convex_hull(sh.multipoints(xz.reshape(-1, 2))), area)
                candidates.append((lower, name, xz))
            best = float('inf')
            for bound, name, xz in sorted(candidates):
                if bound >= best:
                    break
                projected = sh.convex_hull(sh.multipoints(xz))
                distances = sh.distance(projected, area)
                i = distances.argmin()
                if distances[i] < best:
                    best = float(distances[i])
                    edge = sh.shortest_line(projected[i], area)
                    result[label][layer] = dict(node=name, gap_m=best, from_to_xz=sh.get_coordinates(edge).tolist())
    return result


def grade(tri, walk, ground):
    p = np.unique(tri.reshape(-1, 3), axis=0)
    xz = p[:, [0, 2]]
    floor = height(walk, xz)
    delta = p[:, 1]-floor
    i = delta.argmin()
    return dict(vertices=len(p), lowest_gap_m=float(delta[i]), vertex=p[i].tolist(),
                max_walk_render_abs_m=float(np.abs(height(ground, xz)-floor).max()))


def approach(origin, u, end_u, walk, gravel, solid, leaves):
    """Bound a 1.8 m tall, 0.32 m radius upright cylinder over the walk.

    Split every segment at walk triangle edges. The envelope uses the lower
    foot and higher head across each piece. Retain each candidate triangle's
    entire projection, including vertical faces. This can understate clearance.
    """
    line = sh.LineString([site(origin, u, -15), site(origin, u, 0)])
    road = line.intersection(gravel)
    assert road.geom_type == 'LineString' and 4.9 < road.length < 5.1
    path = [road.interpolate(.5, normalized=True).coords[0],
            site(origin, u, -.258), site(origin, u, 1),
            site(origin, end_u, 2.5), site(origin, end_u, 11.95)]
    edges = sh.boundary(sh.polygons(walk[:, :, [0, 2]]))
    segments = []
    for start, end in zip(path, path[1:]):
        leg = sh.LineString([start, end])
        knots = sh.get_coordinates(sh.intersection(edges, leg))
        d = np.unique(np.r_[0, sh.line_locate_point(leg, sh.points(knots)), leg.length])
        points = sh.get_coordinates(sh.line_interpolate_point(leg, d))
        segments.extend((a, b) for a, b in zip(points, points[1:]) if not np.array_equal(a, b))
    axes = sh.linestrings(segments)
    feet = height(walk, np.reshape(segments, (-1, 2))).reshape(-1, 2)
    names = np.repeat(list(solid), [len(t) for t in solid.values()])
    tri = np.concatenate(list(solid.values()))
    projected = sh.convex_hull(sh.multipoints(tri[:, :, [0, 2]]))
    overlap = ((feet.min(1)[:, None] <= tri[:, :, 1].max(1)) &
               (feet.max(1)[:, None]+1.8 >= tri[:, :, 1].min(1)))
    dist = np.where(overlap, sh.distance(axes[:, None], projected), np.inf)
    closed = sorted(set(names[dist.min(0) <= .32].tolist()))
    assert set(closed) == set(leaves), closed
    dist[:, np.isin(names, leaves)] = np.inf
    i, j = np.unravel_index(dist.argmin(), dist.shape)
    pair = sh.shortest_line(axes[i], projected[j])
    return dict(feet_xyz=[[x, y, z] for (x, z), y in zip(path, height(walk, path))],
                road_cross_section_xz=sh.get_coordinates(road).tolist(), closed_candidates=closed,
                test_only_remove=leaves, min_horizontal_margin_bound_m=float(dist[i, j]-.32),
                limiting_node=str(names[j]), axis_to_triangle_xz=sh.get_coordinates(pair).tolist())


def measure(base, source, visual, solid):
    source = Path(source)
    quarters = Path(base) / 'Assets/StreamingAssets/quarters'
    groups, faces, origins = surfaces(quarters)
    ground = nearby(np.concatenate(list(groups.values())))
    walk = nearby(faces)
    placement, = json.loads((source / 'placement.json').read_bytes())['objects']
    origin = placement['world_xyz']
    assert origin == [-363.86025, 26.0852, -347.55325] and placement['yaw'] == 0
    poses = json.loads((source / 'poses.json').read_bytes())
    assert poses['front']['eye'] == placement['front_eye'] and poses['front']['target'] == placement['target']
    cameras = {}
    for name, pose in poses.items():
        x, y, z = pose['eye']
        h = float(height(walk, [x, z])[0])
        cameras[name] = dict(eye_xyz=pose['eye'], render_y=float(height(ground, [x, z])[0]),
                             walk_y=h, eye_above_walk_m=y-h, ground_replay_xyz=[x, h+1.72, z],
                             replay_minus_source_y=h+1.72-y)
    hashes = {k: hashlib.sha256((p / k).read_bytes()).hexdigest() for p, names in (
        (quarters, ['q34_override.json', 'district.json', 'q34_ground.bytes']),
        (source, ['placement.json', 'poses.json'])) for k in names}
    models = dict(visual=visual, solid=solid)
    contacts = {k: grade(t, walk, ground) for m in models.values() for k, t in m.items()
                if k.startswith(('01 |', '10 |', '11 |', '12 |', '13 |', '14 |', '15 |',
                                 '16 |', '17 |', '18 |', '19 |', '21 |', '22 |', 'COL '))}
    gravel = sh.union_all(sh.polygons(groups['gravel_road'][:, :, [0, 2]]))
    # Exclude only nonblocking flower/grass and surface treatments on the visual overlay.
    hard = {k:v for k,v in visual.items() if not k.startswith(('20 |','21 |','23 |'))}
    routes = {}
    for name, u, end, doors, display in [
            ('wicket', 6.682, 6.42, ['COL Wicket'], '14 | Closed panel wicket'),
            ('drive', 8.6, 8.6, ['COL Double gate 1', 'COL Double gate 2'], '15 | Pale replacement pair')]:
        entry = approach(origin, u, end, walk, gravel, solid, doors)
        rendering = approach(origin, u, end, walk, gravel, hard, [display])
        assert rendering['min_horizontal_margin_bound_m'] > 0
        entry['visual_fixed'] = {k:v for k,v in rendering.items() if k not in ('feet_xyz','road_cross_section_xz')}
        routes[name] = entry
    gaps = roads(groups, models)
    assert min(p['min_horizontal_margin_bound_m'] for p in routes.values()) > 0
    assert abs(cameras['front']['replay_minus_source_y']) < .001
    assert all(p['max_walk_render_abs_m'] < .001 for p in contacts.values())
    assert all(p['gap_m'] > 0 for surface in gaps.values() for p in surface.values())
    assert all(contacts[k]['lowest_gap_m'] > 0 for k in (
        '14 | Closed panel wicket', '15 | Pale replacement pair', 'COL Wicket',
        'COL Double gate 1', 'COL Double gate 2'))
    return dict(sha256=hashes, render_walk_origins=origins, cameras=cameras,
                q34_surface_distances=gaps, vertex_contacts=contacts,
                approaches=routes, cylinder_height_radius_m=[1.8, .32])
