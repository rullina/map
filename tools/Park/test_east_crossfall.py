"""Q16 at ГПКиО, 3–6 m along the east kerb. Model slopes only, no drainage prediction."""
from itertools import product
import json

import numpy as np
import shapely as geo

from crossing import _street
import entrance as park
from entrance import require
from ground import ORIGINS

START, END = 3., 6.
WIDTH = 7.5  # way 172869995, checked by _street
EDGE_TOL = .0001  # same 0.1 mm edge check as test_kerb


def strip(uv):
    """Clip all asphalt faces, including both sides of each internal diagonal."""
    window = geo.box(START, -WIDTH-.01, END, .01)
    faces = geo.polygons(uv)
    ids = np.flatnonzero(geo.intersects(faces, window))
    require(len(ids) and geo.is_valid(faces[ids]).all(), 'Missing or degenerate asphalt')
    cuts = geo.intersection(faces[ids], window)
    keep = geo.area(cuts) > 0
    ids, cuts = ids[keep], cuts[keep]
    require(geo.coverage_is_valid(faces[ids]), 'Overlapping or mismatched asphalt')
    band = geo.union_all(cuts)
    inner = geo.box(START, -WIDTH+EDGE_TOL, END, -EDGE_TOL)
    outer = geo.box(START, -WIDTH-EDGE_TOL, END, EDGE_TOL)
    require(isinstance(band, geo.Polygon) and not band.interiors and
            band.covers(inner) and outer.covers(band), 'Incomplete or shifted asphalt')
    return ids, cuts


def downhill(local, axes):
    """Horizontal -grad(Y) along the street and toward the park, in m/m.

    Bound sensitivity to nearest-float32 packing at fixed frame and topology.
    Each normal component is affine in each vertex coordinate separately.
    With a fixed denominator sign, each projected ratio takes its extrema
    at corners of the nine-coordinate box. Trial zero is the packed mesh.
    """
    packed = local.astype('<f4')
    require(np.array_equal(local, packed), 'Expected local float32 vertices')
    radius = .5*np.spacing(abs(packed)).astype(float)
    corners = np.array(list(product((-1, 1), repeat=9))).reshape(-1, 3, 3)
    offsets = np.concatenate([np.zeros((1, 3, 3)), corners])
    trials = local[:, None] + radius[:, None]*offsets
    a, b, c = np.moveaxis(trials, 2, 0)
    normal = np.cross(b-a, c-a)
    ny = normal[:, :, 1]
    require((ny * ny[:, :1] > 0).all(), 'Unresolved projected triangle area')
    fall = (normal[:, :, ::2] / ny[:, :, None]) @ axes.T
    return fall[:, 0], fall.min(axis=1), fall.max(axis=1)


def profiles(cuts, anchors, fall):
    """Recover edge heights and check both planes at each end of every seam."""
    sr, owner = geo.get_coordinates(cuts, return_index=True)
    y = anchors[owner, 2] - ((sr-anchors[owner, :2])*fall[owner]).sum(axis=1)
    pts, first, inverse = np.unique(sr, axis=0, return_index=True, return_inverse=True)
    require((abs(y[first][inverse]-y) < 1e-9).all(), 'Step across asphalt seam')
    edges = []
    for offset in (0., -WIDTH):
        keep = abs(pts[:, 1]-offset) < EDGE_TOL
        s, r = pts[keep].T
        require(len(s) >= 2 and s[0] == START and s[-1] == END and (np.diff(s) > 0).all(),
                'Check asphalt edge breakpoints')
        edges.append((s, r, y[first[keep]]))
    return edges, np.unique(owner[abs(sr[:, 1]) < EDGE_TOL])


def foot_gap(edge, axes):
    """Compare horizontal positions and directions at all linear breakpoints."""
    doc = json.loads((park.DATA/(park.NAME+'.json')).read_bytes())
    xz = [[p['x'], p['z']] for p in doc['kerbVertices']]
    rings = np.array(xz, '<f4').astype(float).reshape(-1, 6, 2) + doc['origin'][::2]
    # Ring index 0 is the buried road foot. Its Y is never an asphalt sample.
    foot = (rings[:, 0]-park.CURB) @ axes.T
    foot = foot[foot[:, 0] > 0]
    require(len(foot) >= 2 and foot[0, 0] <= START and foot[-1, 0] >= END and
            (np.diff(foot[:, 0]) > 0).all(), 'Unbracketed or folded kerb foot')
    knots = np.union1d(edge[0], foot[:, 0])
    s = knots[(knots >= START) & (knots <= END)]
    r = np.interp(s, *foot.T)
    return s, r - np.interp(s, *edge[:2]), np.diff(r)/np.diff(s)


def test_tilt():
    # Rotated frame, known east rise of 3%. Try both windings and diagonals.
    axes = np.array([[.8, .6], [.6, -.8]])
    xz = np.array([[0., 0.], [5., 0.], [5., 5.], [0., 5.]])
    ix = [[0, 1, 2], [0, 2, 3], [3, 1, 0], [3, 2, 1]]
    for cross in (.02, -.02, 0.):
        y = 10 + xz @ (np.array([.03, -cross]) @ axes)
        xyz = np.column_stack([xz[:, 0], y, xz[:, 1]]).astype('<f4').astype(float)
        fall, lo, hi = downhill(xyz[ix], axes)
        target = np.array([-.03, cross])
        require((abs(fall-target) < 3e-7).all(), 'Tilt or winding changed')
        require(((lo <= target) & (target <= hi)).all(), 'Packing bound missed tilt')
        if cross:
            require((lo[:, 1] > 0).all() if cross > 0 else (hi[:, 1] < 0).all(),
                    'Wrong downhill side')


def test_east_crossfall():
    # _street reads only paving_asphalt from Q01M. Paint uses a bend bisector.
    node, _, asphalt = _street()
    require(np.array_equal(node, park.ROAD[2]), 'Gate crossing moved')
    east = park.unit(park.ROAD[3]-node)
    axes = np.array([east, [east[1], -east[0]]])
    require(east[0] > 0 and abs((node-park.CURB) @ axes[1]+WIDTH/2) < EDGE_TOL,
            'Check the east kerb frame')
    uv = (asphalt[:, :, ::2]-park.CURB) @ axes.T
    ids, cuts = strip(uv)
    fall, lo, hi = downhill(asphalt[ids]-ORIGINS['Q16'], axes)
    anchors = np.column_stack([uv[ids, 0], asphalt[ids, 0, 1]])
    (near, far), adjacent = profiles(cuts, anchors, fall)
    s, gap, tilt = foot_gap(near, axes)
    # The serialized foot deviates slightly from the ideal kerb axis.
    # Its inward normal in (s,r) is proportional to (-dr/ds, 1).
    lower = lo[:, 1] - abs(tilt).max()*np.maximum(abs(lo[:, 0]), abs(hi[:, 0]))
    require((gap > 0).all() and (lower > 0).all() and (hi[:, 0] < 0).all(),
            'Fall toward the kerb and along it toward the crossing is no longer resolved')
    knots = np.union1d(near[0], far[0])
    drop = np.interp(knots, far[0], far[2]) - np.interp(knots, near[0], near[2])
    cross = fall[:, 1]*100
    # Digital regression pins for the same packed inputs, not survey tolerances.
    np.testing.assert_allclose([cross.min(), cross.max()], [4.71526461, 4.71526960],
                               rtol=0, atol=1e-8)
    np.testing.assert_allclose([drop.min()*1000, drop.max()*1000], [353.644906, 353.644949],
                               rtol=0, atol=1e-6)
    np.testing.assert_allclose([gap.min()*1000, gap.max()*1000], [8.493993, 8.495990],
                               rtol=0, atol=1e-6)
    require(lo[:, 1].min() > .0471523 and hi[:, 1].max() < .0471531,
            'Recheck crossfall uncertainty')
    print(f'Q16 east {START:g}..{END:g} m, {geo.area(cuts).sum():.8f} m2. '
          'Positive fall toward park, east grade positive uphill.')
    for i, (ds, dr), low, high in zip(ids, fall, lo, hi):
        print(f'  asphalt[{i}] cross {100*dr:.9f}%, east grade {-100*ds:.9f}%, '
              f'half-ULP range [{100*low[1]:.9f}, {100*high[1]:.9f}]%')
    print(f'PASS downhill toward kerb side, along-kerb component toward crossing. '
          f'Edge faces {ids[adjacent]}. '
          f'Drop {drop.min()*1000:.6f}..{drop.max()*1000:.6f} mm. '
          f'Foot offset {gap.min()*1000:.6f}..{gap.max()*1000:.6f} mm '
          f'at s={s[gap.argmin()]:.6f}, {s[gap.argmax()]:.6f} m. No drainage inference.')


if __name__ == '__main__':
    test_tilt()
    test_east_crossfall()
