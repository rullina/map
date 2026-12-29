"""Check the E2 fork against the in-memory Park generator."""
import unittest
from unittest.mock import patch

import numpy as np

import trees
from e2_seam import align_e2_seam
from entrance_bark import HEIGHT, START


class TestE2Seam(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.profiles = {row[0]: (row, base) for row, base in trees.records()}

    def test_only_e2_secondary_wall_v(self):
        # E1 has a second frontage axis. B3 has three axes on the original bark.
        for label in ("E1", "E2", "B3"):
            with self.subTest(label=label):
                args = self.profiles[label]
                with patch.object(trees, "align_e2_seam") as skip:
                    before, old_faces = trees.specimen(*args)
                self.assertEqual(skip.call_count, int(label == "E2"))
                after, faces = trees.specimen(*args)
                for a, b in zip(old_faces, faces, strict=True):
                    np.testing.assert_array_equal(a, b)
                if label == "E2":
                    def wall_v(vertices):
                        return vertices["uv"][221:221+187, 1].reshape(11, 17)

                    old, new = wall_v(before), wall_v(after)
                    # The primary starts 20 cm below grade. The split is at 1.53 m.
                    np.testing.assert_allclose(new - old, 1.73/10.7, rtol=0, atol=1e-7)
                    self.assertTrue(START[1] < new.min()*HEIGHT < new.max()*HEIGHT < START[2])
                    self.assertTrue(np.all(np.diff(new, axis=0) > 0))
                    np.testing.assert_array_equal(new[:, 0], new[:, -1])
                    new[:] = old
                self.assertEqual(before.tobytes(), after.tobytes())

    def test_split_height_and_strip_limit(self):
        saved = []

        def capture(walls, axes):
            saved.append((walls.copy(), axes))

        with patch.object(trees, "align_e2_seam", capture):
            trees.specimen(*self.profiles["E2"])
        (walls, axes), = saved
        # A different attachment must follow the parent, without stretching V.
        axes[1][:, 1] += .04
        original = walls.copy()
        align_e2_seam(walls, axes)
        diff = walls[1, :187]["uv"][:, 1] - original[1, :187]["uv"][:, 1]
        np.testing.assert_allclose(diff, 1.77/10.7, rtol=0, atol=5e-8)
        # Reject both filter bleed and a full crossing before changing any UV.
        for margin in (.25, -1.):
            with self.subTest(texels_left=margin):
                trial = original.copy()
                trial[1, 170:187]["uv"][:, 1] = (START[2]-START[1]-margin)/HEIGHT - 1.77/10.7
                unchanged = trial.tobytes()
                with self.assertRaisesRegex(ValueError, "strip"):
                    align_e2_seam(trial, axes)
                self.assertEqual(unchanged, trial.tobytes())


if __name__ == "__main__":
    unittest.main()
