"""Boundaries and invariants for two-sided leaf tint. Run directly with Python."""
import unittest

import numpy as np

from leaf_tint import tint_leaf_sprays


class TestLeafTint(unittest.TestCase):
    def test_fold(self):
        # Deep, rim, edge-on, reversed, beyond the rim. Identical initial tints.
        v = np.zeros((5, 6), dtype=[("pos", "3f4"), ("normal", "3f4"), ("color", "4u1")])
        v["pos"][:] = [5, 3, -6]
        v["pos"][:, :, 0] += np.array([0, 2, 2, 2, 4])[:, None]
        v["normal"][:, :, 1] = np.array([1, 1, 0, -1, 1])[:, None]
        v["normal"][2, :, 0] = 1
        v["color"][:] = [140, 180, 120, 97]

        def run(batch):
            data = batch.copy()
            tint_leaf_sprays(data.ravel(), [5, 3, -6], 2, 4)
            return data

        out = run(v)
        for field in ("pos", "normal"):
            np.testing.assert_array_equal(out[field], v[field])
        self.assertTrue((out["color"][:, :, 3] == 97).all())
        np.testing.assert_array_equal(run(v[::-1])[::-1], out)
        c = out["color"][:, :, :3].astype(int)
        np.testing.assert_array_equal(c[1], c[3])
        np.testing.assert_array_equal(c[1], c[4])
        self.assertTrue((c[0] < c[1]).all() and (c[2] < c[1]).all())
        lift = c[:, 3:] - c[:, :3]
        self.assertTrue(((lift > 0) & (lift <= 8)).all())
        self.assertTrue((np.ptp(c[:, 3:], axis=2) < np.ptp(c[:, :3], axis=2)).all())
        with self.assertRaises(ValueError):
            tint_leaf_sprays(v.ravel()[:-1], [5, 3, -6], 2, 4)
        with self.assertRaises(ValueError):
            tint_leaf_sprays(v.ravel(), [5, 3, -6], 0, 4)
        with self.assertRaises(ValueError):
            tint_leaf_sprays(v.ravel(), [5, 3, -6], 2, np.inf)
        v["normal"][0, 1, 1] = np.nan
        with self.assertRaises(ValueError):
            tint_leaf_sprays(v.ravel(), [5, 3, -6], 2, 4)
        self.assertTrue((v["color"] == [140, 180, 120, 97]).all())


if __name__ == "__main__":
    unittest.main()
