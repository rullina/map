"""T-02 offline diagnostics. Exit 2 = valid replay, registration on hold. 1 = invalid."""
import argparse
import csv
import hashlib
import io
import json
import math
import sys
from dataclasses import dataclass
from pathlib import Path

from plan import draw

# Only reviewed captures are allowed. Reprints and new filenames add no control.
@dataclass(frozen=True)
class Capture:
    sensor: str
    date: str
    object_id: int
    filename: str
    digest: str


WV02 = Capture("WV02", "2021-04-15", 719867, "visual_check_wayback.csv",
               "61f2133d1e6b1b8263e59f3831289a886e655329f4cfbbdc76d8c86ddbc8263a")
WV03 = Capture("WV03", "2024-09-20", 3921319, "visual_check.csv",
               "6efce0a6f939985cd020215be12887cdcad30accbf7271b22a9100592de18e16")
ROOT = Path(__file__).resolve().parents[3]
OUTPUT = ROOT / "docs/District19/Control"
SITES = {
    "KR": ("Kuybysheva × Rabochaya", "129834803", "132737931"),
    "KN": ("Kuybysheva × Narodnaya", "129834803", "93323493"),
    "PR": ("Pushkina × Rabochaya", "46033690", "132737931"),
    "PN": ("Pushkina × Narodnaya", "46033690", "93323493"),
}
CROSSING = "Rabochaya crosswalk"
PAIRS = ("PR-PN", "KN-PN", "KR-KN", "KR-PR", "KR-PN", "KN-PR")


def project(capture, u, v):
    """Reconstruct the two original pixel conventions. See Q01 REVIEW and SOURCES."""
    if capture == WV02:
        lon = 360 * (89292 * 256 + u + 0.5) / 2**25 - 180
        north = math.pi * (1 - 2 * (39444 * 256 + v + 0.5) / 2**25)
    elif capture == WV03:
        lon = math.degrees((7263652.434 + u * (7264309.219 - 7263652.434) / 1100) / 6378137)
        north = (7977428.978 - v * (7977428.978 - 7976797.270) / 1058) / 6378137
    else:
        raise ValueError("Unreviewed georeferencing")
    lat = math.degrees(math.atan(math.sinh(north)))
    return complex((lon - 65.274283) * 58918.784086, (58.043420 - lat) * 111319.490793)


def read_capture(text, capture, model):
    table = csv.DictReader(io.StringIO(text))
    rows = {}
    for row in table:
        name = row["location"]
        if name in rows:
            raise ValueError(f"Repeated control {name}")
        rows[name] = row
    if set(rows) != {site[0] for site in SITES.values()} | {CROSSING}:
        raise ValueError("Unexpected or missing Q01 site")
    points, offsets, distances = {}, {}, {}
    for key, (name, *ways) in {**SITES, "CW": (CROSSING, "132737931")}.items():
        row = rows[name]
        p = complex(float(row["project X"]), float(row["project Z"]))
        for way in ways:
            vertices = model["roadways"][way]["points"]
            if [p.real, p.imag] not in [[round(x, 2), round(z, 2)] for x, z in vertices]:
                raise ValueError(f"{key} disagrees with way {way} at CSV precision")
        if key == "CW":
            if complex(*model["nodes"]["1450316728"]) != p:
                raise ValueError("Crossing node mismatch")
            if capture == WV02:
                continue  # Blank observation. Never convert it to zero.
        observed = project(capture, int(row["u px"]), int(row["v px"]))
        delta = observed - p
        checks = {
            "estimated image X": observed.real, "estimated image Z": observed.imag,
            "ΔX": delta.real, "ΔZ": delta.imag, "estimated distance m": abs(delta),
        }
        for field, value in checks.items():
            if round(value, 1) != float(row[field]):
                raise ValueError(f"{capture.sensor} {key} pixel mismatch in {field}")
        if key != "CW":
            points[key] = p
            offsets[key] = complex(float(row["ΔX"]), float(row["ΔZ"]))
            distances[key] = float(row["estimated distance m"])
    # Ignore line endings and row order, preserve every field including missing picks.
    normalized = "\n".join(sorted(text.splitlines())).encode("utf-8")
    if hashlib.sha256(normalized).hexdigest() != capture.digest:
        raise ValueError(f"Unreviewed {capture.sensor} input or release")
    return points, offsets, distances


def vector(v):
    return [round(t, 4) for t in (v.real, v.imag, abs(v))]


def compare(offsets):
    """Complex numbers are X + iZ metres. Shared bias cancels in pair differences."""
    if set(offsets) != set(SITES) or not all(math.isfinite(abs(v)) for v in offsets.values()):
        raise ValueError("Need four finite junction vectors")
    total = sum(offsets.values())
    mean = total / 4
    centered = {k: v - mean for k, v in offsets.items()}
    held = {k: v - (total - v) / 3 for k, v in offsets.items()}
    pairs = {}
    for key in PAIRS:
        start, end = key.split("-")
        pairs[key] = vector(offsets[end] - offsets[start])

    def rms(values):
        return round(math.sqrt(sum(abs(v)**2 for v in values.values()) / 4), 4)

    return {
        "raw": {k: vector(v) for k, v in offsets.items()},
        "mean": vector(mean),
        "centered": {k: vector(v) for k, v in centered.items()},
        "held_out": {k: vector(v) for k, v in held.items()},
        "pairs": pairs,
        "rms_raw": rms(offsets), "rms_centered": rms(centered),
        "max_held_out": round(max(map(abs, held.values())), 4),
    }


def analyze(root):
    model = json.loads((root / "tools/Q01/source.json").read_text(encoding="utf-8-sig"))
    result = {
        "task": "Q01/T-02", "registration": "HOLD",
        "independent_checks": 0,
        "reasons": [
            "Four common junctions. WV02 lacks a readable crossing.",
            "WV03 crossing shares the image block. Independent georeferencing unverified.",
        ],
        "vectors_m": ["east", "south", "norm"],
        "pairs": "end minus start", "source": "Rounded CSV components, image minus project",
        "uncertainty": "5 m accuracy field per capture. Unknown confidence, covariance and pick error.",
        "captures": {}, "comparisons": {},
    }
    offsets = {}
    for cap in (WV02, WV03):
        text = (root / "docs/Q01" / cap.filename).read_text(encoding="utf-8-sig")
        points, offsets[cap.sensor], distances = read_capture(text, cap, model)
        coords = {k: [v.real, v.imag] for k, v in points.items()}
        if len(set(points.values())) != 4 or result.setdefault("project_xz_m", coords) != coords:
            raise ValueError("Distinct matching controls required")
        result["captures"][cap.sensor] = {
            "date": cap.date, "object_id": cap.object_id, "file": cap.filename,
            "reported_distance_m": distances, "accuracy_field_m": 5,
        }
    offsets["WV03-WV02"] = {k: offsets["WV03"][k] - offsets["WV02"][k] for k in SITES}
    result["comparisons"] = {key: compare(values) for key, values in offsets.items()}
    return result


def artifacts(result):
    return {"residuals.json": json.dumps(result, ensure_ascii=False, indent=2) + "\n",
            "plan.svg": draw(result)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT, help="Read project inputs here")
    parser.add_argument("--write", action="store_true", help="Regenerate both adjacent report files")
    args = parser.parse_args()
    try:
        result = analyze(args.root)
        for name, content in artifacts(result).items():
            path = OUTPUT / name
            if args.write:
                path.write_text(content, encoding="utf-8", newline="\n")
            elif path.read_text(encoding="utf-8") != content:
                raise ValueError(f"Stale {name}")
    except (ValueError, KeyError, TypeError, OSError, csv.Error, OverflowError) as exc:
        print(f"INVALID / HOLD: {exc}", file=sys.stderr)
        return 1
    print("HOLD T-02. Four shared junctions, no verified independent fifth. No geometry changes.")
    for name, values in result["comparisons"].items():
        print(f"{name} PN held-out residual {values['held_out']['PN'][2]:.2f} m")
    return 2  # This evidence set has no registration approval path.


if __name__ == "__main__":
    sys.exit(main())
