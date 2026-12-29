"""Replay and independently check the exported channel example."""
import json
import unittest
from collections import Counter, defaultdict
from dataclasses import asdict, replace
from math import inf, nan
from hashlib import sha256

from swale import EXAMPLE, Swale, generate, section

EXPECTED = {
    "control.json": "bf9208c27a2b18d8985724a77a4f4e09091f5bc251050110d73a99a0c749e4aa",
    "cut.json": "c1e8af98f44127c542d823a2a9ae61bb1efda6c609606b03524e48c9baa6786f",
    "section.json": "c37628f90b275b8048e96e6b3fc1fd56690d3c82f3e745447a2a0f55f3920494",
}


def orient(p, q, r):
    return (q[0]-p[0])*(r[1]-p[1]) - (q[1]-p[1])*(r[0]-p[0])


def intersects(a, b, c, d):
    # Include a collinear overlap or a T-junction. Inputs have no common index.
    if any(max(p, q) < min(r, s) or max(r, s) < min(p, q)
           for p, q, r, s in zip(a, b, c, d)):
        return False
    return (orient(a, b, c)*orient(a, b, d) <= 0 and
            orient(c, d, a)*orient(c, d, b) <= 0)


class Trial(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.export = generate(EXAMPLE, 6.)
        cls.cut, cls.flat, cls.sample = [json.loads(cls.export[name])
                                        for name in ("cut.json", "control.json", "section.json")]

    def test_replay_and_walk(self):
        for name, data in generate(EXAMPLE, 6.).items():
            self.assertEqual(sha256(data).hexdigest(), EXPECTED[name])
        for obj in (self.cut, self.flat, self.sample):
            self.assertEqual(obj["mode"], "illustrative_unlocated")
            self.assertIs(obj[obj["surfaces"]["render"]], obj[obj["surfaces"]["walk"]])
        for mesh in (self.cut, self.flat):
            self.assertIsNone(mesh["observed_depth_m"])
            self.assertEqual(set(mesh["top"]), {"xyz", "indices", "bands", "band_names",
                                                "stations_m", "columns"})

    def test_zero_depth_and_grade(self):
        top, control = self.cut["top"], self.flat["top"]
        self.assertEqual(self.flat["parameters"]["depth_m"], 0)
        self.assertEqual(top["indices"], control["indices"])
        self.assertEqual(top["bands"], control["bands"])
        for (x, y, z), base in zip(top["xyz"], control["xyz"], strict=True):
            self.assertEqual(base, [x, 0., z])
            if abs(x) >= 1 or z <= 0 or z >= 12:
                self.assertEqual(y, 0.)
            else:
                self.assertLess(y, 0.)
                self.assertGreaterEqual(y, -.25)
        self.assertEqual(generate(replace(EXAMPLE, depth_m=0.), 6.)["cut.json"],
                         self.export["control.json"])

    def test_weld_winding_area_and_volume(self):
        top = self.cut["top"]
        pts, ids = top["xyz"], iter(top["indices"])
        xz = [(x, z) for x, _, z in pts]
        self.assertEqual((len(pts), len(set(xz))), (481, 481))
        self.assertEqual(set(top["indices"]), set(range(481)))
        self.assertEqual(Counter(top["bands"]), {0: 184, 1: 680})
        edges = defaultdict(list)
        area, volume = [0., 0.], 0.
        for i, j, k, band in zip(ids, ids, ids, top["bands"], strict=True):
            a = -orient(xz[i], xz[j], xz[k])/2
            self.assertGreater(a, 0)
            area[band] += a
            volume -= a*sum(pts[u][1] for u in (i, j, k))/3
            for u, v in ((i, j), (j, k), (k, i)):
                edges[min(u, v), max(u, v)].append((u, v, band))
        self.assertEqual(area, [32., 24.])
        self.assertAlmostEqual(volume, .25*(2+.5)/2*(12-3))
        self.assertEqual(Counter(map(len, edges.values())), {1: 96, 2: 1248})
        seam = Counter()
        for (i, j), hits in edges.items():
            (x, z), (u, v) = xz[i], xz[j]
            if len(hits) == 1:
                self.assertTrue((x == u and abs(x) == 2) or (z == v and z in (-1, 13)))
                self.assertEqual(hits[0][2], 0)
                continue
            self.assertEqual(hits[0][:2], hits[1][1::-1])
            if hits[0][2] != hits[1][2]:
                self.assertTrue((x == u and abs(x) == 1) or (z == v and z in (0, 12)))
                self.assertEqual((pts[i][1], pts[j][1]), (0., 0.))
                seam.update((i, j))
        self.assertEqual(Counter(seam.values()), {2: 88})

    def test_no_crossing_or_t_junction(self):
        self.assertTrue(intersects((0, 0), (2, 2), (0, 2), (2, 0)))
        self.assertTrue(intersects((0, 0), (2, 0), (1, 0), (1, 1)))
        top = self.cut["top"]
        # Dyadic XZ coordinates in this fixture give exact orientation tests.
        xz = [(x, z) for x, _, z in top["xyz"]]
        ids = iter(top["indices"])
        edges = {tuple(sorted(edge)) for a, b, c in zip(ids, ids, ids, strict=True)
                 for edge in ((a, b), (b, c), (c, a))}
        active = []
        for i, j in sorted(edges):  # row-major indices are nondecreasing in Z
            active = [(a, b) for a, b in active if xz[b][1] >= xz[i][1]]
            for a, b in active:
                if i not in (a, b) and j not in (a, b):
                    self.assertFalse(intersects(xz[i], xz[j], xz[a], xz[b]), (i, j, a, b))
            active.append((i, j))

    def test_section_and_runouts(self):
        self.assertEqual(self.sample["station_m"], 6.)
        self.assertEqual(self.sample["control_y_m"], 0.)
        for x, y in self.sample["top"]:
            self.assertEqual(y, -max(0., min(.25, (1-abs(x))/3)))
        self.assertEqual([x for x, y in self.sample["top"] if y == -.25], [-.25, 0., .25])
        for i in range(17):
            t = i/16
            for s in (3*t, 12-3*t):
                self.assertEqual(dict(section(self.cut, s)["top"])[0.], -.25*(3*t**2-2*t**3))
        # Between rows the true triangle slice includes diagonal intersections.
        points = dict(section(self.cut, .84375)["top"])
        self.assertEqual(len(points), 25)
        self.assertEqual(points[0.], -(EXAMPLE.drop(.75)+EXAMPLE.drop(.9375))/2)
        self.assertNotEqual(points[0.], -EXAMPLE.drop(.84375))

    def test_other_dimensions(self):
        mesh = Swale(3., 1., .4, 8., 2.).mesh()
        for s, d in [(0., 0.), (1., .2), (3.5, .4), (7., .2), (8., 0.)]:
            row = dict(section(mesh, s)["top"])
            self.assertEqual([row[x] for x in (-1.5, -.5, 0., .5, 1.5)], [0., -d, -d, -d, 0.])

    def test_sampled_runout_error(self):
        def error_mm(x, y, z):
            t = max(0., min(1., z/3, (12-z)/3))
            depth = max(0., min(.25, (1-abs(x))/3))
            return abs(y + depth*(3*t*t - 2*t**3))*1000

        top = self.cut["top"]
        pts, ids = top["xyz"], iter(top["indices"])
        self.assertEqual(max(error_mm(*p) for p in pts), 0.)
        errors = {}
        for i, j, k in zip(ids, ids, ids, strict=True):
            for a, b in ((i, j), (j, k), (k, i)):
                mid = [(u+v)/2 for u, v in zip(pts[a], pts[b])]
                errors[tuple(mid)] = error_mm(*mid)
        self.assertEqual(len(errors), 1344)
        self.assertAlmostEqual(max(errors.values()), 1.5316009521)
        self.assertAlmostEqual(max(e for (x, _, _), e in errors.items() if x == 0), .6866455078)

    def test_invalid_inputs(self):
        bad = dict(channel_width_m=[0, .49, .5, .5+1e-12, 1e20],
                   floor_width_m=[-1, 0, 1e-12, 2, 3], depth_m=[-1, 1e-12],
                   length_m=[0, 5, 6, 6+1e-12, 1e20], runout_m=[-1, 0, 1e-12, 6, 7])
        self.assertEqual(set(bad), set(asdict(EXAMPLE)))
        for field, values in bad.items():
            for value in values + [nan, inf, -inf, True, None]:
                with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                    replace(EXAMPLE, **{field: value}).mesh()
        for s in (-.1, 12.1, nan, inf, -inf, False, None):
            with self.subTest(station=s), self.assertRaises(ValueError):
                section(self.cut, s)


if __name__ == "__main__":
    unittest.main()
