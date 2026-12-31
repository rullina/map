"""Synthetic CLI regression cases. Requires the local trusted Map checkout. Stdlib only."""
from pathlib import Path
import csv
import hashlib
import shutil
import subprocess
import sys
import tempfile

HOME = Path(__file__).resolve().parent
REPO = HOME.parents[1]
CLI = Path(".agents/skills/tavda-map/scripts/check_handoffs.py")
SCRIPT = REPO / CLI
HEADER = "edge,neighbor,way,name,x,z,lat,lon,ground Y,surface Y,outward azimuth degrees,estimated width m,surface OSM".split(",")
PROFILE = ["side", "m from west or north edge", "X", "Z", "ground Y"]
LEGACY = ["сторона", "м от западного или северного края", "X", "Z", "Y грунт"]
BOX = {"Q01": (-1369, -506), "Q02": (-1369, -206), "Q03": (-1069, -206)}
PAIR = ("Q01", "Q02")


def put(path, rows, bom=False):
    with path.open("w", encoding="utf-8-sig" if bom else "utf-8", newline="") as f:
        csv.writer(f).writerows(rows)


def profile(q):
    x, z = BOX[q]
    rows = [PROFILE.copy()]
    for side in "NESW":
        for s in range(301):
            rows.append([side, s, x + (s if side in "NS" else 300 * (side == "E")),
                         z + (s if side in "WE" else 300 * (side == "S")), 30])
    return rows


def fixture(folder, case, cells):
    edges = {q: [HEADER.copy()] for q in BOX}
    a = ["S", "Q02", "700001", "Учебный проезд", -1219, -206, 58, 65, 30, 30, 180, 6, "gravel"]
    b = ["N", "Q01", *a[2:10], 0, 6, "gravel"]
    edges["Q01"].append(a)
    edges["Q02"].append(b)
    if case == "mixed_headers":
        edges["Q01"][0][10] = "outward azimuth deg"
        edges["Q02"][0][10] = "outward azimuth °"
    if case == "header_only":
        edges["Q01"].pop()
        edges["Q02"].pop()
    if case == "missing_header":
        edges["Q01"].pop(0)
        edges["Q02"].pop(0)
        b[2] = "700002"  # Mismatch must not vanish with a data row mistaken for a header.
    if case == "swapped_columns":
        for q in PAIR:
            h = edges[q][0]
            h[8], h[11] = h[11], h[8]
    if case == "short_header":
        edges["Q02"][0].pop()
    if case == "unmatched":
        edges["Q02"].pop()
    if case == "wrong_neighbor":
        b[1] = "Q03"
    if case == "extra_exit":
        edges["Q02"].append(b.copy())
    if case == "bad_way":
        b[2] = "700002"
    if case == "material":
        b[12] = "asphalt"
    if case == "width_zero":
        a[11] = b[11] = 0
    if case == "nonfinite":
        b[8] = "nan"
    if case == "off_edge":
        a[5] = b[5] = -200
    if case == "past_endpoint":
        a[4] = b[4] = -1068
    if case == "corner":
        a[4] = b[4] = -1069
    if case == "interior_azimuth":
        a[10], b[10] = 0, 180
    if case == "tangent":
        a[10], b[10] = 90, 270
    if case == "offset_endpoint_limit":
        a[4] = b[4] = "-1369.001"
    if case == "offset_endpoint_over":
        a[4] = b[4] = "-1369.001001"
    if case == "edge_limit":
        a[5] = b[5] = "-206.001"
    if case == "edge_over":
        a[5] = b[5] = "-206.001001"
    if case == "external":
        edges["Q01"].append(["E","Q04","7321","",-1069,-340,58,65,30,30,90,5,"gravel"])
    if case == "reversed":
        a[10], b[10] = "179.9", "359.9"
    if case == "no_name":
        a[3] = b[3] = ""
    if case == "shift_ok":
        b[4] = "-1218.9991"
    if case == "shift_bad":
        b[4] = "-1218.9989"
    if case == "width_limit":
        b[11] = "6.001"
    if case == "width_over":
        b[11] = "6.0010000000001"
    if case == "surface_limit":
        b[9] = "30.001"
    if case == "surface_over":
        b[9] = "30.00101"
    if case == "angle_limit":
        a[10], b[10] = "180.1005", "0.0005"
    if case == "angle_over":
        a[10], b[10] = "180.1005001", "0.0005"
    if case == "angle_wrap":
        a[10], b[10] = "180.01", "359.99"
    if case == "east_off_edge" or case == "connected":
        x = -1069 if case == "connected" else -1068
        e = ["E", "Q03", "700003", "", x, -56, 58, 65, 30, 30, 90, 5, "gravel"]
        edges["Q02"].append(e)
        edges["Q03"].append(["W", "Q02", *e[2:10], 270, *e[11:]])
    for q in set(cells) & BOX.keys():
        dst = folder / q
        dst.mkdir()
        p = profile(q)
        if q == "Q02":
            if case == "mixed_headers":
                p[0] = LEGACY
            if case == "no_anchor":
                p.pop(151)
            if case == "corner_gap":
                p[1][4] = 30.002
            if case in ("height_limit", "extra_knot", "height_over"):
                y = {"height_limit": "30.001", "extra_knot": "30.0009", "height_over": "30.001001"}[case]
                p.insert(151, ["N", 149.5, -1219.5, -206, y])
            if case == "shifted_profile":
                p[151][3] = -205.9
        if case != "missing_profile" or q != "Q02":
            put(dst / "border_heights.csv", p, case == "mixed_headers")
        if case != "missing_seams" or q != "Q02":
            put(dst / "seams.csv", edges[q], case == "mixed_headers")


CASES = [
    ("tangent", 0), ("offset_endpoint_limit", 0), ("offset_endpoint_over", 1),
    ("edge_limit", 0), ("edge_over", 1), ("external", 0), ("reversed", 0), ("no_name", 0),
    ("plain", 0), ("mixed_headers", 0), ("header_only", 0), ("extra_knot", 0),
    ("corner", 0), ("shift_ok", 0), ("angle_wrap", 0), ("connected", 0),
    ("height_limit", 0), ("width_limit", 0), ("surface_limit", 0), ("angle_limit", 0),
    ("height_over", 1), ("width_over", 1), ("surface_over", 1), ("angle_over", 1),
    ("shift_bad", 1), ("missing_header", 1), ("swapped_columns", 1), ("short_header", 1),
    ("off_edge", 1), ("past_endpoint", 1), ("east_off_edge", 1), ("interior_azimuth", 1),
    ("wrong_neighbor", 1), ("bad_way", 1), ("material", 1), ("unmatched", 1),
    ("extra_exit", 1), ("width_zero", 1), ("nonfinite", 1), ("no_anchor", 1),
    ("shifted_profile", 1), ("corner_gap", 1), ("missing_profile", 1), ("missing_seams", 1),
    ("disconnected", 1), ("duplicate", 1), ("unknown", 1), ("single", 2)
]


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def run(root, script, label):
    files = [script, root/"tools/check_border_profile.py", root/"tools/assemble.py", root/"map/cells.csv"]
    hashes = [sha(f) for f in files]
    report = []
    temp = Path(tempfile.mkdtemp(prefix="tavda41-seams-")).resolve()
    if temp.parent != Path(tempfile.gettempdir()).resolve() or not temp.name.startswith("tavda41-seams-"):
        raise RuntimeError(temp)
    try:
        for case, expected in CASES:
            cells = {"connected": tuple(BOX), "east_off_edge": tuple(BOX), "disconnected": ("Q01", "Q03"),
                     "duplicate": ("Q01", "Q01"), "unknown": ("Q01", "INVALID"), "single": ("Q01",)}.get(case, PAIR)
            data = temp / case
            data.mkdir()
            fixture(data, case, cells)
            cmd = [sys.executable, "-B", "-X", "utf8", str(script), "--handoffs", str(data), *cells]
            p = subprocess.run(cmd, cwd=root, capture_output=True, encoding="utf-8", timeout=15)
            message = (p.stdout+p.stderr).replace(str(temp), "<scratch>").strip()
            report.append(dict(case=case, cells=cells, expected=expected, actual=p.returncode, output=message))
            if "Traceback" in message or p.returncode != expected:
                print(label, case, expected, p.returncode, message.splitlines()[0])
    finally:
        if temp.parent == Path(tempfile.gettempdir()).resolve() and temp.name.startswith("tavda41-seams-"):
            shutil.rmtree(temp)
    assert hashes == [sha(f) for f in files]
    mismatches = [r["case"] for r in report if r["expected"] != r["actual"] or "Traceback" in r["output"]]
    print(label, f"{len(report)-len(mismatches)}/{len(report)}")
    return int(bool(mismatches))


if __name__ == "__main__":
    sys.exit(run(REPO, SCRIPT, "seams"))
