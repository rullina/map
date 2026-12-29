"""Read-only Q16 regression checks, including a bridged crossing and a raised slab."""
from collections import Counter
import json

import numpy as np
import shapely as geo

import kerb

from crossing import _street
import entrance as park


def check_closed(xyz, faces):
    edges = Counter((i, j) for face in faces for i, j in zip(face, np.roll(face, -1)))
    assert all(n == edges[j, i] == 1 for (i, j), n in edges.items()), 'open strip'
    assert len(xyz) - len(edges)//2 + len(faces) == 4, 'expected two closed solids'
    p = xyz[faces]
    a, b, c = p.transpose(1, 0, 2)
    normals = np.cross(b-a, c-a)
    assert np.all(np.linalg.norm(normals, axis=1) > 1e-7)
    for west in (True, False):
        mask = (a[:, 0] < park.CURB[0]) == west
        assert np.sum((a[mask]-a[mask].mean(0))*normals[mask]) > 0, 'inverted winding'


def clearance(xyz, faces):
    # Use every projected face including inward corners and sloping ends.
    footprint = geo.union_all(geo.polygons(xyz[faces, ::2])).buffer(0)
    paths = [geo.LineString(w['xz']) for w in park.PLAN['Q16']
             if w['id'] in (145117955, 129401812, 275868778)]
    assert len(paths) == 3
    distance = min(p.distance(footprint) for p in paths)
    assert distance > 1.2, 'crossing blocked'
    assert len(footprint.geoms) == 2
    west, east = sorted(footprint.geoms, key=lambda p: p.centroid.x)
    assert west.distance(east) > 4.799
    return distance, west.distance(east)


def roof(tris):
    a, b, c = tris.transpose(1, 0, 2)
    normal = np.cross(b-a, c-a)
    # Ignore near-vertical end caps after float32 packing.
    return tris[normal[:, 1] > .5*np.linalg.norm(normal, axis=1)]


def gap(support, visible):
    # The height difference on each planar overlap is affine. Its extrema
    # occur at polygon vertices including diagonal and ramp intersections.
    a, b = roof(support), roof(visible)
    pa, pb = (geo.polygons(q[:, :, ::2]) for q in (a, b))
    i, j = geo.STRtree(pa).query(pb, predicate='intersects')
    cuts = geo.intersection(pb[i], pa[j])
    assert abs(geo.area(cuts).sum()-geo.area(pa).sum()) < .00012, 'uncovered tread'
    xz, k = geo.get_coordinates(cuts, return_index=True)
    def y(tris, ids):
        matrix = np.concatenate([tris[:, :, ::2], np.ones((*tris.shape[:2], 1))], axis=2)
        coeff = np.linalg.solve(matrix, tris[:, :, 1:2])[:, :, 0]
        return (np.column_stack([xz, np.ones(len(k))])*coeff[ids[k]]).sum(1)
    error = abs(y(b, i)-y(a, j)).max()
    assert error <= .0011, 'support gap'
    return error


def reject(message, fn, *args):
    try:
        fn(*args)
    except AssertionError as error:
        assert str(error) == message, error
    else:
        raise AssertionError('missed negative case: '+message)


def test():
    _, _, asphalt = _street()
    reference = geo.union_all(geo.polygons(asphalt[:, :, ::2])).boundary
    assert reference.distance(geo.Point(park.CURB)) < .0001
    xyz, faces = kerb.collider()
    check_closed(xyz, faces)
    axis, opening = clearance(xyz, faces)
    reject('crossing blocked', clearance, xyz, np.vstack([faces, [0, 2, 222]]))
    reject('open strip', check_closed, xyz, faces[:-1])
    offset = 0
    deviation = 0.
    low = 1.
    for sign, end in ((-1, 31.4), (1, 17.4)):
        p = park.unit(park.ROAD[2+sign]-park.ROAD[2])
        normal = sign*np.array([p[1], -p[0]])
        ns = int(round(end-2.4))+8
        r = xyz[offset:offset+ns*6].reshape(-1, 6, 3)
        offset += ns*6
        s = (r[:, 0, ::2]-park.CURB) @ p
        assert np.allclose(s[[0, -1]], [2.4, end], rtol=0, atol=1e-9)
        assert np.allclose((r[:, :, ::2]-park.CURB) @ normal,
                           [.0085, .0085, .0155, .1465, .1535, .1535], rtol=0, atol=1e-9)
        for t, ring in zip(s, r):
            edge = park.CURB + p*t
            deviation = max(deviation, reference.distance(geo.Point(edge)))
            assert np.allclose(ring[2:4, 1]-ring[[1, 4], 1], .0034, rtol=0, atol=1e-9)
            rise = ring[2:4, 1] - park.base(edge)[1]
            assert np.allclose(rise, .004+.136*min(t-2.4, 1)**2*(3-2*min(t-2.4, 1)))
        for a, b in zip(r, r[1:]):
            for d in np.linspace(0, 1, 21):
                for v in (a+(b-a)*d)[[0, 5]]:
                    low = min(low, park.base(v[::2])[1]-v[1])
    assert offset == len(xyz) and low >= .02 and deviation < .0001
    mesh = park.Mesh()
    kerb.visual(mesh)
    v, f = np.concatenate(mesh.parts), np.concatenate(mesh.groups[park.STONE])
    park.validate(v, f, True)
    visual = v['pos'].astype(float)+park.ORIGIN
    clearance(visual, f)
    top_gap = gap(xyz[faces], visual[f])
    reject('support gap', gap, xyz[faces], visual[f]+np.array([0, .011, 0]))
    # Unity reads local float32 values from JSON, while the visible mesh uses TVD1.
    doc = json.loads((park.DATA/(park.NAME+'.json')).read_bytes())
    raw = [[p[k] for k in 'xyz'] for p in doc['kerbVertices']]
    loaded = np.asarray(raw, dtype='<f4').astype(float)+doc['origin']
    assert np.array_equal(faces.ravel(), doc['kerbFaces'])
    assert np.allclose(xyz, loaded, rtol=0, atol=3e-6), 'kerb serialization changed'
    check_closed(loaded, faces)
    clearance(loaded, faces)
    # SupportedHeight must accept both ramp bevels while excluding vertical sides and caps.
    for points in (loaded, loaded.astype('<f4').astype(float)):
        a, b, c = points[faces].transpose(1, 0, 2)
        normals = np.cross(b-a, c-a)
        ny = normals[:, 1] / np.linalg.norm(normals, axis=1)
        assert (ny > .87).sum() == 348 and (ny[ny <= .87] < .01).all(), 'bevel support'
    top_gap = max(top_gap, gap(loaded[faces], visual[f]))
    print(f'PASS collider {len(xyz)}v/{len(faces)}t, STONE {len(f)}t, gap {opening:.6f}m, '
          f'path {axis:.6f}m, grade embed {low*1000:.4f}mm, asphalt edge delta {deviation*1000:.5f}mm, '
          f'max roof error {top_gap*1000:.5f}mm, 3 negatives rejected')


if __name__ == '__main__':
    test()
