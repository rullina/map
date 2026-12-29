"""Offline regression and CLI exit tests. Supply the Map root as the only argument."""
import json
import math
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

BASE = Path(sys.argv[1]).resolve()
HERE = Path(__file__).resolve().parent
from metrics import CATALOGUE_FILE, DISTRICT_FILE, district_size, stats
from test_metrics import fixture
from validate import ROW

MARK = "[Performance] COMPLETE\n"


def check(ok, message):
    if not ok:
        raise AssertionError(message)


def f32(x):
    return struct.unpack("f", struct.pack("f", x))[0]


def pose(p):
    eye, target = [list(map(f32, p[key])) for key in ("front_eye", "target")]
    forward = [f32((t-e)/math.dist(eye, target)) for e, t in zip(eye, target)]
    return dict(position=dict(zip("xyz", eye)), forward=dict(zip("xyz", forward)),
                fov=f32(p.get("verticalFov", 0) or 46))


def capture(catalog, cells):
    data = fixture(cells=cells)
    rows = data["views"]
    parcels = [dict(rows[2], id=p["id"], study=p.get("frame", 0), parcel=i, **pose(p))
               for i, p in enumerate(catalog)]
    data["views"] = rows[:2] + parcels + rows[-4:]
    data["frameTiming"] = True
    rows[0].update(wallMs=[8]*8 + [50]*60 + [.0625]*284 + [.125]*12 + [.25]*3 + [10],
                   cpuMs=[.0625]*292, gpuMs=[])
    rows[1].update(gpuMs=[.03125])
    return data


def run(folder, root, data, status=0, mode="unattended", marker=MARK, raw=False, expected=0, reason=""):
    path = folder / "TavdaPerformance.json"
    path.write_text(json.dumps(data), encoding="utf8")
    (folder / "player.log").write_text(marker, encoding="utf8")
    args = [HERE/"metrics.py", path, "--map", root] if raw else [
        HERE/"validate.py", root, folder, "--player-exit", str(status), "--input-mode", mode]
    r = subprocess.run([sys.executable, "-B", *args], capture_output=True, text=True, timeout=30)
    check(r.returncode == expected, (r.returncode, expected, r.stderr))
    if expected:
        check(not r.stdout and r.stderr.startswith("Invalid ") and reason in r.stderr, r.stderr)
        return
    result = json.loads(r.stdout)
    check(result["run"]["cells"] == data["cells"], "changed capture cell count")
    return result["views"]


def exercise(folder, root, records, cells):
    data = capture(records, cells)
    views = run(folder, root, data)
    check(views == run(folder, root, data, raw=True), "different CLI view summaries")
    check(len(views) == len(records)+6, "visit count")
    row = [v for v in views if v["id"] in ROW]
    check([v["editionVisit"] for v in row] == ["first selection"] + ["sibling revisit"]*2, "row")
    s = views[0]["steadyMs"]
    check([s[k] for k in ("p50", "p95", "p99", "mean")] == [.0625, .125, .25, .1], s)
    check(views[0]["steadyFps"] == 10000 and views[0]["gpuMs"] is None and
          views[0]["cpuMs"]["max"] == .0625 and views[1]["gpuMs"]["min"] == .03125, "short frames")
    print("PASS", cells, "cells,", len(records), "visits,", len(views)*368, "intervals, linked row and short frames")


def main():
    for n in range(1, 301):
        s = stats(list(range(n, 0, -1)))
        for p in (50, 95, 99):
            check(s[f"p{p}"] == math.ceil(n*p/100), (n, p))
    print("PASS 900 nearest-rank cases")
    catalog = json.loads((BASE/CATALOGUE_FILE).read_bytes())["objects"]
    district = BASE/DISTRICT_FILE
    cells = district_size(district)
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        exercise(folder, BASE, catalog, cells)
        data = capture(catalog, cells)
        for kwargs in (dict(status=1), dict(status=-1), dict(marker=""), dict(marker=MARK*2),
                       dict(marker=MARK+"[Performance] FAIL input"), dict(mode="scripted"), dict(mode="unknown")):
            run(folder, BASE, data, expected=1, **kwargs)
        print("PASS Player status, marker, scripted and unknown input gates")
        for tag, bad in (("23 cells", dict(data, cells=23)), ("K65 pose under K63", capture(catalog, cells))):
            if tag.startswith("K65"):
                rows = {v["id"][:3]: v for v in bad["views"]}
                for key in ("position", "forward", "fov"):
                    rows["K63"][key] = rows["K65"][key]
            run(folder, BASE, bad, raw=True, expected=1)
            run(folder, BASE, bad, expected=1)
            print("PASS", tag, "rejected by both CLIs")
        for key, values in (("wallMs", [0]*368), ("gpuMs", [.5]*293), ("cpuMs", [float("nan")])):
            bad = capture(catalog, cells)
            bad["views"][0][key] = values
            run(folder, BASE, bad, raw=True, expected=1)
            run(folder, BASE, bad, expected=1)
        print("PASS invalid samples rejected by both CLIs")
        # Keep the inspection catalogue fixed while crossing the two district layouts.
        other = folder / "alternate"
        other_catalog = other/CATALOGUE_FILE
        other_district = other/DISTRICT_FILE
        other_catalog.parent.mkdir(parents=True)
        other_district.parent.mkdir(parents=True)
        other_catalog.write_bytes((BASE/CATALOGUE_FILE).read_bytes())
        cell_ids = json.loads(district.read_bytes())["cells"]
        legacy_ids = [cell for cell in cell_ids if cell != "Q32"]
        q32_ids = cell_ids if cells == 25 else [*cell_ids, "Q32"]
        other_ids = legacy_ids if cells == 25 else q32_ids
        other_district.write_text(json.dumps({"cells": other_ids}), encoding="utf8")
        exercise(folder, other, catalog, len(other_ids))
        other_data = capture(catalog, len(other_ids))
        for raw in (False, True):
            run(folder, other, data, raw=raw, expected=1, reason="district size differs from manifest")
            run(folder, BASE, other_data, raw=raw, expected=1, reason="district size differs from manifest")
        malformed = [
            (dict(cells=[*legacy_ids, legacy_ids[0]]), "duplicate district cell"),
            (dict(cells=[*legacy_ids, "Qbad"]), "invalid district cells"),
            (dict(cells=[*legacy_ids, "Q99"]), "unsupported district layout"),
            (dict(cells=q32_ids[1:]), "unsupported district layout"),
            ({}, "invalid district cells"),
        ]
        for manifest, reason in malformed:
            other_district.write_text(json.dumps(manifest), encoding="utf8")
            for raw in (False, True):
                invalid_capture = dict(data, cells=len(manifest.get("cells", [])))
                run(folder, other, invalid_capture, raw=raw, expected=1, reason=reason)
        other_district.unlink()
        for raw in (False, True):
            run(folder, other, data, raw=raw, expected=1, reason="district.json")
        other_district.write_bytes(district.read_bytes())
        print("PASS missing, malformed and mismatched district manifests rejected by both CLIs")

        # Isolate inspection catalogue changes after restoring the original district.
        if len(catalog) == 23:
            extra = dict(catalog[-1], id="SYNTHETIC-24", edition="", front_eye=[1,2,3], target=[3,2,1])
            alt = catalog + [extra]
        else:
            alt = list(catalog)
            alt.pop(max(i for i, p in enumerate(alt) if p["id"] not in ROW))
        other_catalog.write_text(json.dumps({"objects": alt}), encoding="utf8")
        exercise(folder, other, alt, cells)
        run(folder, other, data, expected=1)
        run(folder, BASE, capture(alt, cells), expected=1)
        broken = [dict(p, edition="") if p["id"].startswith("K67-") else p for p in catalog]
        other_catalog.write_text(json.dumps({"objects": broken}), encoding="utf8")
        run(folder, other, data, expected=1)
        print("PASS wrong catalogue and disconnected K67 rejected")


if __name__ == "__main__":
    main()
