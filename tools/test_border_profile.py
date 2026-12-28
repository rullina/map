"""Standard-library tests of the terrain profile contract, using synthetic tiles."""
import contextlib
import csv
import io
from pathlib import Path
import tempfile
import unittest

from check_border_profile import HEADER, LEGACY_HEADER, SIDES, main


class SharedBorderProfileTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.directory = Path(temp.name)
        self.cells = self.directory / "cells.csv"
        self.reference = self.directory / "reference.csv"
        self.candidate = self.directory / "candidate.csv"
        self.tiles = {
            "A": (0, 0, 3, 3),
            "B": (0, 3, 3, 6),
            "C": (3, 0, 6, 3),
            "D": (3, 3, 6, 6),
        }
        self.write_csv(self.cells, ("id", "xmin", "zmin", "xmax", "zmax"),
                       [(identifier, *box) for identifier, box in self.tiles.items()])
        self.reference_rows = [
            row for side in SIDES for row in self.samples("A", side, (0, 1, 2, 3))
        ]
        self.write_csv(self.reference, HEADER, self.reference_rows)

    @staticmethod
    def write_csv(path, header, rows):
        with path.open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(header)
            writer.writerows(rows)

    def samples(self, tile, side, offsets):
        xmin, zmin, xmax, zmax = self.tiles[tile]
        rows = []
        for offset in offsets:
            if side in ("N", "S"):
                x, z = xmin + offset, (zmin if side == "N" else zmax)
            else:
                x, z = (xmin if side == "W" else xmax), zmin + offset
            rows.append([side, offset, x, z, 15 + 0.125 * x + 0.0625 * z])
        return rows

    def invoke(self, neighbor="B", candidate=None):
        out, err = io.StringIO(), io.StringIO()
        args = ["--cells", str(self.cells), "--tile", "A",
                "--reference", str(self.reference), "--neighbor", neighbor]
        if candidate is not None:
            self.write_csv(self.candidate, HEADER, candidate)
            args += ["--candidate", str(self.candidate)]
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            status = main(args)
        return status, out.getvalue(), err.getvalue()

    def assert_rejected(self, candidate, reason, neighbor="B"):
        status, _, error = self.invoke(neighbor, candidate)
        self.assertEqual(status, 1)
        self.assertIn(reason, error)

    def test_english_and_legacy_header_match(self):
        current = self.invoke()
        self.assertEqual(current[0], 0)
        self.write_csv(self.reference, LEGACY_HEADER, self.reference_rows)
        self.assertEqual(self.invoke(), current)
        self.write_csv(self.reference, (*HEADER[:-1], "wrong"), self.reference_rows)
        self.assertNotEqual(self.invoke()[0], 0)

    def test_reference_only_leaves_neighbor_unvalidated(self):
        status, report, error = self.invoke()
        self.assertEqual((status, error), (0, ""))
        self.assertIn("A:S / B:N", report)
        self.assertIn("shared edge not validated", report)
        self.assertNotIn("profile agreement OK", report)

    def test_agreement_with_different_knots_on_both_axes(self):
        for neighbor, side in (("B", "N"), ("C", "W")):
            with self.subTest(side=side):
                rows = self.samples(neighbor, side, (0, 0.75, 1, 2, 3))
                status, report, error = self.invoke(neighbor, rows)
                self.assertEqual((status, error), (0, ""))
                self.assertIn("profile agreement OK (5 combined knots", report)

    def test_agreement_is_checked_at_breakpoints_of_either_profile(self):
        for candidate_bump in (True, False):
            with self.subTest(candidate_bump=candidate_bump):
                if candidate_bump:
                    rows = self.samples("B", "N", (0, 1, 1.5, 2, 3))
                    rows[2][4] += 0.01
                else:
                    rows = self.samples("B", "N", (0, 1, 2, 3))
                    south = self.samples("A", "S", (0, 1, 1.5, 2, 3))
                    south[2][4] += 0.01
                    other_sides = [r for r in self.reference_rows if r[0] != "S"]
                    self.write_csv(self.reference, HEADER, other_sides + south)
                self.assert_rejected(rows, "height mismatch")

    def test_technical_height_bound(self):
        rows = self.samples("B", "N", (0, 1, 2, 3))
        for row in rows:
            row[4] += 0.001
        self.assertEqual(self.invoke("B", rows)[0], 0)
        rows[1][4] += 0.00001
        self.assert_rejected(rows, "height mismatch")

    def test_rejects_reversed_order_wrong_axis_and_wrong_side(self):
        rows = self.samples("B", "N", (0, 1, 2, 3))
        self.assert_rejected(list(reversed(rows)), "both nominal endpoints")
        for r in rows:
            r[2] = 3 - r[2]
        self.assert_rejected(rows, "nominal edge or orientation")
        self.assert_rejected(self.samples("B", "S", (0, 1, 2, 3)), "only the opposite side")
        swapped = self.samples("C", "W", (0, 1, 2, 3))
        for r in swapped:
            r[2], r[3] = r[3], r[2]
        self.assert_rejected(swapped, "nominal edge or orientation", "C")

    def test_rejects_corner_touch_instead_of_full_shared_side(self):
        self.assert_rejected(self.samples("D", "N", (0, 1, 2, 3)), "full nominal edge", "D")

    def test_rejects_missing_endpoint_gap_and_missing_metre_anchor(self):
        for offsets, reason in (((0.25, 1, 2, 3), "both nominal endpoints"),
                                ((0, 1, 3), "gap exceeds"),
                                ((0, 0.5, 1.5, 2, 3), "missing whole-metre anchor")):
            with self.subTest(offsets=offsets):
                self.assert_rejected(self.samples("B", "N", offsets), reason)

    def test_rejects_duplicate_and_nonmonotone_offsets(self):
        for offsets in ((0, 1, 1, 2, 3), (0, 0.6, 0.5, 1, 2, 3)):
            with self.subTest(offsets=offsets):
                self.assert_rejected(self.samples("B", "N", offsets), "nonmonotone or duplicated")

    def test_rejects_bad_schema_and_nonfinite_samples_without_echoing_them(self):
        rows = self.samples("B", "N", (0, 1, 2, 3))
        for bad in ("nan", "inf", "private_invalid_value"):
            rows[1][4] = bad
            status, _, error = self.invoke("B", rows)
            self.assertEqual(status, 1)
            self.assertIn("expected a finite number", error)
            self.assertNotIn(bad, error)
        rows[1].pop()
        self.assert_rejected(rows, "expected an edge and four numeric columns")

    def test_reference_rejects_inconsistent_corner(self):
        self.reference_rows[0][4] += 0.01
        self.write_csv(self.reference, HEADER, self.reference_rows)
        status, _, error = self.invoke()
        self.assertEqual(status, 1)
        self.assertIn("inconsistent corner", error)


if __name__ == "__main__":
    unittest.main()
