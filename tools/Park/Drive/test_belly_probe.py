"""F7 box/triangle tests and validated synthetic drive.csv controls."""

import math
import unittest

import belly_probe as probe
from test_validate_drive import encode, synthetic


# Traction35/36, route 2, step 345. Trace SHA-256 begins f21c85c24d74a6b3.
ORIGIN = (-1.27901, -.08093, -1.70323)


class GeometryTests(unittest.TestCase):
    def test_box_bottom_and_sign(self):
        # Before the 80 settling ticks, the spawn origin is 25 mm above the lane.
        for y, expected in ((.025, .170), (0, .145), (-.145, 0), (-.150, -.005)):
            with self.subTest(y=y):
                hit = probe.minimum(-1.28, y, -7)
                self.assertAlmostEqual(hit.gap_m, expected)
                self.assertAlmostEqual(hit.pad_local_x_m, -.76)
                self.assertAlmostEqual(hit.pad_local_z_m, 1.92)

    def test_pitch_about_body_origin(self):
        for degrees in (-5, 5):
            angle = math.radians(degrees)
            b = math.copysign(1.92, degrees)
            hit = probe.minimum(-1.28, .025, -7, degrees)
            self.assertAlmostEqual(hit.pad_local_z_m, b)
            self.assertAlmostEqual(hit.lane_z_m, -7 + .145 * math.sin(angle) + b * math.cos(angle))
            self.assertAlmostEqual(hit.gap_m, .025 + .145 * math.cos(angle) - b * math.sin(angle))

    def test_profile_knots_taper_and_bypass(self):
        self.assertAlmostEqual(probe.channel(-26, 0), -.425)
        self.assertAlmostEqual(probe.channel(-26, -14), -.14654973028)
        self.assertAlmostEqual(probe.channel(-26, 17), -.0011241544)
        self.assertAlmostEqual(probe.channel(-64, 0), -.31685320175)
        self.assertEqual(probe.channel(37, 0), 0)
        self.assertAlmostEqual(probe.minimum(1.85, 0, 0).gap_m, .145)

    def test_interior_knot_and_excluded_peak(self):
        def peaks(i, j):
            return {(8, -7): -.02, (17, 0): .3}.get((i, j), -.1)

        hit = probe.minimum(0, 0, 0, node=peaks)
        self.assertAlmostEqual(hit.gap_m, .165)
        self.assertAlmostEqual(hit.lane_x_m, .4)
        self.assertAlmostEqual(hit.lane_z_m, -.35)

    def test_edge_diagonal_intersection_beats_grid_crossings(self):
        # Clip a ridge a quarter-cell from its high end, on each edge axis.
        def ridge(i, j):
            return {(0, 1): 1., (1, 0): .2}.get((i, j), 0.)

        side = probe.minimum(.76 + .0125, 0, 0, node=ridge)
        rear = probe.minimum(0, 0, 1.92 + .0125, node=lambda i, j: ridge(j, i))
        for hit, x, z in ((side, .0125, .0375), (rear, .0375, .0125)):
            self.assertAlmostEqual(hit.lane_x_m, x)
            self.assertAlmostEqual(hit.lane_z_m, z)
            self.assertAlmostEqual(hit.road_y_m, .8)
            self.assertAlmostEqual(hit.gap_m, -.655)

    def test_corner_on_inclined_surface(self):
        hit = probe.minimum(0, 0, 0, node=lambda i, j: .05 * (.1 * i + .2 * j))
        self.assertAlmostEqual(hit.lane_x_m, .76)
        self.assertAlmostEqual(hit.lane_z_m, 1.92)
        self.assertAlmostEqual(hit.gap_m, .145 - .076 - .384)

    def test_trace_anchor_and_possible_touch(self):
        hit = probe.minimum(*ORIGIN)
        self.assertAlmostEqual(hit.gap_m, .06407)
        self.assertAlmostEqual(hit.lane_x_m, -1.95)
        self.assertAlmostEqual(hit.lane_z_m, -.85)
        self.assertAlmostEqual(hit.pad_local_z_m, .85323)
        trial = probe._sensitivity(ORIGIN)
        self.assertAlmostEqual(trial["gap_at_5_deg_m"], -.010024076)
        zero = trial["zero_example"]
        self.assertAlmostEqual(zero["pitch_deg"], 4.321956, places=5)
        self.assertLess(abs(zero["gap_m"]), 2e-9)
        self.assertAlmostEqual(zero["lane_z_m"], -.85)

    def test_floating_pad_negative(self):
        # Same lane, body position and pitch. Only the box bottom moves.
        level = probe.minimum(*ORIGIN)
        lifted = probe.minimum(*ORIGIN, bottom=probe.BOTTOM + .25)
        self.assertAlmostEqual(lifted.gap_m - level.gap_m, .25)
        self.assertEqual(lifted[1:3], level[1:3])
        hit = probe.minimum(*ORIGIN, 5)
        raised = probe.minimum(*ORIGIN, 5, bottom=probe.BOTTOM + .25)
        self.assertLess(hit.gap_m, 0)
        self.assertGreater(raised.gap_m, .23)
        self.assertAlmostEqual(raised.gap_m - hit.gap_m, .25 / math.cos(math.radians(5)))
        self.assertEqual(raised[1:3], hit[1:3])

    def test_mesh_boundary_and_invalid_pose(self):
        probe.minimum(2.84, 0, -12.08)
        for pose in ((2.841, 0, 0), (0, 0, -12.081), (0, math.nan, 0),
                     (math.inf, 0, 0), (0, 0, 0, 90), (0, 0, 0, -90)):
            with self.subTest(pose=pose), self.assertRaises(ValueError):
                probe.minimum(*pose)


class TraceTests(unittest.TestCase):
    def test_distinct_repeats_flags_do_not_force_geometry(self):
        blocks = synthetic()
        # Same detector inputs. One held body just touches, the other floats.
        for row in blocks[2]:
            if int(row[1]) >= 325:
                row[3] = "-0.14500"
        runs = probe.analyze(encode(blocks).encode("utf-8-sig"))["runs"]
        self.assertEqual([(r["run"], r["samples"]) for r in runs], [(3, 184), (5, 184)])
        self.assertEqual([r["level_minimum"]["step"] for r in runs], [325, 320])
        for run in runs:
            self.assertIsNone(run["first_zero_front_N_step"])
            self.assertEqual(run["first_support_step"], 325)
            self.assertEqual(run["first_stuck_step"], 620)
            self.assertIsNone(run["pitch_test_at_level_minimum"]["zero_example"])
            hit = run["level_minimum_while_stuck"]
            self.assertEqual(hit["step"], 620)
            self.assertTrue(hit["support"] and hit["stuck"])
        self.assertAlmostEqual(runs[0]["level_minimum_while_stuck"]["gap_m"], 0)
        self.assertAlmostEqual(runs[1]["level_minimum_while_stuck"]["gap_m"], .145)

    def test_reject_bad_control_or_incomplete_repeat(self):
        blocks = synthetic()
        blocks[3][30][9] = "True"
        with self.assertRaisesRegex(ValueError, "false support"):
            probe.analyze(encode(blocks).encode())
        blocks = synthetic()
        blocks[-1].pop()
        with self.assertRaisesRegex(ValueError, "unexpected EOF"):
            probe.analyze(encode(blocks).encode())


if __name__ == "__main__":
    unittest.main()
