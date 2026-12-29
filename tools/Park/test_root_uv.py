"""Check the in-memory trunk generator."""
import unittest

import numpy as np

from root_uv import ease_root_v

import trees


def primary():
    # Capture the sole primary call, before the candidate or any secondary axis.
    from unittest.mock import patch
    original = trees.trunk
    for row, base in trees.records():
        calls = []

        def record(*args):
            stem, faces = original(*args)
            calls.append(stem.copy())
            return stem, faces

        with patch.object(trees, "trunk", record):
            trees.specimen(row, base)
        yield row[0], calls[0]


def step(wall):
    xyz = wall["pos"][:6, :-1].astype(float)
    v = wall["uv"][:6, :-1, 1].astype(float)
    rate = 2048*np.diff(v, axis=0)/np.linalg.norm(np.diff(xyz, axis=0), axis=2)
    return abs(np.diff(rate, axis=0)).max()


class TestRootV(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.samples = dict(primary())

    def test_all_profiles(self):
        self.assertEqual(len(self.samples), 18)
        for name, source in self.samples.items():
            with self.subTest(tree=name):
                trial = source.copy()
                old = source[:187].reshape(11, 17)
                wall = trial[:187].reshape(11, 17)
                changed = ease_root_v(trial)
                self.assertEqual(changed, name[0] in "WE")
                if changed:
                    self.assertGreater(step(old), 16)
                    self.assertLess(step(wall), 8)
                else:
                    self.assertEqual(source.tobytes(), trial.tobytes())
                u, v = wall["uv"].astype(float).transpose(2, 0, 1)
                self.assertTrue(np.all(np.diff(v, axis=0) > 0))
                self.assertTrue(0 < v.min() < v.max() < 1)
                np.testing.assert_array_equal(v[:, 0], v[:, -1])
                np.testing.assert_array_equal(u[:, -1] - u[:, 0], np.ones(11))
                self.assertLess(np.max(abs(v[:, 1]+v[:, -2]-2*v[:, 0]))*2048, 2e-5)
                saved = trial.tobytes()
                self.assertFalse(ease_root_v(trial))
                self.assertEqual(saved, trial.tobytes())
                wall["uv"][2:4, :, 1] = old["uv"][2:4, :, 1]
                self.assertEqual(source.tobytes(), trial.tobytes())

    def test_linear_control(self):
        trial = self.samples["W1"].copy()
        wall = trial[:187].reshape(11, 17)
        wall["pos"][:] = wall["pos"][0].copy()
        wall["pos"][:, :, 1] = np.arange(11)[:, None]
        wall["uv"][:, :, 1] = np.arange(1, 12)[:, None]/16
        saved = trial.tobytes()
        self.assertFalse(ease_root_v(trial))
        self.assertEqual(saved, trial.tobytes())

    def test_invalid_layout_and_seam(self):
        for field, row, col, value in (("pos", 34, 0, np.nan), ("uv", 33, 1, .3),
                                       ("uv", 40, 0, .99), ("uv", 55, 1, 0)):
            trial = self.samples["E3"].copy()
            trial[field][row, col] = value
            saved = trial.tobytes()
            with self.assertRaises(ValueError):
                ease_root_v(trial)
            self.assertEqual(saved, trial.tobytes())
        with self.assertRaises(ValueError):
            ease_root_v(self.samples["E3"][:-1])


if __name__ == "__main__":
    unittest.main()
