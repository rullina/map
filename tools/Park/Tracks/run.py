"""Generate the offline Q17 trial in a new or empty output directory."""
import argparse
import json
from math import isfinite
from pathlib import Path

from compare import compare, draw
from mesh import build
from probe_sim import simulate
from tracks import baseline

ROOT = Path(__file__).resolve().parents[3]


def encode(value, ending="\r\n"):
    # Preserve the five reference files byte-for-byte, including the mesh LF.
    return (json.dumps(value, separators=(",",":"), allow_nan=False)+ending).encode("utf-8")


def generate(*, depth_mm):
    if not isfinite(depth_mm) or depth_mm < 0:
        raise ValueError("Supply a finite nonnegative trial depth in mm")
    depth = depth_mm/1000
    data = baseline(ROOT)
    section, = [s for s in data["sections"] if s["station_m"] == 60]
    trial = compare(section, depth_m=depth, width_m=.2)
    sections = encode(data)
    mesh = encode(build(data, depth_m=depth), "\n")
    probe = simulate(sections, mesh, depth=depth, radius=.30)
    return {"sections.json":sections, "mesh.json":mesh, "probe.json":encode(probe),
            "wheel.json":encode(trial), "wheel.svg":draw(trial,section).replace("\n","\r\n").encode("utf-8")}


def export(out, *, depth_mm):
    if out.exists() and (not out.is_dir() or any(out.iterdir())):
        raise ValueError("Choose a new or empty directory")
    files = generate(depth_mm=depth_mm)
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()):
        raise ValueError("Output directory no longer empty")
    for name, content in files.items():
        with (out/name).open("xb") as stream:
            stream.write(content)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--depth-mm", type=float, required=True, help="Illustrative depth only")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        export(args.out, depth_mm=args.depth_mm)
    except (ValueError, OSError) as e:
        parser.error(str(e))
    print(f"Q17 offline trial, {args.depth_mm:g} mm. Five files in {args.out}")
