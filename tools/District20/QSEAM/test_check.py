"""Replay seam regressions against cuts and records from the pinned Q33 export."""
from dataclasses import replace
import math
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import check


class SeamTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        (cls.report, cls.border, _, cls.south, cls.west, cls.profile,
         cls.exits, cls.expected, cls.info) = check.baseline(ROOT)
        path = ROOT / "docs/Q33/seams.csv"
        cls.rows = check.seam_rows(path, "S", "Q32")
        # Reciprocal records for the test control. Candidate mode reads the real Q32 CSV.
        cls.control = [
            ["N", "Q33", *row[2:10], str((float(row[10]) + 180) % 360), *row[11:]]
            for row in cls.rows
        ]

    def crossings(self, rows):
        return check.crossing_map(rows, "N", "Q33", self.south)

    def edited_exit(self, field, value):
        rows = [row.copy() for row in self.control]
        rows[0][field] = str(value)
        return rows

    def test_real_baseline(self):
        self.assertEqual(self.report["q33_exits"], 7)
        self.assertLess(self.report["q33_profile"]["height_m"], 1e-6)
        self.assertLess(self.report["q33_widths"]["material_rgb_m"], .0001)
        self.assertEqual(self.report["q33_q14_corner"]["adjacent_unverified_cell"], "Q13")

    def test_reciprocal_control_and_missing_crossing(self):
        check.reciprocal(self.exits, self.crossings(self.control))
        with self.assertRaisesRegex(ValueError, r"Crossings missing \[46033707\]"):
            self.crossings(self.control[1:])

    def test_extra_and_duplicate_crossing(self):
        with self.assertRaisesRegex(ValueError, r"extra \[999\]"):
            self.crossings(self.control + [["N", "Q33", "999", *self.control[0][3:]]])
        with self.assertRaisesRegex(ValueError, "duplicate crossing"):
            self.crossings(self.control + self.control[:1])

    def test_side_neighbor_numeric_and_physical_crossing(self):
        for field, value, reason in (
            (0, "S", "wrong side"), (1, "Q13", "wrong side"), (4, "nan", "invalid"),
            (5, 94.0002, "invalid"), (4, -450, "outside rendered road"),
            (8, 0, "crossing Y"), (9, 0, "crossing Y"),
        ):
            with self.subTest(field=field, value=value), self.assertRaisesRegex(ValueError, reason):
                self.crossings(self.edited_exit(field, value))

    def test_reverse_tangent_and_angular_threshold(self):
        heading = float(self.control[0][10])
        for angle in (heading + 180, 90):
            with self.assertRaisesRegex(ValueError, "heading is not outward"):
                self.crossings(self.edited_exit(10, angle))
        for delta in (-360, .1, -.1):
            check.reciprocal(self.exits, self.crossings(self.edited_exit(10, heading + delta)))
        for delta in (.10001, -.10001):
            with self.assertRaisesRegex(ValueError, "nonreciprocal heading"):
                check.reciprocal(self.exits, self.crossings(self.edited_exit(10, heading + delta)))

    def test_width_and_surface_threshold(self):
        width = float(self.control[0][11])
        check.reciprocal(self.exits, self.crossings(self.edited_exit(11, width + .001)))
        for field, value in ((11, width + .00101), (12, "sand")):
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "nonreciprocal"):
                check.reciprocal(self.exits, self.crossings(self.edited_exit(field, value)))

    def test_hole_overlap_and_missing_endpoint(self):
        for bad in (self.south[:1] + self.south[2:],
                    self.south[:1] + self.south,
                    self.south[:-1]):
            with self.subTest(length=len(bad)), self.assertRaisesRegex(
                    ValueError, "boundary gap or overlap|missing endpoint"):
                check.compare(self.south, bad)

    def test_relabel_shoulder_and_change_rgb(self):
        for material in (("terrain_grass", "94a365"), ("road_shoulder", "000000")):
            bad = check.materials(self.south)
            index = next(i for i, row in enumerate(bad)
                         if row.material[0] == "road_shoulder" and row.end - row.start > .05)
            bad[index] = replace(bad[index], material=material)
            with self.assertRaisesRegex(ValueError, "material/RGB mismatch"):
                check.compare(self.expected, bad)

    def test_cumulative_oblique_shoulder_shift(self):
        for delta, passes in ((.00049, True), (.0005, True), (.00051, False)):
            bad = self.expected.copy()
            center = bad[1]
            bad[0] = replace(bad[0], end=center.start + delta)
            bad[1] = replace(center, start=center.start + delta, end=center.end + delta)
            bad[2] = replace(bad[2], start=center.end + delta)
            if passes:
                self.assertTrue(math.isclose(check.compare(self.expected, bad)["material_rgb_m"],
                                             delta * 2, abs_tol=1e-12))
            else:
                with self.assertRaisesRegex(ValueError, "material/RGB mismatch"):
                    check.compare(self.expected, bad)

    def test_submetre_mesh_height_and_one_millimetre_limit(self):
        for delta, passes in ((.001, True), (.00101, False)):
            bad = self.south.copy()
            piece = bad[0]
            at = piece.start + min((piece.end - piece.start) / 2, .01)
            raised = piece.height(at) + delta
            bad[0:1] = [replace(piece, end=at, y1=raised), replace(piece, start=at, y0=raised)]
            if passes:
                self.assertAlmostEqual(check.compare(self.south, bad)["height_m"], delta)
            else:
                with self.assertRaisesRegex(ValueError, "height mismatch"):
                    check.compare(self.south, bad)
                with self.assertRaisesRegex(ValueError, "cache/profile height mismatch"):
                    check.profile_check(bad, self.profile, self.border, "Q33")

    def test_corner_endpoint_material_and_height(self):
        for updates, reason in (
            (dict(material=("terrain_grass", "94a365")), "endpoint lacks continuous gravel"),
            (dict(y0=self.south[0].y0 + .00101), "endpoint height mismatch"),
        ):
            bad = [replace(self.south[0], **updates), *self.south[1:]]
            with self.subTest(updates=updates), self.assertRaisesRegex(ValueError, reason):
                check.corner(bad, self.west, self.info)

    def test_removed_whole_metre_anchor_and_shifted_corner(self):
        path = ROOT / "docs/Q33/border_heights.csv"
        boxes = self.border.load_bounds(ROOT / "map/cells.csv")
        profiles = self.border.load_profiles(path, "Q33")
        south = profiles["S"]
        missing = [s for s in south if s.offset != 1]
        with self.assertRaisesRegex(ValueError, "missing whole-metre anchor|gap exceeds"):
            self.border.edge_curve(missing, boxes["Q33"], "S", "Q33")
        profiles["S"] = [replace(south[0], height=south[0].height + .00101), *south[1:]]
        with patch.object(self.border, "load_profiles", return_value=profiles):
            with self.assertRaisesRegex(ValueError, "inconsistent corner"):
                self.border.reference_curves(path, boxes["Q33"])

    def test_relabel_shoulder_in_binary_cache(self):
        path = ROOT / check.QUARTERS / "q33_ground.bytes"
        source = path.read_bytes()
        marker = b"\x0droad_shoulder\x99\x85\x65"
        self.assertEqual(source.count(marker), 1)
        bad = source.replace(marker, b"\x0droad_shoulder\x00\x00\x00")
        read_bytes = Path.read_bytes

        def read(candidate):
            return bad if candidate == path else read_bytes(candidate)

        box = self.border.load_bounds(ROOT / "map/cells.csv")["Q33"]
        with patch.object(Path, "read_bytes", read):
            actual = check.section(ROOT, "Q33", check.Z, box)
        with self.assertRaisesRegex(ValueError, "material/RGB mismatch"):
            check.compare(self.expected, check.materials(actual))


    def test_remove_off_axis_shoulder_with_endpoint_intact(self):
        west = [replace(r, material=("terrain_grass", "94a365"))
                if r.start >= check.LO - 1 and r.material[0] == "road_shoulder" else r
                for r in self.west]
        self.assertEqual(west[-1], self.west[-1])
        with self.assertRaisesRegex(ValueError, "Q14 corner approach: material/RGB mismatch"):
            check.corner(self.south, west, self.info)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Supply the pinned Map checkout path.")
    ROOT = Path(sys.argv.pop()).resolve()
    unittest.main(verbosity=2)
