"""Offline geometry, section and export checks. All temporary files stay beside this script."""
from collections import Counter
from copy import deepcopy
from itertools import combinations
import json
from math import dist
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from pothole import build, encode, sample

HERE = Path(__file__).resolve().parent


def orient(a, b, c):
    return (b[0]-a[0])*(c[1]-a[1]) - (b[1]-a[1])*(c[0]-a[0])


def intersects(a, b, c, d):
    for i in (0, 1):
        if max(min(a[i], b[i]), min(c[i], d[i])) > min(max(a[i], b[i]), max(c[i], d[i])):
            return False
    return (orient(a, b, c)*orient(a, b, d) <= 0 and
            orient(c, d, a)*orient(c, d, b) <= 0)


class Patch(unittest.TestCase):
    def setUp(self):
        self.spec = json.loads((HERE/"example.json").read_bytes())
        self.mesh = build(self.spec, depth_m=0.05)

    def test_disk_topology_and_coverage(self):
        m = self.mesh
        self.assertEqual(m["uses"], ["surface", "collision"])
        pts = [v[::2] for v in m["vertices"]]
        ids = m["indices"]
        self.assertEqual((len(pts), len(ids)), (37, 180))
        self.assertEqual(len(set(map(tuple, pts))), len(pts))
        self.assertEqual(set(ids), set(range(len(pts))))
        edges = Counter()
        area = 0.0
        for i, j, k in zip(*[iter(ids)]*3, strict=True):
            ny = -orient(pts[i], pts[j], pts[k])
            self.assertGreater(ny, 0)
            area += ny/2
            edges.update([(i, j), (j, k), (k, i)])
        self.assertEqual(set(edges.values()), {1})
        rim = m["seam"]
        boundary = {(a, b) for a, b in edges if (b, a) not in edges}
        self.assertEqual(boundary, set(zip(rim, rim[1:]+rim[:1])))
        self.assertAlmostEqual(area, sum(pts[b][0]*pts[a][1] - pts[a][0]*pts[b][1]
                                         for a, b in boundary)/2, places=13)
        unique = {tuple(sorted(e)) for e in edges}
        self.assertEqual(len(pts)-len(unique)+len(ids)//3, 1)
        for (i, j), (k, t) in combinations(unique, 2):
            if len({i, j, k, t}) == 4:
                self.assertFalse(intersects(pts[i], pts[j], pts[k], pts[t]), (i, j, k, t))

    def test_rim_and_asymmetric_profiles(self):
        m = self.mesh
        self.assertEqual(m["mode"], "synthetic_only")
        self.assertIsNone(m["observed_depth_m"])
        self.assertEqual(m["coordinates"], "local XYZ metres, Y up")
        v = m["vertices"]
        centre = v[m["bottom"]][::2]
        self.assertEqual(centre, [0.04, 0.0])
        for i, row in enumerate(self.spec["outline"]):
            a, b, c = (v[m[key][i]] for key in ("seam", "lip", "floor"))
            self.assertEqual(a[::2], [row["uv"][0]*0.6, row["uv"][1]*0.4])
            self.assertEqual(a[1], 0.02*a[0] - 0.015*a[2])
            self.assertAlmostEqual(dist(a[::2], b[::2]), row["lip_inset_m"])
            self.assertAlmostEqual(dist(centre, c[::2]), row["floor_radius_m"])
            for (x, y, z), key in ((b, "lip_fraction"), (c, "floor_fraction")):
                self.assertAlmostEqual(orient(centre, a[::2], (x, z)), 0)
                self.assertAlmostEqual(0.02*x - 0.015*z - y, 0.05*row[key])

    def test_zero_depth_preserves_grade_and_topology(self):
        flat = build(self.spec, depth_m=0)
        for key in ("indices", "seam", "lip", "floor", "bottom"):
            self.assertEqual(flat[key], self.mesh[key])
        for (x, y, z), (u, h, w) in zip(flat["vertices"], self.mesh["vertices"], strict=True):
            self.assertEqual((x, z), (u, w))
            self.assertEqual(y, 0.02*x - 0.015*z)
            self.assertLessEqual(h, y)
            self.assertLessEqual(y-h, 0.05)
        self.assertEqual([s["depth_m"] for s in flat["stations"]], [0.0]*17)

    def test_profile_and_grade_independence(self):
        expected_mm = [0, 5, 10, 25, 40, 45, 50, 48.75, 47.5, 32.5, 17.5, 8.75, 0]
        stations = self.mesh["stations"]
        self.assertEqual([s["xz_m"] for s in stations], self.spec["stations_xz_m"])
        for station, mm in zip(stations[:13], expected_mm, strict=True):
            self.assertAlmostEqual(station["depth_m"]*1000, mm, places=10)
        other = build(dict(self.spec, grade_xz=[0, 0]), depth_m=0.10)
        for s, t in zip(stations, other["stations"], strict=True):
            self.assertAlmostEqual(2*s["depth_m"], t["depth_m"], places=13)

    def test_sample_inside_every_exported_face(self):
        mesh = json.loads(encode(self.mesh))
        ids = mesh["indices"]
        for i in range(0, len(ids), 3):
            tri = [mesh["vertices"][k] for k in ids[i:i+3]]
            x, y, z = [sum(axis)/3 for axis in zip(*tri)]
            station = sample(mesh, [x, z])
            self.assertEqual(station["triangle"], i//3)
            self.assertAlmostEqual(station["depth_m"], 0.02*x - 0.015*z - y, places=13)

    def test_all_edge_midpoints(self):
        for m in (self.mesh, build(self.spec, depth_m=0)):
            edges = Counter(tuple(sorted(e)) for a, b, c in zip(*[iter(m["indices"])]*3, strict=True)
                            for e in ((a, b), (b, c), (c, a)))
            self.assertEqual(Counter(edges.values()), {1: 12, 2: 84})
            for (a, b), count in edges.items():
                x, y, z = [(u+v)/2 for u, v in zip(m["vertices"][a], m["vertices"][b])]
                drop = sample(m, [x, z])["depth_m"]
                self.assertAlmostEqual(drop, 0.02*x - 0.015*z - y, places=13)
                if count == 1 or m["depth_m"] == 0:
                    self.assertEqual(drop, 0)

    def test_equivalent_outlines_have_identical_bytes(self):
        ring = self.spec["outline"]
        for order in (ring[::-1], ring[5:]+ring[:5]):
            same = build(dict(self.spec, outline=order), depth_m=0.05)
            self.assertEqual(encode(self.mesh), encode(same))

    def test_minimal_outline_with_different_spans_and_edge_station(self):
        points = [[-1, -1], [1, -1], [0, 1]]
        rows = [dict(row, uv=p) for row, p in zip(self.spec["outline"], points)]
        spec = dict(width_m=0.7, length_m=1.0, grade_xz=[-0.01, 0.04], outline=rows,
                    bottom_xz_m=[0, 0], stations_xz_m=[[0.175, 0], [0, 0]])
        m = build(spec, depth_m=0.031)
        self.assertEqual((len(m["vertices"]), len(m["indices"])), (10, 45))
        self.assertEqual([m["vertices"][i][::2] for i in m["seam"]],
                         [[-0.35, -0.5], [0, 0.5], [0.35, -0.5]])
        self.assertEqual([s["depth_m"] for s in m["stations"]], [0, 0.031])

    def test_bad_polygons(self):
        octagon = [[-1,0], [-.7,.7], [0,1], [.7,.7], [1,0], [.7,-.7], [0,-1], [-.7,-.7]]
        shapes = {
            "too short": octagon[:2],
            "closed twice": octagon + octagon[:1],
            "duplicate": octagon[:4]+octagon[3:],
            "collinear": [[-1,0], [-.5,.5]]+octagon[2:],
            "bow tie": [[-1,-1], [1,1], [-1,1], [1,-1]],
            "three turns": [octagon[i*3 % 8] for i in range(8)],
            "bottom on edge": [[-1,-1], [1,1], [1,-1]],
            "non-star fan": [[-1,-1], [-1,1], [.2,1], [.2,.3], [.5,1], [1,1], [1,-1]],
            "wrong span": octagon[1:],
        }
        for label, points in shapes.items():
            rows = [dict(self.spec["outline"][0], uv=p) for p in points]
            spec = dict(self.spec, outline=rows, bottom_xz_m=[0, 0], stations_xz_m=[[0, 0]])
            with self.subTest(label=label), self.assertRaises(ValueError):
                build(spec, depth_m=0)

    def test_required_dimensions_and_invalid_inputs(self):
        with self.assertRaises(TypeError):
            build(self.spec)
        for key in self.spec:
            spec = self.spec.copy()
            del spec[key]
            with self.subTest(key=key), self.assertRaises(ValueError):
                build(spec, depth_m=0)
        for d in (-0.1, float("nan"), float("inf"), True, None, "0", 10**400):
            with self.subTest(depth=d), self.assertRaises(ValueError):
                build(self.spec, depth_m=d)
        for key, value in (("width_m", 0), ("length_m", -1), ("width_m", float("inf")),
                           ("grade_xz", [0, False]), ("bottom_xz_m", [0, 1]),
                           ("stations_xz_m", []), ("stations_xz_m", [[0.59, 0.39]]),
                           ("stations_xz_m", [[0, float("nan")]])):
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                build(dict(self.spec, **{key: value}), depth_m=0.05)
        for key, value in (("lip_inset_m", 0), ("lip_inset_m", 0.5), ("floor_radius_m", -1),
                           ("floor_radius_m", 0.6), ("lip_fraction", 0.8),
                           ("floor_fraction", 1.01), ("uv", [0, float("nan")])):
            spec = deepcopy(self.spec)
            spec["outline"][0][key] = value
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                build(spec, depth_m=0)

    def test_cli_export_and_rejection(self):
        with TemporaryDirectory() as folder:
            path = Path(folder)/"mesh.json"
            cmd = [sys.executable, "-B", "pothole.py", "example.json", "--out", str(path)]
            for tail in ([], ["--depth-m", "-1"]):
                result = subprocess.run(cmd+tail, cwd=HERE, capture_output=True)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertFalse(path.exists())
            subprocess.run(cmd+["--depth-m", "0.05"], cwd=HERE, check=True)
            result = subprocess.run(cmd+["--depth-m", "0"], cwd=HERE, capture_output=True)
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertEqual(path.read_bytes(), encode(self.mesh))


if __name__ == "__main__":
    unittest.main()
