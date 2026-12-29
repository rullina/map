"""Audit the exported Q32/Q33 join with Python 3.10+ and the Map checkout."""
import argparse
from bisect import bisect_right
import csv
from dataclasses import dataclass
from hashlib import sha256
import json
import math
from pathlib import Path
import struct
import sys

BASE = "92171e2e7e972a722d7db0bbd7ddc585fe150211"
QUARTERS = Path("Assets/StreamingAssets/quarters")
EDGE = Path("docs/District19/Edge")
LO, HI, Z = -469, -169, 94
LIMIT, ROUNDING = .001, 1e-12
WAYS = {46033707, 46033709, 128818929, 129103867, 129211911, 132733476, 134737386}
PINS = {
    "map/cells.csv": "963539fb18ef1b1ec46165f7546e3e7f8ef1f95cb43c2b756c42e98afc577b6f",
    "tools/check_border_profile.py": "7c904713940ea8f7b3ae606a057d9b90759f9fd41aaf38b4cb3d27ce4c992ce5",
    "docs/Q33/seams.csv": "49ab617310ef147bc574b36f53854be887bb2add185db959f9fd8e3f72ee06dd",
    "docs/Q33/border_heights.csv": "29f22e478df02d3b15f0de35114a631e0b58307cdef4f9d570075253644d5ea4",
    "docs/District19/Edge/widths.csv": "85aefdaf8f0df5ed6b8bbf7fb871c5d7daef69b3eda57ea9697658cb6b7afea9",
}
for name, digest in (
    ("q33_ground.bytes", "08216f41c94abe66bc3b74048e0bbb33dee404612aba6a1f9dfbc9ed872d3425"),
    ("q33_override.json", "1e2ca7e37bd30e3006ff67be6918ba985e94987baf07389c8571af9f8bd9ef02"),
    ("q14_ground.bytes", "d12edd97e41bf581109853965f2001a385eef0e4ed241c2c989c085b458b06c1"),
    ("q14_override.json", "0224647924576b8dd9e34d593c72afe1042481a14d9f87abb12445443a0c9e95"),
):
    PINS[(QUARTERS / name).as_posix()] = digest
# The Q14 south cut is the established off-axis buffer spill reference.
PINS["docs/District19/Edge/site.json"] = "f7fa1bfadd566c7660697e357f1d97b0c94637f42e61bd5d6465785568ebfcc7"

SEAM_HEADER = (
    "edge", "neighbor", "way", "name", "x", "z", "lat", "lon", "ground Y",
    "surface Y", "outward azimuth degrees", "estimated width m", "surface OSM",
)


@dataclass(frozen=True)
class Segment:
    start: float
    end: float
    y0: float
    y1: float
    material: tuple[str, str]

    def height(self, x):
        return self.y0 + (self.y1 - self.y0) * (x - self.start) / (self.end - self.start)


def need(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path):
    raw = path.read_bytes()
    if path.suffix in (".py", ".csv", ".json"):
        raw = raw.replace(b"\r\n", b"\n")
    return sha256(raw).hexdigest()


def csv_rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.reader(stream, strict=True))


def section(root, cell, z, box):
    """Extract boundary edges directly from Q01M triangles in Unity world space."""
    name = f"{cell.lower()}_ground.bytes"
    manifest = json.loads((root / QUARTERS / f"{cell.lower()}_override.json").read_bytes())
    need(manifest["quarter_id"] == cell and manifest["mesh_version"] == 1
         and manifest["bounds"] == dict(min_x=box.xmin, min_z=box.zmin,
                                        max_x=box.xmax, max_z=box.zmax)
         and manifest["terrain"] == name, f"{cell}: ground manifest")
    parts = [p for p in manifest["modules"] if p["cache"] == name]
    need(len(parts) == 1, f"{cell}: expected one ground module")
    part, = parts
    ox, oy, oz = part["origin_world"]
    need(all(map(math.isfinite, (ox, oy, oz))), f"{cell}: non-finite origin")
    data = (root / QUARTERS / name).read_bytes()
    magic, version, count, groups = struct.unpack_from("<4siii", data)
    need(magic == b"Q01M" and version == 1 and count == part["vertices"]
         and count > 0 and groups > 0, f"{cell}: cache header")
    end = 16 + 24 * count
    vertices = [(x + ox, y + oy, lz + oz) for x, y, lz, *_ in
                struct.iter_unpack("<6f", data[16:end])]
    need(len(vertices) == count and all(math.isfinite(v) for p in vertices for v in p),
         f"{cell}: invalid vertices")
    rows = []
    interior = 1 if z == box.zmin else -1
    for _ in range(groups):
        size = data[end]
        start = end + 1
        end = start + size + 3
        material = (data[start:start + size].decode("utf-8"), data[end - 3:end].hex())
        length, = struct.unpack_from("<i", data, end)
        end += 4
        need(length >= 0 and length % 3 == 0 and end + 4 * length <= len(data),
             f"{cell}: invalid index count")
        for triangle in struct.iter_unpack("<3I", data[end:end + 4 * length]):
            need(max(triangle) < count, f"{cell}: triangle index out of range")
            points = [vertices[i] for i in triangle]
            distances = [interior * (p[2] - z) for p in points]
            need(min(distances) >= -1e-6, f"{cell}: triangle crosses the clipping plane")
            edge = [p for p, distance in zip(points, distances) if abs(distance) <= 1e-6]
            need(len(edge) < 3, f"{cell}: triangle lies on the clipping plane")
            if len(edge) == 2:
                a, b = sorted(edge)
                need(a[0] < b[0], f"{cell}: degenerate boundary edge")
                rows.append(Segment(a[0], b[0], a[1], b[1], material))
        end += 4 * length
    need(end == len(data), f"{cell}: unexpected cache trailer")
    rows.sort(key=lambda row: row.start)
    coverage(rows, box.xmin, box.xmax, cell)
    return rows


def coverage(rows, lo, hi, label):
    cursor = lo
    for row in rows:
        need(row.start == cursor and row.end > cursor,
             f"{label}: boundary gap or overlap at {cursor:g} m")
        cursor = row.end
    need(cursor == hi, f"{label}: missing endpoint {hi:g} m")


def compare(first, second, lo=LO, hi=HI, label="Join"):
    """Compare height and material/RGB across the union of mesh knots."""
    coverage(first, lo, hi, label)
    coverage(second, lo, hi, label)
    starts = [[row.start for row in rows] for rows in (first, second)]
    knots = sorted(set(starts[0] + starts[1] + [hi]))
    peak = mismatch = 0.0
    for a, b in zip(knots, knots[1:]):
        left, right = (rows[bisect_right(offsets, a) - 1]
                       for rows, offsets in zip((first, second), starts))
        peak = max(peak, *(abs(left.height(x) - right.height(x)) for x in (a, b)))
        if left.material != right.material:
            mismatch += b - a
    need(peak <= LIMIT + ROUNDING, f"{label}: height mismatch {peak:.9f} m")
    need(mismatch <= LIMIT + ROUNDING, f"{label}: material/RGB mismatch {mismatch:.9f} m")
    return {"knots": len(knots), "height_m": peak, "material_rgb_m": mismatch}


def profile_check(rows, profile, border, label):
    contour = [(rows[0].start - LO, rows[0].y0)]
    for row in rows:
        need(not border.height_mismatches(abs(row.y0 - contour[-1][1])),
             f"{label}: split vertex height at {row.start:g} m")
        contour.append((row.end - LO, row.y1))
    knots, peak = border.compare_curves(contour, profile)
    need(not border.height_mismatches(peak), f"{label}: cache/profile height mismatch {peak:.9f} m")
    return {"knots": knots, "height_m": peak}


def seam_rows(path, side, neighbor):
    header, *rows = csv_rows(path)
    need(tuple(header) == SEAM_HEADER, f"{path.name}: unexpected seam header")
    need(all(len(row) == len(header) and row[0] in "NESW" and len(row[0]) == 1
             for row in rows), f"{path.name}: malformed seam row")
    return [row for row in rows if row[0] == side or row[1] == neighbor]


def crossing_map(rows, side, neighbor, section_rows):
    result = {}
    starts = [row.start for row in section_rows]
    for row in rows:
        edge, adjacent, way, _, x, z, lat, lon, ground, surface, azimuth, width, material = row
        way = int(way)
        x, z, lat, lon, ground, surface, azimuth, width = map(
            float, (x, z, lat, lon, ground, surface, azimuth, width))
        need(edge == side and adjacent == neighbor, f"{way}: wrong side or neighbor")
        need(way not in result, f"{way}: duplicate crossing")
        need(all(map(math.isfinite, (x, z, lat, lon, ground, surface, azimuth, width)))
             and LO <= x <= HI and abs(z - Z) <= .0001 and width > 0 and material,
             f"{way}: invalid crossing fields")
        normal = math.cos(math.radians(azimuth)) * (1 if side == "N" else -1)
        need(normal > 1e-12, f"{way}: heading is not outward")
        at = bisect_right(starts, x) - 1
        # At a material breakpoint either adjoining road face may own the exit.
        faces = section_rows[max(0, at - 1):at + 1]
        road = any(face.start <= x <= face.end
                   and face.material[0] not in {"terrain_grass", "road_shoulder"}
                   for face in faces)
        need(road, f"{way}: crossing is outside rendered road or path")
        height = section_rows[at].height(x)
        need(max(abs(y - height) for y in (ground, surface)) <= LIMIT + ROUNDING,
             f"{way}: crossing Y differs from ground cache")
        result[way] = (x, z, ground, surface, width, azimuth, material)
    need(result.keys() == WAYS,
         f"Crossings missing {sorted(WAYS - result.keys())}, extra {sorted(result.keys() - WAYS)}")
    return result


def reciprocal(south, north):
    for way in sorted(WAYS):
        a, b = south[way], north[way]
        need(a[-1] == b[-1] and max(abs(x - y) for x, y in zip(a[:5], b[:5])) <= LIMIT + ROUNDING,
             f"{way}: nonreciprocal position, height, width or surface")
        error = abs((a[5] - b[5]) % 360 - 180)
        need(error <= .1 + ROUNDING, f"{way}: nonreciprocal heading ({error:.6f} degrees)")


def expected_sections(path):
    _, *data = csv_rows(path)
    return [Segment(float(a), float(b), 0, 0, (material, rgb))
            for _, a, b, _, material, rgb in data]


def materials(rows):
    return [Segment(r.start, r.end, 0, 0, r.material) for r in rows]


def corner(north, west, info):
    """Check the shared NW endpoint and Q14's off-axis approach spill."""
    gravel = ("gravel_road", "b69c79")
    shoulder = ("road_shoulder", "998565")
    need(north[0].start == LO and west[-1].end == LO
         and north[0].material == west[-1].material == gravel,
         "NW corner endpoint lacks continuous gravel")
    gap = abs(north[0].y0 - west[-1].y1)
    need(gap <= LIMIT + ROUNDING, f"NW corner endpoint height mismatch {gap:.9f} m")
    expected = [
        Segment(LO - 6, LO - info["west_with_shoulder_m"], 0, 0, ("terrain_grass", "94a365")),
        Segment(LO - info["west_with_shoulder_m"], LO - info["west_road_m"], 0, 0, shoulder),
        Segment(LO - info["west_road_m"], LO, 0, 0, gravel),
    ]
    window = [Segment(max(r.start, LO - 6), r.end, 0, 0, r.material)
              for r in west if r.end > LO - 6]
    report = compare(expected, window, LO - 6, LO, "Q14 corner approach")
    report["endpoint_height_m"] = gap
    report["adjacent_unverified_cell"] = info["extra_tile"]
    return report


def baseline(root):
    hashes = {path: digest(root / path) for path in PINS}
    for path, expected in PINS.items():
        need(hashes[path] == expected, f"Baseline SHA256 differs: {path}")
    sys.path.insert(0, str(root / "tools"))
    import check_border_profile as border

    boxes = border.load_bounds(root / "map/cells.csv")
    south = section(root, "Q33", Z, boxes["Q33"])
    west = section(root, "Q14", Z, boxes["Q14"])
    folder = root / "docs/Q33"
    profile = border.reference_curves(folder / "border_heights.csv", boxes["Q33"])["S"]
    exits = crossing_map(seam_rows(folder / "seams.csv", "S", "Q32"), "S", "Q32", south)
    expected = expected_sections(root / EDGE / "widths.csv")
    info = json.loads((root / EDGE / "site.json").read_bytes())["corner"]
    report = dict(
        base_revision=BASE, baseline_sha256=hashes, q33_exits=len(exits),
        q33_profile=profile_check(south, profile, border, "Q33"),
        q33_widths=compare(expected, materials(south), label="Q33 source bands"),
        q33_q14_corner=corner(south, west, info),
    )
    return report, border, boxes, south, west, profile, exits, expected, info


def candidate(root, data):
    _, border, boxes, south, west, south_profile, south_exits, expected, info = data
    north = section(root, "Q32", Z, boxes["Q32"])
    folder = root / "docs/Q32"
    north_profile = border.reference_curves(folder / "border_heights.csv", boxes["Q32"])["N"]
    exits = crossing_map(seam_rows(folder / "seams.csv", "N", "Q33"), "N", "Q33", north)
    reciprocal(south_exits, exits)
    knots, peak = border.compare_curves(south_profile, north_profile)
    need(not border.height_mismatches(peak), f"Reciprocal profile height mismatch {peak:.9f} m")
    report = dict(
        reciprocal_exits=len(exits),
        reciprocal_profiles={"knots": knots, "height_m": peak},
        q32_profile=profile_check(north, north_profile, border, "Q32"),
        q32_widths=compare(expected, materials(north), label="Q32 source bands"),
        q32_q33_cache_join=compare(north, south, label="Q32/Q33 caches"),
        q32_q14_corner=corner(north, west, info),
    )
    paths = (QUARTERS / "q32_ground.bytes", QUARTERS / "q32_override.json",
             Path("docs/Q32/border_heights.csv"), Path("docs/Q32/seams.csv"))
    report["candidate_sha256"] = {path.as_posix(): digest(root / path) for path in paths}
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True, help="Pinned Map checkout or integration root")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--baseline", action="store_true", help="Check Q33 and Q14 only")
    mode.add_argument("--candidate", type=Path, help="Q32 delivery root containing Assets and docs")
    args = parser.parse_args()
    try:
        data = baseline(args.root.resolve())
        report = {"mode": "baseline", **data[0]}
        if args.candidate:
            report.update(mode="candidate", **candidate(args.candidate.resolve(), data))
    except (OSError, ValueError, LookupError, TypeError, struct.error, csv.Error) as error:
        print(f"FAIL: {error}", file=sys.stderr)
        return 1
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
