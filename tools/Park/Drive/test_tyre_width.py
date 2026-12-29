"""Offline F7 geometry, negative controls and drive.csv regressions."""

import contextlib
import csv
from functools import partial
from hashlib import sha256
import io
import math
from pathlib import Path
import unittest
from unittest.mock import patch

from test_validate_drive import encode, synthetic
import tyre_width as tyre


WASHOUT = partial(tyre.vertex, 2)


class Geometry(unittest.TestCase):
    def test_rig(self):
        angles = sorted([*range(-72, 73, 6), -9, -3, 3, 9])
        self.assertEqual(list(tyre.ANGLES), angles)
        self.assertEqual(len(tyre.OFFSETS), 29)
        self.assertEqual((tyre.RADIUS, tyre.TRAVEL, tyre.HALF_WIDTH), (.315, .09, .1))

    def test_flat_bypass_and_compression(self):
        for route, x in ((0, -1.28), (3, 1.85)):
            for z in (-.85, -.63, -.2, 0., .63):
                for d in tyre.front(route, x, -.016, z - 1.275):
                    self.assertEqual(d.limited(), (-.016,) * 4)
                    self.assertEqual(d.biases(), (0.,) * 4)
        # Bypass means shifting the start on the same mesh, not flattening it.
        self.assertEqual(tyre.front(3, -1.28, 0, -1.9), tyre.front(2, -1.28, 0, -1.9))
        self.assertGreater(tyre.front(1, -1.28, 0, -1.275)[1].centre29, .049)

    def test_oblique_plane_separates_angle_and_width(self):
        # The 15 degree tangent is halfway between two sampled directions.
        slope = math.tan(math.radians(15))
        disk = .315 * (1 - math.hypot(1., slope))
        sampled = .315 * (1 - math.cos(math.radians(3)) * math.hypot(1., slope))
        for cross in (-.12, 0., .12):
            d = tyre.wheel(lambda i, j: (cross*i + slope*j)/20, 0., 0., 0.)
            rise = .1 * abs(cross)
            for got, want in zip(d, (sampled, sampled-rise, disk, disk-rise)):
                self.assertAlmostEqual(got, want, places=12)

    def test_diagonal_ridge_beats_centre_and_both_shoulders(self):
        # Synthetic negative for a centre + edges shortcut. At z=.013 the
        # ridge x+z=.05 lies between grid lines, inside a triangle diagonal.
        def ridge(i, j):
            return -.02 * abs(i + j - 1)

        d = tyre.wheel(ridge, 0., 0., .013)
        self.assertAlmostEqual(d.width29, 0., places=12)
        self.assertAlmostEqual(d.cylinder, 0., places=12)
        for x in (-.1, 0., .1):
            self.assertGreater(tyre.gaps(ridge, x, .013, 0.)[1], .001)

    def test_width_can_reach_when_centre_cannot(self):
        d = tyre.wheel(WASHOUT, -.545, 0., -.61)
        self.assertAlmostEqual(d.centre29, .095561049817, places=11)
        self.assertAlmostEqual(d.width29, .087061103992, places=11)
        self.assertAlmostEqual(d.limited().biases()[0], .002938896008, places=11)
        left, right = tyre.front(2, -1.28, 0., -1.875)
        self.assertLess(left.width29, .09)
        self.assertGreater(right.width29, .09)
        mode, side, mean = list(tyre.contacts(left, right))[-1]
        self.assertEqual((mode, side), ("limited", "front"))
        self.assertAlmostEqual(mean.width29, (.089820289567 + .09) / 2, places=11)

    def test_interior_grid_line_on_the_washout(self):
        # The winning x is -1.650. Centre and both edges all miss it.
        d = tyre.wheel(WASHOUT, -1.63, 0., -.62)
        thin = min(tyre.gaps(WASHOUT, x, -.62, 0.)[0] for x in (-1.73, -1.63, -1.53))
        self.assertAlmostEqual(d.width29, .068451771489, places=11)
        self.assertGreater(thin - d.width29, .00014)

    def test_beyond_travel(self):
        d = tyre.wheel(WASHOUT, -.545, 0., -.429)
        self.assertGreater(d.centre29 - d.cylinder, .015)
        self.assertEqual(d.limited(), (.09,) * 4)
        self.assertEqual(d.limited().biases(), (0.,) * 4)
        self.assertAlmostEqual(tyre.wheel(WASHOUT, -.545, 0., 0.).cylinder, .425)

    def test_trace_lip_anchor(self):
        # Build35 Traction35/36, trap step 285. Pose only, not logged drop_m.
        left, right = tyre.front(2, -1.27911, -.01830, -1.89812)
        for d, expected_mm in ((left, (60.301942, 54.910849, 57.917187, 51.532948)),
                               (right, (67.463888, 60.502073, 66.007135, 57.958200))):
            for gap, expected in zip(d, expected_mm):
                self.assertAlmostEqual(gap * 1000, expected, delta=.000001)

    def test_invalid_poses(self):
        for x, y, z in ((3.501, 0, 0), (0, 0, -13.686), (0, -.7, 0),
                        (math.nan, 0, 0), (0, math.inf, 0)):
            with self.subTest(x=x, y=y, z=z), self.assertRaises(ValueError):
                tyre.wheel(WASHOUT, x, y, z)


class Trace(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = encode(synthetic()).encode("utf-8-sig")
        cls.blocks = list(tyre.runs(cls.data))

    def test_all_five_blocks_and_two_distinct_traps(self):
        self.assertEqual([(n, route, len(rows)) for n, route, rows in self.blocks],
                         [(1, 0, 124), (2, 1, 124), (3, 2, 184), (4, 3, 124), (5, 2, 184)])
        for run, route, rows in self.blocks:
            for _, _, _, _, left, right in rows:
                for drop in (left, right):
                    self.assertGreaterEqual(min(drop.biases()), -1e-12)
                    self.assertGreaterEqual(drop.width29 + 1e-12, drop.cylinder)
                    if route in (0, 3):
                        self.assertEqual(drop.biases(), (0.,) * 4)
        text = io.StringIO()
        with contextlib.redirect_stdout(text):
            tyre.summary(self.blocks, sha256(self.data).hexdigest())
        self.assertIn("limited front bias_width29=7.3387@285", text.getvalue())
        self.assertIn("limited front bias_width29=5.6791@285", text.getvalue())

    def test_csv_keeps_raw_and_limited_values(self):
        text = io.StringIO()
        with contextlib.redirect_stdout(text):
            tyre.table(self.blocks)
        rows = list(csv.DictReader(io.StringIO(text.getvalue())))
        self.assertEqual(len(rows), 740 * 2 * 3)
        self.assertEqual([rows[-1][k] for k in ("run", "step", "mode", "side")],
                         ["5", "920", "limited", "front"])
        self.assertEqual(float(rows[-1]["cylinder_mm"]), 90.)
        self.assertGreater(float(rows[-4]["cylinder_mm"]), 400.)

    def test_cli_rejects_bad_trace_without_partial_output(self):
        invalid = synthetic()
        for row in invalid[4]:
            row[3] = str(-min(int(row[1]) - 5, 300) / 300)
        for data, code in ((FileNotFoundError(), 2), (b"\xff", 1), (self.data[:-8], 1),
                           (encode(invalid).encode(), 1)):
            out, err = io.StringIO(), io.StringIO()
            with patch.object(Path, "read_bytes", side_effect=[data]), \
                    contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                self.assertEqual(tyre.main(["drive.csv", "--csv"]), code)
                self.assertEqual(out.getvalue(), "")
                self.assertTrue(err.getvalue())


if __name__ == "__main__":
    unittest.main()
