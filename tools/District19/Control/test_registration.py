"""Run directly with optional --root PROJECT. Test success verifies the hold."""
import argparse
import json
import sys
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

import registration as reg


ROOT = reg.ROOT


class Replay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = reg.analyze(ROOT)
        cls.series = cls.report["comparisons"]
        cls.model = json.loads((ROOT / "tools/Q01/source.json").read_text(encoding="utf-8-sig"))
        cls.text = (ROOT / "docs/Q01" / reg.WV02.filename).read_text(encoding="utf-8-sig")

    def test_published_p0_review(self):
        for key, expected in {"WV02": (1.22, 1.05, 1.90), "WV03": (8.09, 4.33, 8.44),
                              "WV03-WV02": (7.64, 3.98, 7.55)}.items():
            row = self.series[key]
            self.assertEqual(tuple(round(row[k], 2) for k in
                                   ("rms_raw", "rms_centered", "max_held_out")), expected)

    def test_rounding_is_separate(self):
        self.assertEqual(self.report["captures"]["WV02"]["reported_distance_m"]["PN"], 2.1)
        self.assertEqual(self.series["WV02"]["raw"]["PN"], [-0.4, -2.0, 2.0396])
        self.assertEqual(self.report["captures"]["WV03"]["reported_distance_m"]["PN"], 13.1)

    def test_street_directions_and_holdouts(self):
        current = self.series["WV03"]
        self.assertEqual(current["pairs"]["PR-PN"], [-5.0, -3.8, 6.2801])
        self.assertEqual(current["pairs"]["KN-PN"], [-10.1, -5.9, 11.697])
        self.assertEqual(current["held_out"]["PN"], [-6.6, -5.2667, 8.4438])
        self.assertEqual(self.series["WV02"]["held_out"]["PN"], [-0.5, -1.8333, 1.9003])
        self.assertEqual(self.series["WV03-WV02"]["raw"]["PN"], [-10.5, -5.3, 11.7618])

    def test_shared_bias_cancels(self):
        values = dict(zip(reg.SITES, (1j, 2, -3j, 4+5j)))
        shifted = {k: v + 7 - 12j for k, v in values.items()}
        for field in ("pairs", "centered", "held_out"):
            self.assertEqual(reg.compare(values)[field], reg.compare(shifted)[field])

    def test_crosswalk_and_correlated_sources_cannot_pass(self):
        self.assertEqual(self.report["independent_checks"], 0)
        self.assertEqual(self.report["registration"], "HOLD")
        for comp in self.series.values():
            self.assertEqual(set(comp["raw"]), {"KR", "KN", "PR", "PN"})
        with self.assertRaises(ValueError):
            reg.read_capture(self.text, reg.WV03, self.model)

    def test_join_by_name(self):
        header, *rows = self.text.splitlines()
        _, offsets, _ = reg.read_capture("\n".join([header, *reversed(rows)]), reg.WV02, self.model)
        self.assertEqual(reg.compare(offsets), self.series["WV02"])

    def test_missing_duplicate_relabelled_or_changed_pick(self):
        rows = self.text.splitlines()
        for bad in (rows[:-2] + rows[-1:], rows + [rows[1]], [*rows[:2], rows[1], *rows[3:]],
                    [r.replace("582,492", "583,492") for r in rows],
                    [r.replace("Markings unclear", "Claimed independent") for r in rows],
                    [r.replace("-1191.56", "-1191.58") for r in rows]):
            with self.subTest(row_count=len(bad)), self.assertRaises(ValueError):
                reg.read_capture("\n".join(bad), reg.WV02, self.model)

    def test_bad_vectors(self):
        values = dict.fromkeys(reg.SITES, 1j)
        for bad in ({}, {"KR": 1j, "KN": 1j, "PR": 1j}, dict(values, CW=0),
                    dict(values, PN=float("nan")), dict(values, PR=float("inf"))):
            with self.assertRaises(ValueError):
                reg.compare(bad)

    def test_reports_current_and_plan_parseable(self):
        files = reg.artifacts(self.report)
        for name, expected in files.items():
            self.assertEqual((reg.OUTPUT / name).read_text(encoding="utf-8"), expected)
        svg = ET.fromstring(files["plan.svg"])
        self.assertEqual(len(svg.findall(".//{*}circle")), 8)
        self.assertIn("HOLD", "".join(svg.itertext()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--root", type=Path, default=ROOT)
    args, remaining = parser.parse_known_args()
    ROOT = args.root
    unittest.main(argv=[sys.argv[0], *remaining])
