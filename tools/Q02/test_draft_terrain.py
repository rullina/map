"""Standard-library-only tests of the provisional height sheet and package."""

from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from xml.etree import ElementTree

from draft_terrain import (
    ATTRIBUTION, OBJECT_FILE, PREVIEW_FILE, REPORT_FILE, ROOT, build_height_mesh, obj_text,
    verify_source, write_bundle,
)


class DraftTerrainTests(unittest.TestCase):
    def setUp(self):
        self.mesh = build_height_mesh(
            3210, 7890, 300, 300,
            lambda x, z: 80 + (x-3210)/100 + (z-7890)/200,
            height_base_m=44,
        )

    def test_complete_local_grid_has_upward_winding_and_open_boundary(self):
        vertices, faces = self.mesh.vertices, self.mesh.faces
        self.assertEqual((len(vertices), len(faces)), (121, 200))
        self.assertEqual(len(set(vertices)), 121)
        self.assertEqual(vertices[0], (0, 36, 0))
        self.assertEqual(vertices[-1], (300, 40.5, 300))
        edges = {}
        area = 0.0
        for face in faces:
            a, b, c = (vertices[i] for i in face)
            normal_y = (b[2]-a[2]) * (c[0]-a[0]) - (b[0]-a[0]) * (c[2]-a[2])
            self.assertGreater(normal_y, 0)
            area += normal_y / 2
            for source, target in zip(face, (*face[1:], face[0])):
                key = tuple(sorted((source, target)))
                edges.setdefault(key, []).append((source, target))
        self.assertEqual(area, 90_000)
        self.assertEqual(sum(len(sides)==1 for sides in edges.values()), 40)
        for sides in edges.values():
            self.assertIn(len(sides), (1, 2))
            if len(sides) == 2:
                self.assertEqual(sides[0], tuple(reversed(sides[1])))

    def test_north_diagnostic_uses_the_exported_mesh_vertices(self):
        vertices = [
            tuple(float(value) for value in line.split()[1:])
            for line in obj_text(self.mesh).splitlines() if line.startswith("v ")
        ]
        self.assertEqual([(x, y) for x, y, z in vertices if z == 0], self.mesh.north_curve())
        self.assertEqual(len(self.mesh.north_curve()), 11)

    def test_bad_extent_and_missing_height_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "exact multiple"):
            build_height_mesh(0, 0, 301, 300, lambda x, z: 80, height_base_m=44)
        with self.assertRaisesRegex(ValueError, "Non-finite"):
            build_height_mesh(0, 0, 300, 300, lambda x, z: float("nan"), height_base_m=44)

    def test_source_has_to_match_pinned_bytes(self):
        with TemporaryDirectory() as temp:
            path = Path(temp) / "synthetic.bin"
            path.write_bytes(b"synthetic raster")
            digest = sha256(b"synthetic raster").hexdigest()
            self.assertEqual(verify_source(path, digest), digest)
            path.write_bytes(b"different raster")
            with self.assertRaisesRegex(ValueError, "SHA-256 differs"):
                verify_source(path, digest)

    def test_bundle_is_repeatable_unreferenced_and_attributed(self):
        with TemporaryDirectory() as temp:
            first, second = Path(temp) / "first", Path(temp) / "second"
            for directory in (first, second):
                write_bundle(directory, self.mesh, "synthetic", 331, 1.5)
            self.assertEqual({p.name for p in first.iterdir()}, {OBJECT_FILE, PREVIEW_FILE, REPORT_FILE, "README.txt"})
            for artifact in first.iterdir():
                self.assertEqual(artifact.read_bytes(), (second/artifact.name).read_bytes())
                self.assertNotIn("3210", artifact.read_text(encoding="utf-8"))
                self.assertNotIn("7890", artifact.read_text(encoding="utf-8"))
                self.assertIn(ATTRIBUTION, artifact.read_text(encoding="utf-8"))
            svg = ElementTree.parse(first/PREVIEW_FILE)
            self.assertEqual(len(svg.findall(".//{http://www.w3.org/2000/svg}polygon")), 201)
            data = json.loads((first/REPORT_FILE).read_text(encoding="utf-8"))
            self.assertFalse(data["frame"]["is_georeferenced"])
            self.assertFalse(data["frame"]["snap_or_fit"])
            self.assertFalse(data["north_edge_diagnostic"]["accepted"])
            self.assertEqual(data["north_edge_diagnostic"]["max_abs_delta_m"], 1.5)
            with self.assertRaises(FileExistsError):
                write_bundle(first, self.mesh, "synthetic", 331, 1.5)
        with self.assertRaisesRegex(ValueError, "outside the repository"):
            write_bundle(ROOT/"must-not-be-created", self.mesh, "synthetic", 331, 1.5)


if __name__ == "__main__":
    unittest.main()
