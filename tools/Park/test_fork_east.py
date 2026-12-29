"""Q16 east fork. Packed visual surfaces and district support, in world metres.

Run python -B tools/Park/test_fork_east.py. Station zero is gate 1583891180.
The horizontal 250 mm toe probe has zero lift and pitch. Results describe
static model geometry only. No gait, controller or field measurements.
"""
from collections import Counter
from itertools import combinations
import json
from math import dist, isfinite
from typing import NamedTuple
import unittest

import check_routes as routes
from entrance_blender import HEADER, TRIANGLE, VERTEX, read_tvd1


REACH = .25  # m
STONE_RISE = .004  # entrance.apron, visual only
EXIT_GRADE = -4.710667  # % on the departure leg at 705493c
BREAK_PP = .1  # Reporting cutoff in percentage points, above the two small turns.


def concrete():
    """Read only the TVD1 concrete batch. The shared reader needs no bpy."""
    path = routes.TILES.parent / "Details/Park-entrance.json"
    doc, origin, raw, pos = read_tvd1(path)
    if doc["file"] != "Park-entrance.bytes" or not doc["sha256"] or origin != [-628, 20, -750]:
        raise ValueError("Review entrance export")

    def world(index):
        if index >= doc["vertices"]:
            raise ValueError("Invalid concrete index")
        v = VERTEX.unpack_from(raw, HEADER.size + VERTEX.size*index)
        return tuple(x+o for x, o in zip(v, origin))

    for material in doc["materials"]:
        end = pos + 4*material["indices"]
        if material["name"] == "Entrance concrete":
            return [tuple(map(world, face)) for face in TRIANGLE.iter_unpack(raw[pos:end])]
        pos = end
    raise ValueError("Missing concrete")


class Leg:
    def __init__(self, p, q):
        self.x, self.z = p
        self.length = dist(p, q)
        self.dx, self.dz = ((b-a)/self.length for a, b in zip(p, q))

    def point(self, u, s):
        # +X east, +Z south. Increasing u goes from right to left into the park.
        return self.x + s*self.dx + u*self.dz, self.z + s*self.dz - u*self.dx

    def local(self, vertex):
        """World XYZ to (left offset, station from leg start, elevation)."""
        x, y, z = vertex
        x, z = x-self.x, z-self.z
        return x*self.dz-z*self.dx, x*self.dx+z*self.dz, y


def mix(a, b, t):
    return tuple(x+t*(y-x) for x, y in zip(a, b))


def rim(faces, half, length):
    """Exterior concrete edges inside the outgoing leg, clipped to its full width."""
    counts = Counter(tuple(sorted(pair)) for face in faces for pair in combinations(face, 2))
    pieces = []
    for (a, b), count in counts.items():
        if count != 1:
            continue
        lo, hi = max(-half, a[0]), min(half, b[0])
        if hi <= lo:
            continue
        start = a if lo == a[0] else mix(a, b, (lo-a[0])/(b[0]-a[0]))
        end = b if hi == b[0] else mix(a, b, (hi-a[0])/(b[0]-a[0]))
        if max(start[1], end[1]) <= 0 or min(start[1], end[1]) >= length:
            continue
        if not (0 < start[1] < length and 0 < end[1] < length):
            raise AssertionError("Unexpected edge at gate or leg end")
        pieces.append((start, end))
    pieces.sort()
    if (not pieces or abs(pieces[0][0][0]+half) > 1e-8 or abs(pieces[-1][1][0]-half) > 1e-8
            or any(dist(b, c) > 1e-8 for (_, b), (c, _) in zip(pieces, pieces[1:]))):
        raise AssertionError("Incomplete or overlapping apron rim")
    return pieces


class Cut(NamedTuple):
    lo: float
    hi: float
    start: list
    end: list
    grades: list


def cuts(floor, ground, p, q, heel=None):
    """Split at the union of triangle crossings. Keep both limits at every knot."""
    length = dist(p, q)
    layers = [routes.intervals(mesh, p, q) for mesh in (floor, ground)]
    if heel:
        layers.append(routes.intervals(floor, *heel))
    knots = sorted({0., 1., *(t for layer in layers for span in layer for t in span[:2]
                              if 0 < t < 1)})
    previous = None
    for a, b in zip(knots, knots[1:]):
        if b-a < 1e-10:
            continue
        hits = [routes.hits(layer, (a+b)/2, 0) for layer in layers]
        if any(len(hit) != 1 for hit in hits):
            raise AssertionError(f"Gap or overlap at {mix(p, q, (a+b)/2)}")
        spans = [hit[0] for hit in hits]
        start, end = ([routes.height(span, t) for span in spans] for t in (a, b))
        if previous and max(abs(x-y) for x, y in zip(previous, start)) > 1e-6:
            raise AssertionError(f"Height step at {mix(p, q, a)}")
        for row in (start, end):
            if not all(map(isfinite, row)) or abs(row[0]-row[1]) > .001:
                raise AssertionError("Q16 terrain/floor mismatch over 1 mm")
        previous = end
        yield Cut(a, b, start, end, [100*span[3]/length for span in spans])


def toe_profile(edges, leg, floor, ground):
    """Toe at the rim, supported on the floor REACH behind it at the same offset."""
    for a, b in edges:
        p, q = (leg.point(u, s) for u, s, _ in (a, b))
        heel = [leg.point(u, s-REACH) for u, s, _ in (a, b)]
        for lo, hi, start, end, _ in cuts(floor, ground, p, q, heel):
            for t, (walk, base, toe) in ((lo, start), (hi, end)):
                u, s, stone = mix(a, b, t)
                yield u, s, toe-walk, toe-stone, toe-base


def check_toe(samples):
    # The 4 mm visual offset belongs only to the apron. The floor is continuous.
    expected = -REACH*EXIT_GRADE/100
    for u, s, clearance, over_stone, over_ground in samples:
        if not isfinite(over_stone) or abs(over_ground-over_stone-STONE_RISE) > .00001:
            raise AssertionError(f"Apron offset at u={u:.6f}, s={s:.6f}")
        if abs(clearance-expected) > .00001 or abs(over_stone-(expected-STONE_RISE)) > .00001:
            raise AssertionError(f"Toe clearance at u={u:.6f}, s={s:.6f}")


def first_break(legs, floor, ground, departure):
    """Read grades in route order. Keep turns, including their small heading effect."""
    station = 0.
    found = [None, None]
    previous = None
    for leg in legs:
        p, q = leg.point(0, 0), leg.point(0, leg.length)
        for cut in cuts(floor, ground, p, q):
            s = station + cut.lo*leg.length
            if previous and cut.lo == 0 and dist(previous.end, cut.start) > 1e-6:
                raise AssertionError(f"Height step at leg join {p}")
            if previous and s >= departure:
                for i, (before, after) in enumerate(zip(previous.grades, cut.grades)):
                    if found[i] is None and abs(after-before) >= BREAK_PP:
                        found[i] = s, before, after, mix(p, q, cut.lo)
            previous = cut
        station += leg.length
    return found


class EastFork(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        park = routes.ROOT / "tools/Park"
        survey = json.loads((park/"survey.json").read_bytes())
        ways = {w["id"]: w for w in json.loads((park/"plan.json").read_bytes())["Q16"]}
        if survey["approaches"][0][:2] != [[129401812, 0, 2], [273447669, 0, 4]]:
            raise ValueError("Review east approach")
        entry, branch = ways[129401812], ways[273447669]
        for way in (entry, branch):
            if (way["width"], way["material"]) != (1.7, "sidewalk_grey"):
                raise ValueError("Review eastern footway")
        start, gate, join = entry["xz"]
        if gate != survey["gates"]["1583891180"] or join != branch["xz"][0]:
            raise ValueError("Wrong gate or disconnected path")
        path = [gate, *branch["xz"][:5]]
        cls.legs = [Leg(a, b) for a, b in zip(path, path[1:])]
        cls.lead = dist(start, gate)
        cls.half = entry["width"]/2
        cls.leg = cls.legs[0]
        cls.world_stone = concrete()
        cls.local_stone = [tuple(map(cls.leg.local, f)) for f in cls.world_stone]
        cls.edges = rim(cls.local_stone, cls.half, cls.leg.length)
        cls.floor, cls.ground = routes.walk_mesh(), routes.render_mesh("Q16")

    def exit_at(self, u):
        # An independent longitudinal cut must reach the extracted rim without a gap.
        p, q = self.leg.point(u, 0), self.leg.point(u, self.leg.length)
        end = 0.
        for lo, hi, *_ in sorted(routes.intervals(self.world_stone, p, q)):
            if hi-lo > 1e-10:
                self.assertAlmostEqual(lo, end, delta=1e-8)
                end = hi
        a, b = next((a, b) for a, b in self.edges if a[0]-1e-10 <= u <= b[0]+1e-10)
        s = mix(a, b, (u-a[0])/(b[0]-a[0]))[1]
        self.assertAlmostEqual(s, end*self.leg.length, delta=1e-8)
        return s

    def test_crossfall(self):
        exits = [self.exit_at(u) for u in (-self.half, 0, self.half)]
        for s, expected in zip(exits, (1.241613, 1.310044, 1.303045)):
            self.assertAlmostEqual(s, expected, delta=.00001)
        print("R/C/L apron exits from gate (m)", *(f"{s:.6f}" for s in exits))
        print("Centre exit XZ (m)", *(f"{v:.6f}" for v in self.leg.point(0, exits[1])))
        for ds, width in ((-REACH, 2*self.half), (0, .823170), (REACH, 0)):
            s = exits[1]+ds
            p, q = (self.leg.point(u, s) for u in (-self.half, self.half))
            # The flared rim crosses the middle section twice. Keep its visual
            # step separate from the grade of either underlying surface.
            stone = routes.intervals(self.world_stone, p, q)
            covered = sum((hi-lo)*dist(p, q) for lo, hi, *_ in stone)
            self.assertAlmostEqual(covered, width, delta=.00001)
            for lo, hi, _, dy, _ in stone:
                if hi-lo > 1e-10:
                    self.assertAlmostEqual(100*dy/dist(p, q), -1.458038, delta=.001)
            print(f"s={s:.6f} m stone width={covered:.6f} m")
            spans = list(cuts(self.floor, self.ground, p, q))
            for layer, label in enumerate(("floor", "terrain")):
                rise = spans[-1].end[layer] - spans[0].start[layer]
                grade = 100*rise/(2*self.half)
                self.assertAlmostEqual(grade, -1.458038, delta=.0001)
                for span in spans:
                    self.assertAlmostEqual(span.grades[layer], grade, delta=.001)
                print(f"s={s:.6f} m {label} L-R={1000*rise:+.4f} mm "
                      f"crossfall={grade:+.6f}%")

    def test_toe(self):
        rows = list(toe_profile(self.edges, self.leg, self.floor, self.ground))
        self.assertTrue(rows)
        check_toe(rows)
        rise = [1000*(over_ground-over_stone) for _, _, _, over_stone, over_ground in rows]
        print(f"Visual stone above terrain {min(rise):.6f}..{max(rise):.6f} mm")
        print(f"Horizontal {REACH*1000:g} mm toe, {len(self.edges)} rim edges, "
              f"{len(rows)//2} affine intervals")
        for label, values in zip(("floor", "stone", "terrain"), list(zip(*rows))[2:]):
            print(f"  {label} clearance {min(values)*1000:+.6f}..{max(values)*1000:+.6f} mm")

    def test_grade(self):
        exit_s = self.exit_at(0)
        results = first_break(self.legs, self.floor, self.ground, exit_s)
        for label, result in zip(("floor", "terrain"), results):
            self.assertIsNotNone(result, label)
            s, before, after, (x, z) = result
            self.assertAlmostEqual(s, 17.977136, delta=.00002)
            self.assertAlmostEqual(before, -4.725685, delta=.0001)
            self.assertAlmostEqual(after, 0, delta=.0001)
            print(f"First {label} break >= {BREAK_PP} pp at gate +{s:.6f} m, "
                  f"exit +{s-exit_s:.6f} m, route {s+self.lead:.6f} m, "
                  f"XZ=({x:.6f},{z:.6f}), {before:+.6f}% -> {after:+.6f}%")

    def test_synthetic_mid_edge_dip(self):
        # Split an intact boundary edge between the right footway edge and centre.
        # Both copies have the same topology. Only the new midpoint's Y changes.
        (a, b), = [(a, b) for a, b in self.edges if -self.half < a[0] < b[0] < 0]
        (face,) = [f for f in self.local_stone if a in f and b in f]
        c, = (v for v in face if v not in (a, b))
        u, s, y = mix(a, b, .5)

        def split(dip):
            m = u, s, y-dip
            faces = [f for f in self.local_stone if f is not face] + [(a, m, c), (m, b, c)]
            edges = rim(faces, self.half, self.leg.length)
            return list(toe_profile(edges, self.leg, self.floor, self.ground))

        control, mutant = split(0), split(.012)
        check_toe(control)
        self.assertEqual(len(control), len(mutant))
        for end in (a, b):
            i = next(i for i, row in enumerate(control) if abs(row[0]-end[0]) < 1e-10)
            self.assertEqual(control[i], mutant[i])
        change = max((new[3]-old[3], new[0]) for old, new in zip(control, mutant))
        self.assertAlmostEqual(change[0], .012, delta=1e-10)
        self.assertAlmostEqual(change[1], u, delta=1e-10)
        with self.assertRaisesRegex(AssertionError, "Apron offset"):
            check_toe(mutant)
        print(f"Synthetic only: rejected {change[0]*1000:.3f} mm dip at u={u:.6f} m")


if __name__ == "__main__":
    unittest.main()
