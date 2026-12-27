"""Offline Q04 audit. Run with --root MAP --source Model16/Q04 [--baked MAP]."""
import argparse
from collections import Counter
from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
import shapely as sh

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[3])
parser.add_argument("--source", type=Path, default=Path("D:/Unity/Projects/Tavda-Map/Model16/Q04"))
parser.add_argument("--baked", type=Path, help="HQ tree containing generated Details")
args, remaining = parser.parse_known_args() if __name__ == "__main__" else (parser.parse_args([]), [])
stream = args.root / "Assets/StreamingAssets"
source = args.source
sys.path[:0] = [str(Path(__file__).resolve().parents[2] / "District16"),
                str(args.root / "tools/District15")]
import proletarskaya as p
from geometry import GLB
from probe import load_part


def read(path):
    return json.loads(path.read_bytes())


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def records(vertices, groups):
    # One record per rendered triangle. Include tint, winding and corner normals.
    return [(name, rgb, t.tobytes()) for name, rgb, ids in groups for t in vertices[ids]]


def world(vertices, groups, origin):
    return np.concatenate([vertices[ids, :3] + origin for _, _, ids in groups])


def glb_parts(path):
    mesh = GLB(path)
    result = {}
    for index in mesh.j["scenes"][0]["nodes"]:
        node = mesh.j["nodes"][index]
        if set(node) != {"mesh", "name"}:
            raise ValueError("Expected baked identity nodes")
        chunks = []
        for primitive in mesh.j["meshes"][node["mesh"]]["primitives"]:
            xyz = mesh.array(primitive["attributes"]["POSITION"])
            ids = mesh.array(primitive["indices"]).reshape(-1, 3)
            if ids.max() >= len(xyz) or ids.min() < 0:
                raise ValueError("GLB index")
            chunks.append(xyz[ids].astype(float))
        result[node["name"]] = np.concatenate(chunks)
    return result


def heights(tri, x, z):
    """Intersections with a vertical line, including both sides of a seam."""
    a, b, c = tri.transpose(1, 0, 2)
    u, v = b-a, c-a
    det = u[:, 0]*v[:, 2] - u[:, 2]*v[:, 0]
    ok = abs(det) > 1e-10
    det[~ok] = 1
    s = ((x-a[:, 0])*v[:, 2] - (z-a[:, 2])*v[:, 0])/det
    t = ((z-a[:, 2])*u[:, 0] - (x-a[:, 0])*u[:, 2])/det
    ok &= (s >= -1e-7) & (t >= -1e-7) & (s+t <= 1.0000001)
    return (a[:, 1]+s*u[:, 1]+t*v[:, 1])[ok]


def footprint(tri):
    polygons = sh.polygons(tri[:, :, [0, 2]])
    return sh.union_all(polygons[sh.area(polygons) > 1e-10])


class East(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(dir=Path.cwd())
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.out = Path(cls.tmp.name)
        cls.item, = read(source / "placement.json")["objects"]
        cls.obj = {k: cls.item[k] for k in ("id", "address", "epoch", "world_xyz", "front_eye", "target")}
        cls.obj.update(cell="Q04", replaces=128848219, frame=0)
        cls.rows = p.parts(source, cls.obj, p.PIN, stream=stream, output=cls.out)
        cls.site = read(source / "site.json")
        cls.offset = np.array(cls.obj["world_xyz"])
        cls.checks = read(source / "checks.json")
        cls.rules = read(source / "suppression.json")["variants"]
        cls.meshes = {k: glb_parts(source / cls.item[k]) for k in ("glb", "collision")}
        cls.tris = {k: np.concatenate(list(v.values()))+cls.offset for k, v in cls.meshes.items()}
        cls.ground = {}
        cls.other = []
        cls.roads = []
        for cell in ("q04", "q05"):
            for mod in read(stream / f"quarters/{cell}_override.json")["modules"]:
                name = mod["cache"]
                v, g = load_part(stream / "quarters" / name)
                if "ground" in name:
                    cls.ground[cell] = world(v, g, mod["origin_world"])
                    cls.roads.extend(v[t, :3]+mod["origin_world"] for n, _, t in g
                                     if n in ("road_shoulder", "gravel_road", "unpaved_estimate", "sidewalk_grey"))
                elif cell == "q05":
                    cls.other.append(world(v, g, mod["origin_world"]))
        d = read(stream / "quarters/district.json")
        cls.walk = (np.array(d["walk_vertices"])+d["origin_world"])[np.array(d["walk_triangles"]).reshape(-1, 3)]
        cls.old = np.concatenate([world(*load_part(stream / "East" / name), p.ORIGIN) for name in p.NAMES])
        cls.rest = np.concatenate([world(*load_part(cls.out / r["file"]), r["origin"]) for r in cls.rows])

    def test_exact_complement_and_colliders(self):
        replacement = args.root / "Studies/Q04/replacement.json"
        self.assertEqual(digest(replacement.read_bytes()),
                         "83dd5f1437902712be9ae779cfc1bbc013aa38093a3a6e5e9ec560a3c6b32224")
        properties = read(replacement)["properties"]
        self.assertEqual(len(properties), 6)
        self.assertEqual(len(self.rows), 2)
        for name, row, count, split in zip(p.NAMES, self.rows, [(179, 110), (1206, 246)],
                                            [(21, 12, 36), (420, 20, 520)]):
            key = Path(name).stem[4:]
            self.assertEqual(row["target"], "Q04/East studies/Retained " + name)
            self.assertEqual(row["origin"], [-919, 34, -356])
            self.assertEqual((row["previousFaces"], row["triangles"]), count)
            self.assertEqual((row["previousSolid"], row["physical"]), count)
            before = stream / "East" / name
            after = self.out / row["file"]
            self.assertEqual(digest(before.read_bytes()), row["source"])
            self.assertEqual(digest(after.read_bytes()), row["sha256"])
            v, groups = load_part(before)
            w, retained = load_part(after)
            ids = self.rules["East/"+name]["remove"]
            expected = [(n, rgb, np.delete(t, ids.get(n, []), axis=0)) for n, rgb, t in groups]
            self.assertEqual(records(w, retained), records(v, expected))
            # All materials are solid. In particular q04_glass is distinct from glass_s1.
            self.assertFalse(any(n.startswith(("paint_", "trim_window", "yard_", "print_", "bloom_",
                                               "foliage_", "bush_")) or n == "glass_s1" for n, _, _ in groups))
            indices = np.vstack([t for _, _, t in retained])
            np.testing.assert_array_equal(np.unique(indices), np.arange(len(w)))
            np.testing.assert_array_equal(w[indices], v[np.vstack([t for _, _, t in expected])])
            removed = [(n, rgb, t[ids[n]]) for n, rgb, t in groups if n in ids]
            cut = world(v, removed, row["origin"])
            north = int((cut[:, :, 2].max(1) < -506).sum())
            south = int((cut[:, :, 2].min(1) >= -506).sum())
            self.assertEqual((north, len(cut)-north-south, south), split)
            # Independent oracle from the six older per-property selections.
            original, full = load_part(stream / "quarters" / name)
            neighbors = Counter()
            for prop in properties.values():
                selection = prop["remove"][key]
                batch = [(n, rgb, t[selection[n]]) for n, rgb, t in full if n in selection]
                faces = Counter(records(original, batch))
                if prop["way"] == 128848219:
                    self.assertEqual(faces, Counter(records(v, removed)))
                else:
                    neighbors.update(faces)
            self.assertEqual(neighbors, Counter(records(w, retained)))

    def test_idempotence_conflict_and_rollback(self):
        snapshot = {path.name: path.read_bytes() for path in self.out.iterdir()}
        self.assertEqual(len(snapshot), 4)
        self.assertEqual(self.rows, p.parts(source, self.obj, p.PIN, stream=stream, output=self.out))
        self.assertEqual(snapshot, {path.name: path.read_bytes() for path in self.out.iterdir()})
        with tempfile.TemporaryDirectory(dir=self.out) as tmp:
            conflict = Path(tmp) / (self.rows[1]["file"] + ".meta")
            conflict.write_bytes(b"other owner")
            with self.assertRaisesRegex(ValueError, "existing file differs"):
                p.parts(source, self.obj, p.PIN, stream=stream, output=tmp)
            self.assertEqual({x.name: x.read_bytes() for x in Path(tmp).iterdir()},
                             {conflict.name: b"other owner"})
        for name, row in zip(p.NAMES, self.rows):
            self.assertEqual(digest((stream / "East" / name).read_bytes()), row["source"])

    def test_reject_bad_inputs(self):
        for key, value in dict(id="Q05-128848219", epoch="2019-06", cell="Q05", frame=1,
                               replaces=128848220, world_xyz=[0, 0, 0], yaw=-16.5656, scale=[-1, 1, 1],
                               verticalFov=69, target=[0, 0, 0], front_eye=[0, 0, 0]).items():
            with self.subTest(key=key), self.assertRaises(ValueError):
                p.prepare(source, dict(self.obj, **{key: value}), p.PIN, stream=stream)
        for key in p.PIN:
            with self.subTest(pin=key), self.assertRaises(ValueError):
                p.prepare(source, self.obj, dict(p.PIN, **{key: None}), stream=stream)
        raw = (stream / "East" / p.NAMES[0]).read_bytes()
        module = read(stream / "East/index.json")["parts"][0]
        rule = self.rules["East/"+p.NAMES[0]]
        for bad in ([-1], [54], [True], [0, 0], [1.0], []):
            altered = deepcopy(rule)
            altered["remove"]["plinth_s1_grey"] = bad
            with self.assertRaises(ValueError):
                p._split(raw, module, altered)
        for invalid in (raw+b"!", raw[:-4]+struct.pack("<i", -1), raw[:-4]+struct.pack("<i", 537)):
            with self.assertRaises(ValueError):
                p._split(invalid, module, rule)
        # Simulate passing the wrong variant or a previously filtered cache.
        read_bytes = Path.read_bytes
        for wrong in (stream / "quarters" / p.NAMES[0], self.out / self.rows[0]["file"]):
            def swap(path):
                return read_bytes(wrong if path == stream / "East" / p.NAMES[0] else path)
            with patch.object(Path, "read_bytes", swap), self.assertRaisesRegex(ValueError, "SHA-256"):
                p.prepare(source, self.obj, p.PIN, stream=stream)

    def test_world_and_neighbor_clearance(self):
        self.assertEqual(self.site["origin"], self.offset.tolist())
        for key, tri in self.tris.items():
            check = self.checks[key]
            self.assertEqual(len(tri), check["triangle_count"])
            np.testing.assert_allclose([tri.min((0, 1)), tri.max((0, 1))],
                                       check["world_xyz_bounds"], rtol=0, atol=1e-6)
            self.assertLess(tri[:, :, 2].min(), -506)
            self.assertGreater(tri[:, :, 2].max(), -506)
            # Per-node hulls overestimate the occupied area. Include vertical faces.
            hulls = [sh.MultiPoint((v+self.offset)[:, :, [0, 2]].reshape(-1, 2)).convex_hull
                     for v in self.meshes[key].values()]
            envelope = sh.union_all(hulls)
            for triangles in (self.rest, *self.other):
                faces = sh.convex_hull(sh.multipoints(triangles[:, :, [0, 2]]))
                self.assertGreater(sh.distance(envelope, faces).min(), .001)
            self.assertGreater(footprint(tri).distance(footprint(np.concatenate(self.roads))), .06)

    def test_walk_and_step_seams(self):
        stations = set(np.linspace(-840, -804, 73))
        for tri in self.ground.values():
            stations.update(x for x, _, z in tri.reshape(-1, 3) if abs(z+506) < 1e-6 and -852 < x < -796)
        for x in stations:
            values = [heights(t, x, -506) for t in (*self.ground.values(), self.walk)]
            self.assertTrue(all(map(len, values)))
            self.assertLess(np.ptp(np.concatenate(values)), .001)
        eye = self.obj["front_eye"]
        self.assertAlmostEqual(eye[1]-max(heights(self.walk, eye[0], eye[2])), 1.72, delta=.001)
        c, s = self.site["rotation"]
        width = self.site["dimension"][0]
        for i, entry in enumerate(self.site["entries"], 1):
            label = f"Court {i} | terraced"
            stairs = [next(v for n, v in parts.items() if label in n)+self.offset
                      for parts in self.meshes.values()]
            for lateral in (-.61, 0, .61):
                v = entry["station"] + lateral
                u = -width-entry["end"]
                levels = []
                for shift in [-.022]+[.16+.304*j for j in range(entry["count"])]:
                    x, z = self.offset[[0, 2]] + [(u+shift)*c+v*s, (u+shift)*s-v*c]
                    base = max(heights(self.walk, x, z))
                    floor = self.ground["q04" if z >= -506 else "q05"]
                    self.assertAlmostEqual(base, max(heights(floor, x, z)), delta=.001)
                    if shift < 0:
                        levels.append(base)
                    else:
                        top, solid = [max(heights(t, x, z)) for t in stairs]
                        self.assertAlmostEqual(top, solid, delta=.0001)
                        self.assertGreater(top, base)
                        levels.append(top)
                self.assertTrue(np.all((np.diff(levels) > 0) & (np.diff(levels) < .19)))
                self.assertAlmostEqual(levels[-1]-self.offset[1], .918, delta=.0001)
        print("Seam stations", len(stations), "and 63 tread pairs")

    def test_three_state_probes_and_fov(self):
        poses = read(source / "poses.json")
        a, b = poses["entrance"], poses["before-entrance"]
        for field in ("eye", "target", "width", "height", "hfov", "vfov", "scale_percent"):
            self.assertEqual(a[field], b[field])
        self.assertEqual((a["eye"], a["target"]), (self.obj["front_eye"], self.obj["target"]))
        vfov = 2*math.atan(math.tan(math.radians(a["hfov"]/2))*a["height"]/a["width"])
        self.assertAlmostEqual(math.degrees(vfov), p.PIN["verticalFov"], places=8)
        # Restore from both original files. Check all intersections in the near
        # interval so a nearer replacement cannot hide a stale proxy hit.
        restored = np.concatenate([world(*load_part(stream / "East" / name), p.ORIGIN)
                                   for name in p.NAMES])
        np.testing.assert_array_equal(restored, self.old)
        c, s = self.site["rotation"]
        basis = np.array([[0, c, s], [1, 0, 0], [0, s, -c]])
        for key in ("glb", "collision"):
            active = np.concatenate([self.rest, self.tris[key]])
            states = [self.old, active, restored]
            local = [(tri-self.offset)@basis for tri in states]
            for entry, old in zip(self.site["entries"], (3.100774, 3.093989, 3.089590)):
                for tri, expected in zip(local, (old, 2.989, old)):
                    d = heights(tri, 1.88, entry["station"]) + self.site["dimension"][0] + 3
                    self.assertAlmostEqual(min(d[d > 0]), expected, delta=.00001)
                    if expected == 2.989:
                        self.assertFalse(np.any(abs(d-old) < .001))
            for x, z, visual in ((-820, -515, 45.857542), (-825, -495, 45.862542),
                                 (-822, -506.1, 45.857542), (-822, -505.9, 45.857542)):
                old = 45.792889
                peak = visual if key == "glb" else 45.801542
                hits = [heights(t, x, z) for t in states]
                np.testing.assert_allclose([max(h) for h in hits], [old, peak, old], atol=.00001, rtol=0)
                # The visual membrane underside is just 0.653 mm above the old
                # roof. Check provenance and every intersection, not proximity.
                self.assertEqual(len(heights(self.rest, x, z)), 0)
                np.testing.assert_array_equal(hits[1], heights(self.tris[key], x, z))
            for tri in states:
                self.assertAlmostEqual(max(heights(tri, -1041.640892, -501.290222)),
                                       36.269982, delta=.00001)

    def test_optional_hq_payloads(self):
        if not args.baked:
            self.skipTest("Supply --baked for generated HQ output")
        folder = args.baked / "Assets/StreamingAssets/Details"
        obj, = [o for o in read(folder / "parcels.json")["objects"] if o["id"] == p.ID]
        self.assertEqual(obj["retained"], self.rows)
        for k, value in self.obj.items():
            self.assertEqual(obj[k], value)
        self.assertEqual(obj["verticalFov"], p.PIN["verticalFov"])
        for row in self.rows:
            self.assertEqual((folder / row["file"]).read_bytes(), (self.out / row["file"]).read_bytes())
        for key in ("glb", "collision"):
            record = obj[key]
            raw = (folder / record["file"]).read_bytes()
            self.assertEqual(digest(raw), record["sha256"])
            self.assertEqual(record["source"], p.PIN[key])
            magic, nv, ni, batches = struct.unpack_from("<4sIII", raw)
            self.assertEqual((magic, ni, batches), (b"TVD1", 3*len(self.tris[key]), len(record["materials"])))
            xyz = np.ndarray((nv, 3), "<f4", raw, 16, (36, 4))
            indices = np.frombuffer(raw, "<u4", offset=16+36*nv).reshape(-1, 3)
            self.assertLess(indices.max(), nv)
            actual = xyz[indices]+obj["world_xyz"]
            self.assertEqual(Counter(t.tobytes() for t in actual),
                             Counter(t.tobytes() for t in self.tris[key]))


if __name__ == "__main__":
    unittest.main(argv=[sys.argv[0], *remaining])
