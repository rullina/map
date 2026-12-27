"""Validate a completed Tavda Win64 capture and calculate distributions offline."""
import argparse
import json
import math
import sys
from pathlib import Path

CATALOGUE = Path(__file__).resolve().parents[3]/'Assets/StreamingAssets/Details/parcels.json'
SITES = json.loads(CATALOGUE.read_bytes())['objects']
PARCELS = [(o['id'],o.get('frame',0)) for o in SITES]
ROW = {"K63-274846219", "K65-274846224", "K67-274846228"}
ROUTE = (
    ("Later", 3), ("Opening", 1), *PARCELS,
    ("RearSchool", 0), ("SchoolCars", 0), ("Gate", 0), ("District", 0),
)
FIRST, WARMUP, STEADY, DRAIN = 8, 60, 300, 8
COUNTERS = ("allocatedBytes", "reservedBytes", "drawCalls", "batches", "triangles")


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def number(v):
    return type(v) in (int, float) and math.isfinite(v)


def stats(values):
    if not values:
        return None
    require(all(number(v) and v > 0 for v in values), "invalid timing")
    s = sorted(values)
    n = len(s)
    result = dict(n=n, min=s[0], mean=math.fsum(s) / n, max=s[-1])
    for p in (50, 95, 99):
        result[f"p{p}"] = s[(p * n - 1) // 100]
    return result


def vector(v):
    require(isinstance(v, dict) and set(v) == set("xyz") and all(map(number, v.values())), "bad vector")
    return [v[k] for k in "xyz"]


def summarize(data):
    require(isinstance(data, dict) and data.get("schema") == "tavda-perf-v1", "wrong schema")
    for k in ("utc", "unity", "build", "os", "cpu", "gpu", "driver", "api", "mode"):
        require(isinstance(data.get(k), str) and data[k].strip(), f"missing {k}")
    for k in ("development", "frameTiming"):
        require(type(data.get(k)) is bool, f"invalid {k}")
    for k in ("width", "height", "threads", "ramMB", "vramMB", "cells", "vSync", "targetFps",
              "quality", "first", "warmup", "steady"):
        require(type(data.get(k)) is int, f"invalid {k}")
    require(min(data["width"], data["height"]) > 0 and data["cells"] == 24, "invalid dimensions or district")
    require(len(set(name for name, _ in PARCELS)) == len(SITES), "duplicate inspection ID")
    require({p["id"] for p in SITES if p.get("edition") == "Kirova63-67"} == ROW, "Kirova edition")
    require((data["first"], data["warmup"], data["steady"]) == (FIRST, WARMUP, STEADY), "wrong windows")
    views = data.get("views")
    require(type(views) is list and len(views) == len(ROUTE), "incomplete route")
    rows = []
    for i, (view, (name, study)) in enumerate(zip(views, ROUTE)):
        require(isinstance(view, dict) and view.get("id") == name, f"expected {name}")
        require(type(view.get("study")) is int and view["study"] == study, f"{name} study")
        parcel = view.get("parcel")
        require(type(parcel) is int and parcel == (i-2 if 2 <= i < 2+len(PARCELS) else -1), f"{name} parcel")
        position = vector(view.get("position"))
        forward = vector(view.get("forward"))
        fov = view.get("fov")
        require(abs(math.hypot(*forward) - 1) < 0.0001 and number(fov) and 0 < fov < 180, f"{name} pose")
        if parcel >= 0:
            site = SITES[parcel]
            eye = site["front_eye"]
            delta = [t - e for t, e in zip(site["target"], eye, strict=True)]
            length = math.hypot(*delta)
            require(length > 0 and math.dist(position, eye) < .001 and
                    math.dist(forward, [v / length for v in delta]) < .0001 and
                    abs(fov - (site.get("verticalFov") or 46)) < .001, f"{name} camera mismatch")
        if i == 1:
            require(math.dist(position, rows[0]["position"]) < 0.001 and
                    math.dist(forward, rows[0]["forward"]) < 0.0001 and
                    abs(fov - rows[0]["fov"]) < 0.001, "unmatched Kirova poses")
        wall = view.get("wallMs")
        require(type(wall) is list and len(wall) == FIRST + WARMUP + STEADY, f"{name} frame count")
        row = dict(id=name, study=study, parcel=parcel, position=position, forward=forward, fov=fov,
                   switchMs=wall[0], firstMs=stats(wall[:FIRST]), warmupMs=stats(wall[FIRST:-STEADY]),
                   steadyMs=stats(wall[-STEADY:]))
        row["steadyFps"] = 1000 / row["steadyMs"]["mean"]
        for k in ("cpuMs", "gpuMs"):
            samples = view.get(k)
            require(type(samples) is list and len(samples) <= STEADY - DRAIN and
                    (data["frameTiming"] or not samples), f"{name} {k} count")
            row[k] = stats(samples)
            row[k + "Count"] = len(samples)
        for k in COUNTERS:
            v = view.get(k)
            require(type(v) is int and (v == -1 or v > 0), f"{name} {k}")
            row[k] = v if v > 0 else None
        if name in ROW:
            row["editionVisit"] = "sibling revisit" if any(r["id"] in ROW for r in rows) else "first selection"
        rows.append(row)
    parcels = [r["parcel"] for r in rows if r["parcel"] >= 0]
    require(len(set(parcels)) == len(parcels), "repeated parcel")
    return {"run": {k: v for k, v in data.items() if k != "views"}, "views": rows}


def unique(items):
    result = {}
    for k, v in items:
        require(k not in result, f"duplicate key {k}")
        result[k] = v
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path)
    args = parser.parse_args()
    try:
        data = json.loads(args.capture.read_text(encoding="utf-8-sig"), object_pairs_hook=unique)
        print(json.dumps(summarize(data), indent=2, allow_nan=False))
    except (ValueError, OverflowError, OSError) as error:
        print(f"Invalid capture: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())