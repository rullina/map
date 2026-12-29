"""Q16/Q17 main alley. Compare the welded walk mesh with both packed surfaces."""
import json
import math

from check_routes import ROOT, height, hits, intervals, render_mesh, walk_mesh

WAY = 142907021
SEAM_Z = -806.0
TOLERANCE_M = .001
ROUND_OFF_M = 1e-8  # Same interval cutoff as check_routes.py.


def normal(a, b):
    length = math.dist(a, b)
    return (a[1]-b[1])/length, (b[0]-a[0])/length


def offset(point, direction, metres):
    return tuple(v + metres*d for v, d in zip(point, direction))


def sections():
    plan = json.loads((ROOT / 'tools/Park/plan.json').read_bytes())
    south, north = (next(w for w in plan[tile] if w['id'] == WAY) for tile in ('Q16', 'Q17'))
    assert south['version'] == north['version'] == 2
    assert south['kind'] == north['kind'] == 'footway' and south['xz'] == north['xz']
    assert south['width'] == 1.7 and south['material'] == 'sidewalk_grey'
    half = south['width']/2
    a, b, c = south['xz'][:3]
    assert a[1] > SEAM_Z > b[1]
    x = a[0] + (SEAM_Z-a[1])*(b[0]-a[0])/(b[1]-a[1])
    assert abs(x + 611.55202452) < .0001  # review.py crossing pin

    # ground.strip uses a flat start and a mitre at the first bend.
    n, m = normal(a, b), normal(b, c)
    scale = 1 + sum(u*v for u, v in zip(n, m))
    mitre = tuple((u+v)/scale for u, v in zip(n, m))
    for name, d in (('west', -half), ('centre', 0), ('east', half)):
        yield name, offset(a, n, d), offset(b, mitre, d)

    centre = x, SEAM_Z
    yield 'normal', offset(centre, n, -half), offset(centre, n, half)
    # The oblique strip spans more than its nominal width along the cell boundary.
    dx = half/n[0]
    yield 'seam', (x-dx, SEAM_Z), (x+dx, SEAM_Z)


class MissingSupport(AssertionError):
    """One or more open intervals have no walk face."""


def check_profile(name, a, b, walk, south, north):
    length = math.dist(a, b)
    floor, q16, q17 = (intervals(mesh, a, b) for mesh in (walk, south, north))
    crossing = .5 if a[1] == b[1] == SEAM_Z else (SEAM_Z-a[1])/(b[1]-a[1])
    assert 0 < crossing < 1
    knots = sorted({0, crossing, 1, *(t for span in floor+q16+q17 for t in span[:2] if 0 < t < 1)})
    previous, gaps = [], []
    count, worst = 0, 0.
    for lo, hi in zip(knots, knots[1:]):
        if (hi-lo)*length < ROUND_OFF_M:
            continue
        # Membership is constant inside each interval. No widening across a hole.
        mid = (lo+hi)/2
        z = a[1] + mid*(b[1]-a[1])
        support = hits(floor, mid, 0)
        if not support:
            gaps.append((lo, hi))
            previous = []
            continue
        assert len(support) == 1, (name, lo, hi, 'overlapping floor')
        for tile, spans, required in (('Q16', q16, z >= SEAM_Z), ('Q17', q17, z <= SEAM_Z)):
            visible = hits(spans, mid, 0)
            assert len(visible) == int(required), (name, tile, lo, hi, len(visible))
            support.extend(visible)

        # Heights and their differences are affine. Include both limits at each knot.
        for t in (lo, hi):
            levels = [height(span, t) for span in support]
            values = previous + levels if t == lo else levels
            assert all(map(math.isfinite, values)), (name, t, values)
            delta = max(values)-min(values)
            assert delta <= TOLERANCE_M, (name, t, values)
            worst = max(worst, delta)
        previous = levels
        count += 1
    if gaps:
        raise MissingSupport(name, gaps)
    assert count > 0
    return count, worst


def cut_patch(walk, a, b):
    """Leave a triangular hole between the centre and east edge, in memory only."""
    t = .7
    (face, span), = ((f, s) for f in walk for s in hits(intervals([f], a, b), t, 0))
    target = (a[0] + t*(b[0]-a[0]), height(span, t), SEAM_Z)
    # Replace one face with six coplanar triangles, keeping its perimeter intact.
    inner = [tuple(p + (v-p)/256 for p, v in zip(target, vertex)) for vertex in face]
    cut = [f for f in walk if f is not face]
    for i in range(3):
        cut.append((face[i-1], face[i], inner[i]))
        cut.append((face[i-1], inner[i], inner[i-1]))
    hole, = intervals([inner], a, b)
    return cut, hole[:2]


def test_alley_seam():
    # Only upward-facing triangles provide walking support.
    walk = [(a, b, c) for a, b, c in walk_mesh()
            if (b[2]-a[2])*(c[0]-a[0]) > (b[0]-a[0])*(c[2]-a[2])]
    south, north = render_mesh('Q16'), render_mesh('Q17')
    traces = {name: (a, b) for name, a, b in sections()}
    assert set(traces) == {'west', 'centre', 'east', 'normal', 'seam'}
    for name, (a, b) in traces.items():
        count, worst = check_profile(name, a, b, walk, south, north)
        print(f'{name}: {math.dist(a, b):.6f} m, {count} intervals, max spread {worst*1000:.6f} mm')

    a, b = traces.pop('seam')
    cut, expected = cut_patch(walk, a, b)
    for other, (p, q) in traces.items():
        check_profile(other, p, q, cut, south, north)
    try:
        check_profile('seam', a, b, cut, south, north)
    except MissingSupport as failure:
        label, ((lo, hi),) = failure.args
        assert label == 'seam' and .5 < lo < .7 < hi < 1
        assert math.dist((lo, hi), expected)*math.dist(a, b) < ROUND_OFF_M
        gap_mm = (hi-lo)*math.dist(a, b)*1000
        print(f'PASS detected one {gap_mm:.3f} mm gap, all other profiles clear')
    else:
        raise AssertionError('Undetected walk hole between centre and east edge')


if __name__ == '__main__':
    test_alley_seam()
