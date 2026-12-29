"""Offline Q16 west return, W2.4–4.4. Heights refer to the packed model only."""
from hashlib import sha256
import json
import struct
import unittest

import numpy as np
import shapely as geo

import entrance as park
import district_edges
from ground import DX, DZ, GX, GZ, TILES

WEST = park.unit(park.ROAD[1] - park.ROAD[2])
INWARD = np.array([-WEST[1], WEST[0]])
BASIS = np.array([WEST, INWARD])
# Road toe, both crest edges and centre, park toe. The buried feet share the toe offsets.
OFFSETS = np.array([.0085, .0155, .081, .1465, .1535])
START, END = 2.4, 4.4
KNOTS = START + np.r_[np.arange(9)/8, 2.]
DETAIL = np.sort(np.r_[KNOTS, 3.395, 3.405, 4.395])
PACK = 3e-6  # Local float32 and six-decimal JSON, in metres (test_kerb.py).


def local(tri):
    """World XYZ to west station, Y, inward offset, all in metres."""
    result = tri.copy()
    result[:, :, ::2] = (tri[:, :, ::2] - park.CURB) @ BASIS.T
    return result


def exported():
    doc = json.loads((park.DATA / (park.NAME + '.json')).read_bytes())
    raw = (park.DATA / doc['file']).read_bytes()
    assert sha256(raw).hexdigest() == doc['sha256']
    counts = [m['indices'] for m in doc['materials']]
    assert struct.unpack_from('<4sIII', raw) == (b'TVD1', doc['vertices'], sum(counts), len(counts))
    vertices = np.frombuffer(raw, park.LAYOUT, doc['vertices'], 16)
    start = 16 + vertices.nbytes + 4 * sum(counts[:park.STONE])
    stone = np.frombuffer(raw, '<u4', counts[park.STONE], start).reshape(-1, 3)
    visible = vertices['pos'][stone].astype(float) + doc['origin']
    xyz = [[v[k] for k in 'xyz'] for v in doc['kerbVertices']]
    solid = np.asarray(xyz, '<f4').astype(float) + doc['origin']
    collider = solid[np.asarray(doc['kerbFaces']).reshape(-1, 3)]

    tile = json.loads((TILES / 'q16_override.json').read_bytes())
    ground = np.concatenate([faces for _, faces in district_edges.ground({'manifest': tile})])
    district = json.loads((TILES / 'district.json').read_bytes())
    points = np.asarray(district['walk_vertices'], '<f4').astype(float) + district['origin_world']
    walk = points[np.asarray(district['walk_triangles']).reshape(-1, 3)]
    return tuple(map(local, (visible, collider, ground, walk)))


def terrain(tri):
    """Find the native diagonal in the actual edges, even on coplanar triangles."""
    window = geo.box(START, OFFSETS[0], END, OFFSETS[-1])
    sd = tri[:, :, ::2]
    keep = ((sd.max(1) >= window.bounds[:2]) & (sd.min(1) <= window.bounds[2:])).all(1)
    tri = tri[keep]
    faces = geo.polygons(tri[:, :, ::2])
    keep = geo.intersects(faces, window)
    edges = geo.boundary(faces[keep])
    crossings = []
    for d in OFFSETS:
        uv = (park.CURB + START*WEST + d*INWARD - [GX, GZ]) / [DX, DZ]
        diagonal = START + (1 - (uv % 1).sum()) / (WEST / [DX, DZ]).sum()
        line = geo.LineString([(START, d), (END, d)])
        s = np.unique(geo.get_coordinates(geo.intersection(edges, line))[:, 0])
        # The packed district origin is hundreds of metres away. Allow float32 XZ.
        hits = s[abs(s - diagonal) < .00005]
        assert len(hits) == 1 and 3.4 < hits[0] < END, f'west terrain diagonal at d={d}: {s}'
        crossings.append(hits[0])
    return tri[keep], np.array(crossings)


def strip(tri):
    """Select the first two west blocks and separate tread from underside."""
    sd = tri[:, :, ::2]
    keep = ((sd >= [START-PACK, OFFSETS[0]-PACK]) & (sd <= [END+PACK, OFFSETS[-1]+PACK])).all((1, 2))
    part = tri[keep]
    a, b, c = part.transpose(1, 0, 2)
    normals = np.cross(b-a, c-a)
    ny = normals[:, 1] / np.linalg.norm(normals, axis=1)
    return part[ny > .87], part[ny < -.87]


def extrema(*layers):
    """Intersect all projected faces. Each height difference is affine on a cut."""
    # Include the design knots too, in case the same ring is missing from both meshes.
    # Keep the actual packed XZ on every face, including the extra Q16 triangulation edge.
    pieces = geo.box(DETAIL[:-1, None], OFFSETS[:-1], DETAIL[1:, None], OFFSETS[1:]).ravel()
    area = geo.area(pieces).sum()
    ids = np.empty((len(pieces), 0), int)
    for tri in layers:
        faces = geo.polygons(tri[:, :, ::2])
        assert geo.coverage_is_valid(faces), 'overlapping or unmatched west faces'
        p, f = geo.STRtree(faces).query(pieces, predicate='intersects')
        cuts = geo.intersection(pieces[p], faces[f])
        positive = geo.area(cuts) > 0
        pieces = cuts[positive]
        ids = np.column_stack((ids[p], f))[positive]
        # Only the float32 footprint margins may fall outside the common area.
        assert area - geo.area(pieces).sum() < 2*(END-START)*PACK, 'missing west support'
    sd, k = geo.get_coordinates(pieces, return_index=True)

    def interpolate(tri, index):
        a, b, c = tri[index].transpose(1, 0, 2)
        normal = np.cross(b-a, c-a)
        return a[:, 1] - ((sd-a[:, ::2])*normal[:, ::2]).sum(1) / normal[:, 1]

    return sd.T, [interpolate(tri, index) for tri, index in zip(layers, ids[k].T, strict=True)]


def reference(s, d, detail, bottom):
    """Independent ring heights from the Q16 edge grade, interpolated between knots."""
    knots = DETAIL if detail else KNOTS
    edge = park.CURB + knots[:, None]*WEST
    if bottom:
        y = [min(park.base(p+w*INWARD)[1] for w in OFFSETS[[0, -1]]) - .021 for p in edge]
        return np.interp(s, knots, y)
    t = np.minimum(knots-START, 1.)
    y = np.array([park.base(p)[1] for p in edge]) + .004 + .136*t*t*(3-2*t)
    if detail:
        y[np.isin(knots, [3.4, 4.4])] -= .001
    return np.interp(s, knots, y) - np.interp(d, OFFSETS, [.0034, 0, 0, 0, .0034])


def measure(visual, collision, ground, walk, bottom=False):
    (s, d), (v, c, g, w) = extrema(visual, collision, ground, walk)
    gap = 1000*(v-c)
    peak = np.argmax(abs(gap))
    assert abs(gap[peak]) <= 1.1, f'west support gap at W{s[peak]:.6f}: {gap[peak]:+.5f} mm'
    for y, detail in ((v, True), (c, False)):
        err = 1000*(y - reference(s, d, detail, bottom))
        i = np.argmax(abs(err))
        layer = 'visual' if detail else 'collision'
        assert abs(err[i]) <= 1000*PACK, (
            f'west profile {layer} at W{s[i]:.6f}, d={d[i]:.6f}: {err[i]:+.5f} mm')
    assert np.max(abs(g-w)) <= PACK, 'Q16 ground vs walk'
    xz = park.CURB + np.column_stack((s, d)) @ BASIS
    dem = np.array([park.base(p)[1] for p in xz])
    assert np.max(np.abs([g-dem, w-dem])) <= PACK, 'west floor vs native Q16 grade'
    rise = 1000*np.array([v-g, c-w])
    if bottom:
        assert rise.max() <= -20, 'exposed west foot'
    return s, d, gap, rise


class WestReturn(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        visible, collider, q16, district = exported()
        cls.top, cls.base = strip(visible)
        cls.solid, cls.bed = strip(collider)
        cls.ground, cls.render_cut = terrain(q16)
        cls.walk, cls.walk_cut = terrain(district)

    def test_ramp_west(self):
        s, d, gap, rise = measure(self.top, self.solid, self.ground, self.walk)
        foot_s, foot_d, _, feet = measure(self.base, self.bed, self.ground, self.walk, bottom=True)
        # At W3.395 the visual shoulder follows the cubic. The collider still
        # interpolates the W3.275–3.4 chord. The visual joint then drops 1 mm.
        low = np.argmin(np.where(abs(s-3.4) <= PACK, gap, np.inf))
        high = gap.argmax()
        self.assertAlmostEqual(gap[low], -1., delta=.003)
        self.assertAlmostEqual(s[high], 3.395, delta=PACK)
        # Cubic at t=.995 minus the chord, in mm: 139.989834 - 139.76625.
        self.assertAlmostEqual(gap[high], .223584, delta=.003)
        print(f'West visual - collision {gap[low]:+.5f} mm at W{s[low]:.6f}, '
              f'{gap[high]:+.5f} mm at W{s[high]:.6f}. Min embed {-feet.max():.5f} mm')
        for name, offset, a, b in zip(('road toe', 'crest road', 'centre', 'crest park', 'park toe'),
                                      OFFSETS, self.render_cut, self.walk_cut, strict=True):
            trace = abs(d-offset) <= PACK
            foot = abs(foot_d-offset) <= PACK
            for hit in (a, b):
                self.assertLess(np.min(abs(s[trace]-hit)), PACK)
                self.assertLess(np.min(abs(foot_s[foot]-hit)), PACK)
            profile = rise[:, trace]
            ranges = [f'{row.min():.4f}..{row.max():.4f}' for row in profile]
            print(f'{name}: W{a:.6f}/{b:.6f} diagonal, visual/collision {ranges[0]} / {ranges[1]} mm')
            if offset in (OFFSETS[0], OFFSETS[-1]):
                v, c = -feet[:, foot].max(1)
                print(f'  minimum embed {v:.5f} / {c:.5f} mm')

    def test_wrong_diagonal(self):
        # All four corners are coplanar here. A height-only check cannot see a flip.
        pts, counts = np.unique(self.walk.reshape(-1, 3), axis=0, return_counts=True)
        a, d = pts[counts == 1]
        b, c = pts[counts == 2]
        flipped = np.array([[a, b, d], [d, c, a]])
        with self.assertRaisesRegex(AssertionError, 'west terrain diagonal'):
            terrain(flipped)

    def test_lifted_lip(self):
        def lift(tri):
            copy = tri.copy()
            lip = (abs(copy[:, :, 0]-START) < PACK) & (abs(copy[:, :, 2]-OFFSETS[0]) < PACK)
            assert lip.any()
            copy[:, :, 1][lip] += .002
            return copy

        with self.assertRaisesRegex(AssertionError, 'west support gap'):
            measure(self.top, lift(self.solid), self.ground, self.walk)
        # A shared lip passes a visual-vs-collision comparison alone.
        with self.assertRaisesRegex(AssertionError, 'west profile'):
            measure(lift(self.top), lift(self.solid), self.ground, self.walk)


if __name__ == '__main__':
    unittest.main()
