"""Offline parser checks. All frame values are synthetic."""
import json
import math
import os
import unittest
from pathlib import Path

from metrics import COUNTERS, DISTRICT_FILE, MAP, ROUTE, SITES, district_size, stats, summarize, unique


def fixture(*, cells=None):
    if cells is None:
        cells = district_size(MAP / DISTRICT_FILE)
    rows = []
    for i, (name, study) in enumerate(ROUTE):
        rows.append(dict(id=name, study=study, parcel=i - 2 if "-" in name else -1,
                         position=dict(x=1, y=2, z=3), forward=dict(x=0, y=0, z=-1), fov=46,
                         wallMs=[80] + [20] * 7 + [100] * 60 + [10] * 300,
                         cpuMs=[], gpuMs=[], **dict.fromkeys(COUNTERS, -1)))
    for view, site in zip(rows[2:-4], SITES, strict=True):
        eye = site["front_eye"]
        length = math.dist(eye, site["target"])
        forward = [(t - e)/length for t,e in zip(site["target"], eye)]
        view.update(position=dict(zip("xyz",eye)), forward=dict(zip("xyz",forward)),
                    fov=site.get("verticalFov") or 46)
    return dict(schema="tavda-perf-v1", utc="2026-12-27T00:00:00Z", unity="6000.3.30f1",
                build="synthetic", os="Windows", cpu="CPU", gpu="GPU", driver="driver",
                api="Direct3D11", mode="Windowed", width=1600, height=900, cells=cells,
                threads=8, ramMB=16384, vramMB=4096, development=False, frameTiming=False,
                vSync=0, targetFps=-1, quality=2, first=8, warmup=60, steady=300, views=rows)


class MetricsTests(unittest.TestCase):
    def setUp(self):
        self.data = fixture()
        self.row = self.data["views"][0]

    def test_disjoint_windows_and_fps(self):
        row = summarize(self.data)["views"][0]
        self.assertEqual(row["switchMs"], 80)
        self.assertEqual(row["firstMs"]["mean"], 27.5)
        self.assertEqual(row["firstMs"]["n"], 8)
        self.assertEqual(row["warmupMs"]["min"], 100)
        self.assertEqual(row["steadyMs"]["n"], 300)
        self.assertEqual(row["steadyMs"]["max"], 10)
        self.assertEqual(row["steadyFps"], 100)

    def test_nearest_rank(self):
        s = stats(list(range(100, 0, -1)))
        self.assertEqual([s["min"], s["p50"], s["p95"], s["p99"], s["max"]], [1, 50, 95, 99, 100])
        self.assertEqual(stats([4])["p99"], 4)
        self.assertEqual(stats([2, 1])["p50"], 1)

    def test_unknown_metrics(self):
        row = summarize(self.data)["views"][0]
        self.assertIsNone(row["gpuMs"])
        self.assertEqual(row["gpuMsCount"], 0)
        self.assertIsNone(row["drawCalls"])
        self.assertIsNone(row["allocatedBytes"])

    def test_independent_optional_samples(self):
        self.data["frameTiming"] = True
        self.row.update(cpuMs=[12] * 292, drawCalls=1234, allocatedBytes=2**33)
        row = summarize(self.data)["views"][0]
        self.assertIsNone(row["gpuMs"])
        self.assertEqual(row["cpuMsCount"], 292)
        self.assertEqual(row["drawCalls"], 1234)
        self.assertEqual(row["allocatedBytes"], 2**33)
        self.row["gpuMs"] = [2, 3, 4]
        self.assertEqual(summarize(self.data)["views"][0]["gpuMs"]["p50"], 3)

    def test_impossible_gpu_count(self):
        self.row["gpuMs"] = [7]
        with self.assertRaises(ValueError):
            summarize(self.data)
        self.data["frameTiming"] = True
        self.row["gpuMs"] *= 293
        with self.assertRaises(ValueError):
            summarize(self.data)

    def test_invalid_values(self):
        self.data["frameTiming"] = True
        for bad in (0, -1, True, None, math.nan, math.inf, "1"):
            for key in ("gpuMs", "cpuMs", "wallMs"):
                self.row[key] = [bad] if key != "wallMs" else [bad] * 368
                with self.subTest(key=key, bad=bad), self.assertRaises(ValueError):
                    summarize(self.data)
                self.row[key] = [] if key != "wallMs" else [8] * 368

    def test_bad_run(self):
        for k, v in (("schema", "v2"), ("width", 0), ("gpu", ""), ("first", 7),
                     ("steady", 301), ("warmup", 0), ("views", []), ("frameTiming", 0)):
            with self.subTest(k=k), self.assertRaises(ValueError):
                summarize({**self.data, k: v})

    def test_bad_view(self):
        for k, v in (("id", "Opening"), ("study", 1), ("fov", 45),
                     ("forward", dict(x=0, y=0, z=0)), ("drawCalls", 0),
                     ("parcel", 1), ("wallMs", [5] * 367), ("wallMs", [5] * 369)):
            with self.subTest(k=k), self.assertRaises(ValueError):
                summarize({**self.data, "views": [{**self.row, k: v}] + self.data["views"][1:]})

    def test_repeated_parcel(self):
        self.data["views"][3]["parcel"] = self.data["views"][2]["parcel"]
        with self.assertRaises(ValueError):
            summarize(self.data)

    def test_duplicate_json_keys(self):
        with self.assertRaises(ValueError):
            json.loads('{"views":[],"views":[]}', object_pairs_hook=unique)

    def test_catalogue(self):
        root = Path(__file__).resolve().parents[3]
        catalog = Path(os.environ.get("TAVDA_BASE", root)) / "Assets/StreamingAssets/Details/parcels.json"
        self.assertTrue(catalog.exists(), "Set TAVDA_BASE to the repository root for a staged overlay")
        records = json.loads(catalog.read_text(encoding="utf-8"))["objects"]
        self.assertEqual(len(ROUTE),len(records)+6)
        self.assertEqual(len(set(o["id"] for o in records)),len(records))
        for i,record in enumerate(records):
            self.assertEqual(ROUTE[i+2],(record["id"],record.get("frame",0)))

    def test_missing_and_mismatched_parcels(self):
        self.data["views"][2]["parcel"]=1
        with self.assertRaises(ValueError):
            summarize(self.data)
        self.data["views"].pop(2)
        with self.assertRaises(ValueError):
            summarize(self.data)


if __name__ == "__main__":
    unittest.main()
