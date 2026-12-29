"""Check the ground-only extension against the District 19 route and border records."""
import argparse
from collections import Counter
from contextlib import redirect_stdout
import csv
from io import StringIO
import json
from pathlib import Path
import sys

import numpy as np
from shapely import box, coverage_union_all, polygons

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import assemble
import district
import district_edges


ROOT = district.ROOT
REPORT = ROOT / "docs/District20/borders.csv"


def require(ok, why):
    if not ok:
        raise ValueError(why)


def audit():
    data = json.loads(district.TARGET.read_bytes())
    cells = data["cells"]
    require(tuple(cells) == district.CELLS and len(set(cells)) == 25, "District 20 cells")
    tiles = assemble.validate(cells)
    exits = data["exits"]
    expected = [[q, row[1], row[2], float(row[4]), float(row[5]), float(row[10])]
                for q, t in tiles.items() for row in t["seams"] if q < row[1] and row[1] in tiles]
    require(exits == expected and len(exits) == 171, "District exits or order")
    pairs = Counter(tuple(sorted(e[:2])) for e in exits)
    require(len(pairs) == 39 and pairs["Q32", "Q33"] == 7, "Shared borders")
    facing = Counter(row[1] for t in tiles.values() for row in t["seams"] if row[1] not in tiles)
    require(sum(facing.values()) == 78, "Open road and footway axes")
    require(Counter(r[1] for r in tiles["Q32"]["seams"]) ==
            {"Q33": 7, "Q13": 3, "Q31": 5, "Q59": 10}, "Q32 neighbors")

    # Reconstruct the actual float32 projected triangles. The walk surface must
    # cover both rectangles exactly, including the re-entrant corner at Q13.
    xyz = np.asarray(data["walk_vertices"], dtype="<f4").astype(float) + data["origin_world"]
    ids = np.asarray(data["walk_triangles"]).reshape(-1, 3)
    require(ids.min() == 0 and ids.max() < len(xyz), "Walk vertex index")
    faces = xyz[ids]
    normal_y = np.cross(faces[:, 1]-faces[:, 0], faces[:, 2]-faces[:, 0])[:, 1]
    domain = box(-1969, -1106, -169, 94) | box(-469, 94, -169, 394)
    require(np.all(normal_y > 0) and abs(normal_y.sum()/2 - domain.area) < .01, "Winding or area")
    region = coverage_union_all(polygons(faces[:, :, ::2]))
    require(region.is_valid and region.equals(domain) and region.length == 6600, "Walk perimeter")

    report = StringIO()
    with redirect_stdout(report):
        district_edges.check(tiles)
    with (ROOT / "docs/District15/borders.csv").open(encoding="utf-8-sig", newline="") as src:
        header, *baseline = csv.reader(src)
    # Only the two ends of the mapped sports surface split historical intervals.
    # Check each side directly. Identical mistakes on both tiles pass a pair check.
    park, = [row for row in baseline if row[:2] == ["Q16", "Q17"]]
    require("34 knots," in park[3], "Unexpected historical Q16/Q17 profile")
    for tile in ("Q16", "Q17"):
        edges = district_edges.cut(tiles[tile], 2, -806)
        turf = sorted((a, b) for a, b, _, _, mat in edges if mat == ("stadium_grass", "537648"))
        require(turf and abs(turf[0][0] + 734.922448) < .001 and abs(turf[-1][1] + 692.129181) < .001
                and all(b == c for (_, b), (c, _) in zip(turf, turf[1:])), f"{tile} sports surface")
    park[3] = park[3].replace("34 knots,", "36 knots,")
    rows = []
    for line in report.getvalue().splitlines():
        a, b = line.split()[0].split("/")
        count = pairs.pop(tuple(sorted([a, b])))
        rows.append([a, b, str(count), line, ""])
    require(not pairs and [r for r in rows if "Q32" not in r[:2]] == baseline,
            "Historical terrain joins changed or report incomplete")
    output = StringIO()
    csv.writer(output, lineterminator="\n").writerows([header, *rows])
    return output.getvalue()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--write", action="store_true")
    group.add_argument("--check", action="store_true")
    args = parser.parse_args()
    contents = audit()
    if args.write:
        REPORT.write_bytes(contents.encode("utf-8"))
    elif REPORT.read_text(encoding="utf-8-sig") != contents:
        raise SystemExit("Stale borders. Run python tools/District20/coverage.py --write")
    print("25 cells, 39 joins, 171 crossings, 78 exposed axes, 2.25 km², 6600 m perimeter")
