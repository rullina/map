"""Static F7 geometry and independent analytic controls. Run with python -B."""

import math
import unittest

import bowl_depth as bd


class GeometryTests(unittest.TestCase):
    def test_v_tangencies(self):
        # R=1 and wall slope 3/4 give a 3-4-5 triangle on each side.
        v = bd.Section([(-2, 0), (-1, 0), (0, .75), (1, 0), (2, 0)])
        hit = v.lowest(-1, 1, 1)
        self.assertAlmostEqual(hit.z, 0, delta=1e-10)
        self.assertAlmostEqual(abs(hit.contact_z), .6, delta=1e-10)
        self.assertAlmostEqual(hit.drop, .5, delta=1e-10)
        self.assertLess(hit.drop, v.at(0))

    def test_rims_bridge_a_deep_cut(self):
        # Tangencies would lie outside the walls. The rims at ±3 support R=5.
        v = bd.Section([(-8, 0), (-3, 0), (0, 4), (3, 0), (8, 0)])
        hit = v.lowest(-3, 3, 5)
        self.assertEqual(abs(hit.contact_z), 3)
        self.assertAlmostEqual(hit.drop, 5 - math.sqrt(25 - 9), delta=1e-10)

    def test_flat_bottom_reaches_full_depth(self):
        floor = bd.Section([(-3, 0), (-2, .5), (2, .5), (3, 0)])
        for rays in (False, True):
            self.assertEqual(floor.lowest(-2, 2, 1, rays=rays).drop, .5)

    def test_saddle_distinguishes_both_diagonals_and_bilinear(self):
        rows = [(0, 1, 0), (1, 0, 1)]
        self.assertEqual(bd.cut(rows, .5).at(.5), 0)
        self.assertEqual(bd.cut(rows, .5, "flipped").at(.5), 1)
        self.assertEqual(bd.cut(rows, .5, "bilinear").at(.5), .5)
        strip = bd.cut(rows, .25)
        self.assertEqual(strip.z, (0, .75, 1))
        self.assertEqual([strip.at(z) for z in (.5, .75, .875)], [.25, 0, .125])

    def test_no_extrapolation_or_unsupported_search(self):
        section = bd.Section([(-1, 0), (0, .5), (1, 0)])
        for fn in (section.disk, section.rays):
            with self.assertRaisesRegex(ValueError, "coverage"):
                fn(-.01, 1)
            with self.assertRaisesRegex(ValueError, "radius"):
                fn(0, 0)
        with self.assertRaisesRegex(ValueError, "coverage"):
            section.lowest(-.5, .51, .5)
        with self.assertRaisesRegex(ValueError, "outside"):
            section.at(1.01)
        double = bd.Section([(-2, 0), (-1, 1), (0, 0), (1, 1), (2, 0)])
        with self.assertRaisesRegex(ValueError, "monotone"):
            double.lowest()

    def test_invalid_knots(self):
        for points in ([], [(0, 0)], [(0, 1), (0, 0)], [(1, 0), (0, 1)],
                       [(0, 0), (1, math.nan)], [(0, 0), (math.inf, 0)]):
            with self.subTest(points=points), self.assertRaises(ValueError):
                bd.Section(points)


class BowlTests(unittest.TestCase):
    def setUp(self):
        self.road = bd.front_section()

    def test_profile_1_and_grid(self):
        self.assertAlmostEqual(bd.FRONT_X, -.545)
        self.assertAlmostEqual(bd.bowl(-.545, 0), .05)
        self.assertAlmostEqual(bd.bowl(-.545, .3), .0421875)
        self.assertAlmostEqual(bd.bowl(-.345, 0), .0421875)
        self.assertEqual(bd.bowl(-.545, .6), 0)
        self.assertEqual(len(self.road.z), 81)
        self.assertAlmostEqual(bd.bowl(-.55, 0), .04999999633827, delta=1e-13)
        # x=-.545 runs 10% of the way from column -11 to column -10.
        d, z = max((d, z) for z, d in self.road.points)
        self.assertEqual(z, 0)
        self.assertAlmostEqual(d, .04999761426735, delta=1e-13)
        self.assertLess(d, bd.bowl(-.55, 0))
        self.assertAlmostEqual(self.road.at(-.555), .00307162730065, delta=1e-13)
        self.assertAlmostEqual(self.road.at(.555), .00302295336413, delta=1e-13)

    def test_grid_lines_have_no_slivers(self):
        for x in (-.6, -.55, -.3, 0, 3.05):
            with self.subTest(x=x):
                line = bd.front_section(x)
                self.assertEqual(len(line.z), 41)
                self.assertAlmostEqual(line.at(0), bd.bowl(x, 0))
        with self.assertRaisesRegex(ValueError, "untapered"):
            bd.front_section(3.06)

    def test_mesh_diagonal_changes_the_minimum_location(self):
        flipped = bd.front_section(split="flipped")
        for other, peak in ((flipped, .00004867393652),
                            (bd.front_section(split="bilinear"), .00004380654287)):
            low, high = bd.differences(self.road, other)
            self.assertAlmostEqual(low[0], -peak, delta=1e-13)
            self.assertAlmostEqual(high[0], peak, delta=1e-13)
        hit = self.road.lowest()
        self.assertAlmostEqual(hit.z, .00008041056, delta=1e-10)
        self.assertAlmostEqual(hit.drop, .04999759860194, delta=1e-13)
        self.assertAlmostEqual(bd.RADIUS-hit.drop, .26500240139806, delta=1e-13)
        self.assertGreater(hit.drop, self.road.disk(0).drop)
        self.assertLess(hit.drop, self.road.at(0))
        self.assertAlmostEqual(flipped.lowest().z, -hit.z, delta=1e-10)
        self.assertAlmostEqual(flipped.lowest().drop, hit.drop, delta=1e-13)

    def test_arc_and_disk_on_the_same_triangles(self):
        self.assertEqual(len(bd.ARC), 29)
        self.assertEqual(bd.ANGLES, sorted(set(range(-72, 73, 6)) | {-9, -3, 3, 9}))
        self.assertEqual(self.road.lowest(rays=True), bd.Minimum(0, self.road.at(0), 0))
        # Near the lip a mesh vertex supports the disk between two rays.
        disk = self.road.disk(-.505)
        arc = self.road.rays(-.505)
        self.assertAlmostEqual(disk.contact_z, -.55)
        self.assertAlmostEqual(arc.drop-disk.drop, .00036106807938, delta=1e-13)
        for i in range(-600, 601):
            z = i / 1000
            depth = self.road.at(z)
            ray_drop = self.road.rays(z).drop
            self.assertLessEqual(self.road.disk(z).drop, ray_drop + 1e-14)
            self.assertLessEqual(ray_drop, depth + 1e-14)

    def test_lip_maximum_between_millimetre_stations(self):
        shape, arc = bd.crossing_errors(self.road)
        self.assertAlmostEqual(shape[0], .00076465291013, delta=3e-10)
        # The central ray on the first triangle ties the -3° ray on flat
        # pavement. The continuous disk is still resting on the rim.
        slope = bd.bowl(-.55, -.55) / .05
        sag = .315 * (1-math.cos(math.radians(3)))
        offset = sag / slope
        expected = sag - (.315 - math.sqrt(.315**2 - offset**2))
        self.assertAlmostEqual(arc[0], expected, delta=3e-10)
        self.assertAlmostEqual(arc[1], -.6+offset, delta=2e-8)
        self.assertGreater(arc[0], self.road.rays(-.505).drop - self.road.disk(-.505).drop)

    def test_flat_lane_and_other_front_wheel(self):
        for line in (bd.front_section(flat=True), bd.front_section(bd.TRACK-bd.HALF_TRACK)):
            self.assertTrue(all(d == 0 for z, d in line.points))
            self.assertEqual(line.lowest().drop, 0)
            self.assertEqual(line.lowest(rays=True).drop, 0)
        for z in (-.61, .61):
            self.assertEqual(self.road.disk(z).drop, 0)
            self.assertEqual(self.road.rays(z).drop, 0)


if __name__ == "__main__":
    unittest.main()
