"""Analytic fixtures, independent clearance and Q17 comparisons."""
import csv
from fractions import Fraction as Q
from itertools import combinations
import json
from math import hypot
import unittest

from hashlib import sha256
from reference import trial
from finite_wheel import CASES, HALF, R, patch, peak, read, results, table


def square(height, reverse=False):
    a, b = Q(-4, 10), Q(5, 10)
    p, q, r, s = [(u, v, height(u, v)) for u, v in ((a, a), (b, a), (a, b), (b, b))]
    faces = [[p, q, s], [p, s, r]] if reverse else [[p, q, r], [q, s, r]]
    return list(enumerate(faces))


def clearance(faces, axis):
    """Clip to both lips independently, project to (u,y) and find nearest segment."""
    distances = []
    for _, triangle in faces:
        pts = [(u, y) for u, v, y in triangle if -HALF <= v <= HALF]
        for (u, v, y), (x, w, z) in combinations(triangle, 2):
            for lip in (-HALF, HALF):
                if min(v, w) < lip < max(v, w):
                    t = (lip-v)/(w-v)
                    pts.append((u+t*(x-u), y+t*(z-y)))
        for (a, b), (c, d) in combinations(pts, 2):
            dx, dy = c-a, d-b
            length2 = dx*dx+dy*dy
            t = min(1, max(0, ((axis-b)*dy-a*dx)/length2)) if length2 else 0
            distances.append(hypot(a+dx*t, b+dy*t-axis))
    return min(distances)


class Geometry(unittest.TestCase):
    def test_grade_both_lips_and_interior_line_of_contact(self):
        for sign in (-1, 0, 1):
            faces = square(lambda u, v: -3*u/4+sign*v/2)
            p = peak(faces, *CASES["cylinder"])
            target = Q(3, 8)+abs(sign)*Q(1, 20)
            self.assertLessEqual(p.low, target)
            self.assertGreaterEqual(p.high, target)
            self.assertAlmostEqual(float(p.u), -.18, places=13)
            if sign:
                self.assertEqual(p.v, sign*HALF)

    def test_split_diagonal_beats_both_lips_and_centre_cuts(self):
        def ridge(u, v):
            return u/5-abs(u+v-HALF)
        faces = square(ridge)
        p = peak(faces, *CASES["cylinder"])
        self.assertEqual(p.u+p.v, HALF)
        self.assertTrue(0 < p.v < HALF)
        self.assertAlmostEqual(float(p.low), .3*hypot(1, .2), places=13)
        for name, box in CASES.items():
            if name != "cylinder":
                self.assertGreater(p.low, peak(faces, *box).high)
        self.assertGreater(p.low, peak(square(ridge, True), *CASES["cylinder"]).high)

    def test_flat_zero_drop_and_missing_ground(self):
        faces = square(lambda u, v: 0)
        for case in CASES.values():
            p = peak(faces, *case)
            self.assertEqual((p.low, p.high), (R, R))
            with self.assertRaises(ValueError):
                peak(faces[1:], *case)
        # The first triangle covers the full transverse cut up to the diagonal.
        self.assertEqual(peak(faces[:1], *CASES["transverse"]).low, R)
        for invalid in ((R, 1, -1), (2*R, -HALF, HALF), (-R, 0, 0)):
            with self.assertRaises(ValueError):
                peak(faces, *invalid)


class TrialMesh(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = list(results())
        cls.data = {(band, case): (a, b, lo, hi) for band, case, a, b, lo, hi in cls.rows}

    def test_static_csv(self):
        data = table(self.rows).encode("ascii")
        self.assertEqual(sha256(data).hexdigest(), "e55286f110b627190da74a9beeb98f30466bd1f8ce2680d705a47316ad72ef0a")
        self.assertEqual(len(self.data), 15)
        for row in csv.DictReader(data.decode().splitlines()):
            self.assertEqual(row["observed_depth_mm"], "")
            a, b, lo, hi = self.data[row["band"], row["case"]]
            self.assertTrue(Q(row["drop_lo_mm"]) <= lo*1000 <= hi*1000 <= Q(row["drop_hi_mm"]))
            for prefix, p in (("base", a), ("trial", b)):
                self.assertTrue(Q(row[prefix+"_axis_lo_m"]) <= p.low <= p.high <= Q(row[prefix+"_axis_hi_m"]))
                self.assertLess(p.high-p.low, Q(1, 10**12))

    def test_cylinder_clearance_and_control(self):
        mesh, section = read("mesh"), read("sections")["sections"][59]
        self.assertIsNone(mesh["observed_depth_m"])
        self.assertEqual((section["station_m"], mesh["depth_m"]), (60, Q(1, 25)))
        for name, col, face, drop in (("west_outer", 8, 1454, 38.765061853),
                                     ("terrain_grass", 20, 1478, 0),
                                     ("west_inner", 32, 1500, 37.929144122)):
            a, b, lo, hi = self.data[name, "cylinder"]
            self.assertAlmostEqual(float(lo*1000), drop, places=8)
            if drop == 0:
                self.assertEqual((lo, hi), (0, 0))
            for i, p in enumerate((a, b)):
                self.assertEqual((p.face, p.v), (face, -HALF))
                self.assertTrue(0 < p.u < R)
                self.assertGreater(p.low, self.data[name, "transverse"][i].high)
                self.assertGreater(p.low, self.data[name, "disk"][i].high)
                faces = patch(mesh, section, col, baseline=i == 0)
                self.assertAlmostEqual(clearance(faces, p.high), .30, places=12)

    def test_separate_historical_models(self):
        probe = json.loads(trial()["probe.json"])
        wheel = json.loads(trial()["wheel.json"])
        self.assertEqual((probe["radius_m"], wheel["independent_flat_tread_width_m"]), (.3, .2))
        for name, smooth, disk, cross in (("west_outer", 38.769310, 39.999512, 38.764579),
                                          ("west_inner", 38.130846, 39.999533, 37.930503)):
            row, = [r for r in probe["profiles"][name] if r[0] == 60]
            self.assertEqual(row[probe["columns"].index("drop_m")], .04)
            self.assertAlmostEqual(wheel["contact_drop_m"][name]*1000, smooth, places=6)
            for case, expected in (("disk", disk), ("transverse", cross)):
                self.assertAlmostEqual(float(self.data[name, case][2]*1000), expected, places=6)


if __name__ == "__main__":
    unittest.main()
