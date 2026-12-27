"""Synthetic paired routes for the offline comparison. No measured performance data."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest

from compare import pair, read_run, render
from test_metrics import fixture


class ComparisonTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.on = self.root / "on"
        self.off = self.root / "off"
        for shadows, directory in [(True, self.on), (False, self.off)]:
            data = fixture()
            if not shadows:
                data["utc"] = "2026-12-27T00:10:00Z"
                data["views"][0]["wallMs"][-300:] = [70] * 300
                data["views"][1]["wallMs"][-300:] = [40] * 300
            directory.mkdir()
            self.save(directory, "player.log", f"[Tavda] Contact shadows active={shadows}\n[Performance] COMPLETE\n")
            self.save(directory, "exit.txt", "0\n")
            self.save(directory, "TavdaPerformance.json", json.dumps(data))

    @staticmethod
    def save(folder, name, value):
        (folder / name).write_text(value, encoding="utf-8-sig")

    def test_pool_steady_intervals_only(self):
        a, b = read_run(self.on, True), read_run(self.off, False)
        self.assertEqual(a["pooled"], [10, 10, 10, 100])
        self.assertEqual(b["pooled"][:3], [10, 40, 70])
        self.assertAlmostEqual(b["pooled"][3], 32000 / 410)
        rows = pair(a, b)
        self.assertEqual(rows[0][3:], [[10, 10, 80], [70, 70, 80]])
        self.assertEqual(len(rows), len(a["views"]))
        self.assertIn("House57", [r[0] for r in rows])
        self.assertEqual(sum(r[2] == "first selection" for r in rows), 1)
        self.assertEqual(sum(r[2] == "sibling revisit" for r in rows), 2)
        b["run"]["driver"] = a["run"]["driver"] = "private driver string"
        page = render(a, b)
        self.assertNotIn("private driver string", page)
        self.assertIn("const gallery=false", page)
        self.assertNotIn("@ROWS@", page)
        with self.assertRaisesRegex(ValueError, "missing Review.html"):
            render(a, b, self.root)

    def test_missing_exit_or_incomplete_capture(self):
        self.save(self.on, "exit.txt", "1")
        with self.assertRaisesRegex(ValueError, "Player exit"):
            read_run(self.on, True)
        self.save(self.on, "exit.txt", "0")
        self.save(self.on, "player.log", "[Tavda] Contact shadows active=True\n[Performance] FAIL Focus lost\n")
        with self.assertRaisesRegex(ValueError, "completion"):
            read_run(self.on, True)
        (self.off / "TavdaPerformance.json").unlink()
        with self.assertRaises(FileNotFoundError):
            read_run(self.off, False)

    def test_reject_swapped_or_ambiguous_shadow_logs(self):
        with self.assertRaisesRegex(ValueError, "contact shadow"):
            read_run(self.on, False)
        self.save(self.off, "player.log", "[Tavda] Contact shadows active=True\n"
                  "[Tavda] Contact shadows active=False\n[Performance] COMPLETE\n")
        with self.assertRaisesRegex(ValueError, "contact shadow"):
            read_run(self.off, False)

    def test_reject_mixed_build_pose_or_same_run(self):
        a, b = read_run(self.on, True), read_run(self.off, False)
        with self.assertRaisesRegex(ValueError, "timestamp"):
            pair(a, a)
        for key in ("build", "driver", "quality", "vSync", "targetFps", "frameTiming", "cpu", "gpu"):
            changed = deepcopy(b)
            changed["run"][key] = "other"
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "different " + key):
                pair(a, changed)
        for key in ("id", "position", "forward", "fov"):
            changed = deepcopy(b)
            changed["views"][-1][key] = None
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "different " + key):
                pair(a, changed)


if __name__ == "__main__":
    unittest.main()
