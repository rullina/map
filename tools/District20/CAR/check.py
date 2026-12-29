"""Read-only S24 checks. Run from the integrated checkout with WHEEL and CARQA."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import json
import sys
import numpy as np

TOOLS = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(TOOLS), str(TOOLS/'District15')]
from District20.CAR.body import END, PAINT, PROFILES, build_body
from District20.CAR.parking import inputs
from District20.CARQA.check_car_body import check_body, edge_topology
from common import ROOT, read
from geometry import TARGET


def require(condition, why):
    if not condition:
        raise ValueError(why)


def inspect(rec, raw, mesh):
    parts = list(build_body(rec))
    key = rec['id']
    require(len(parts) == 5 and all(not m['both'] and m['cutoff'] == 0 for m, v, i in parts), key)
    # Compare exported body streams and material boundaries to the authored
    # components. The WHEEL owner checks its own two trailing streams.
    vertex_offset, index_offset = 16, 16+36*mesh['vertices']
    base = 0
    for (mat, vertices, indices), saved in zip(parts, mesh['materials'], strict=False):
        require(saved == dict(mat, indices=indices.size, leaf=False), key+' finish')
        require(raw[vertex_offset:vertex_offset+vertices.nbytes] == vertices.tobytes(), key+' vertex stream')
        require(raw[index_offset:index_offset+indices.size*4] == (indices+base).astype('<u4').tobytes(),
                key+' index stream')
        vertex_offset += vertices.nbytes
        index_offset += indices.size*4
        base += len(vertices)
    require(len(mesh['materials']) == 7 and {m['name'] for m in mesh['materials'][5:]} ==
            {'V01_rubber', 'V01_unresolved_disc'}, key+' visual roles')
    paint = bytes.fromhex(PAINT[rec['tone']])
    require((parts[0][1]['color'] == [*paint, 255]).all(), key+' paint')
    tri = np.vstack([v['pos'][i] for m, v, i in parts]).astype(float)
    L, W = rec['length'], rec['width']
    lo, hi = tri.min((0, 1)), tri.max((0, 1))
    expected = [[-W/2, .166, -L/2], [W/2, PROFILES[key][8], L/2]]
    require(np.max(np.abs(np.array([lo, hi])-expected)) < 1e-6, key+' dimensions')
    a, b, c = tri.transpose(1, 0, 2)
    cross = np.cross(b-a, c-a)
    cap = np.abs(tri[:, :, 2]).min(1) >= L*END-1e-6
    require((cross[cap, 2]*a[cap, 2] > 0).all(), key+' folded fascia')
    require((np.linalg.norm(cross, axis=1) > 1e-7).all(), key+' sliver')
    # Reflection reverses winding. Reverse corner order to restore exterior faces.
    reflected = tri[:, ::-1]*[-1, 1, 1]
    x, y, z = reflected.transpose(1, 0, 2)
    require(np.allclose(np.cross(y-x, z-x), cross*[-1, 1, 1]), key+' mirrored winding')
    # Bound the outer wheel envelope with projected line segments on the arch
    # return. The backing wall at W/2-.265 is deliberately behind the tire.
    clearances = []
    for wheel in rec['wheels']:
        s = np.sign(wheel['x'])
        p = tri.copy()
        p[:, :, 0] *= s
        p[:, :, 1] -= .305+wheel['base']
        p[:, :, 2] += wheel['y']
        outer = p[:, :, 0].max(1) >= abs(wheel['x'])-.097
        rim = p[outer & (np.abs(p[:, :, 2]).min(1) < .44), :, 1:]
        delta = np.roll(rim, -1, axis=1)-rim
        t = np.clip(-(rim*delta).sum(2)/np.maximum((delta**2).sum(2), 1e-16), 0, 1)
        clearance = np.linalg.norm(rim+delta*t[:, :, None], axis=2).min()-.305
        require(clearance > .034, key+' arch return')
        clearances.append(float(clearance))
        # Intersect a horizontal axle ray with the backing-wall triangles.
        yz = p[:, :, 1:]
        u, v, w = yz.transpose(1, 0, 2)
        areas = np.stack([v[:, 0]*w[:, 1]-v[:, 1]*w[:, 0],
                          w[:, 0]*u[:, 1]-w[:, 1]*u[:, 0],
                          u[:, 0]*v[:, 1]-u[:, 1]*v[:, 0]], axis=1)
        det = areas.sum(axis=1)
        hit = (abs(det) > 1e-12) & (areas*det[:, None] >= -1e-16).all(axis=1)
        wall = (areas[hit]*p[hit, :, 0]).sum(axis=1)/det[hit]
        require(abs(wall.max()-(abs(wheel['x'])-.145)-.007) < 1e-6, key+' hub seating')
    panes = parts[1][1]['pos'][parts[1][2]]
    _, welded = np.unique(panes.reshape(-1, 3), axis=0, return_inverse=True)
    require(len(edge_topology(welded.reshape(-1, 3))[0]) == 6, key+' pane and post separation')
    glass = panes.mean(axis=1)
    require(all((glass[:, 0]*s > W*.30).any() and (glass[:, 2]*s > .15*L).any()
                for s in (-1, 1)), key+' glass coverage')
    return dict(body_faces=len(tri), min_arch_edge_margin_m=round(min(clearances), 6))


def verify(objects, load, root=ROOT, details=TARGET):
    results = {}
    for rec, obj, legacy in inputs(objects, root, details):
        key, mesh = rec['id'], obj['mesh']
        require(obj.get('collision') == legacy and mesh['file'] == key+'-visual.bytes', key+' routing')
        raw = load(mesh['file'])
        report = inspect(rec, raw, mesh)
        qa = check_body(raw, mesh)
        require(not qa['issues'] and qa['body_triangles'] == report['body_faces']
                and qa['excluded_triangles'] > 0 and qa['signed_volumes_m3'][0] > 0,
                (key, qa))
        require(mesh['opposed'] == mesh['degenerate'] == 0, key+' export')
        binding = json.dumps([mesh['sha256'], mesh['materials']], sort_keys=True, separators=(',', ':'))
        report.update(binding_sha256=sha256(binding.encode()).hexdigest(),
                      visual_sha256=sha256(raw).hexdigest(), visual_faces=mesh['triangles'],
                      glass_faces=qa['glazing_triangles'], volume_m3=round(qa['signed_volumes_m3'][0], 6))
        results[key] = report

    for k, value in (('yaw', 0), ('solid', False), ('epoch', '2021-04-15'), ('mode', 'edge')):
        changed = deepcopy([o for o in objects if o['owner'] == 'V01'])
        next(o for o in changed if o['key'] == 'V01-06')[k] = value
        try:
            inputs(changed, root, details)
        except ValueError:
            continue
        raise AssertionError('Override accepted '+k)
    for override in ({'id': 'V01-07'}, {'capture': '2021-04-15'}):
        try:
            list(build_body(dict(rec, **override)))
        except ValueError:
            continue
        raise AssertionError('Out-of-scope profile accepted')
    return results


if __name__ == '__main__':
    result = verify(read(TARGET/'index.json')['objects'], lambda name: (TARGET/name).read_bytes())
    print(json.dumps(result, indent=2, sort_keys=True))
    expected = read(ROOT/'docs/District20/CAR/results.json')
    require(result == expected, 'Review regenerated TVD1 bytes and material bindings')
