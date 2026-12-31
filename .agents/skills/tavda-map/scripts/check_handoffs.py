"""Check worker CSVs against the trusted Tavda checkout. No generation or writes."""
import argparse
import csv
from itertools import combinations
import math
from pathlib import Path
import sys

sys.dont_write_bytecode = True


EXIT_HEADERS = {
    ("edge", "neighbor", "way", "name", "x", "z", "lat", "lon", "ground Y", "surface Y",
     f"outward azimuth {unit}", "estimated width m", "surface OSM")
    for unit in ("degrees", "deg", "°")
}


def read_exits(path, tile, grid, border):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.reader(stream, strict=True)
        if tuple(next(rows, ())) not in EXIT_HEADERS:
            raise ValueError("Invalid seams.csv header or column order")
        box = grid[tile]
        limits = {"N": (5, box.zmin, 0), "E": (4, box.xmax, 90),
                  "S": (5, box.zmax, 180), "W": (4, box.xmin, 270)}
        tol = .001
        exits = []
        for number, row in enumerate(rows, 2):
            if (len(row) != 13 or row[0] not in border.SIDES or row[1] not in grid
                    or not row[2].strip() or not row[12].strip()):
                raise ValueError(f"Malformed exit on row {number}")
            side, _ = border.shared_sides(grid[tile], grid[row[1]])
            if side != row[0]:
                raise ValueError(f"Wrong neighbor on row {number}")
            if not all(math.isfinite(float(row[i])) for i in range(4, 12)) or float(row[11]) <= 0:
                raise ValueError(f"Invalid exit measurements on row {number}")
            axis, edge, outward = limits[side]
            if not (edge - tol <= float(row[axis]) <= edge + tol
                    and box.xmin - tol <= float(row[4]) <= box.xmax + tol
                    and box.zmin - tol <= float(row[5]) <= box.zmax + tol):
                raise ValueError(f"Exit outside {tile}/{side} on row {number}")
            if abs((float(row[10]) - outward + 180) % 360 - 180) > 90:
                raise ValueError(f"Inward exit on {tile}/{side} row {number}")
            exits.append(row)
    return exits


def exit_details(a, b, left, right, sa, sb, assemble):
    """Replay the repository's matching rule for each exit to explain every mismatch."""
    available = [r for r in right["seams"] if r[0] == sb]
    # Isolate exits from heights, which the caller has already compared.
    flat = [(0, 0), (300, 0)]
    def matches(r, s):
        try:
            assemble.check_pair(a, dict(left, curves={sa: flat}, seams=[r]),
                                b, dict(right, curves={sb: flat}, seams=[s]))
        except ValueError:
            return False
        return True

    missing = []
    for r in left["seams"]:
        if r[0] != sa:
            continue
        mate = next((s for s in available if matches(r, s)), None)
        if mate is None:
            missing.append(r)
        else:
            available.remove(mate)
    for r in missing:
        possible = [s for s in available if s[2] == r[2]]
        if not possible:
            print(f"  {a} way {r[2]} ({r[3]}) has no matching exit in {b}")
            continue
        s = min(possible, key=lambda v: math.hypot(float(v[4])-float(r[4]), float(v[5])-float(r[5])))
        available.remove(s)
        values = [abs(float(r[k])-float(s[k]))*1000 for k in (4, 5, 8, 9, 11)]
        heading = abs((float(r[10])-float(s[10])) % 360 - 180)
        print(f"  way {r[2]} ({s[3]}) | absolute deltas in mm "
              f"X {values[0]:.4f}, Z {values[1]:.4f}, ground {values[2]:.4f}, "
              f"surface {values[3]:.4f}, width {values[4]:.4f} | "
              f"heading error {heading:.4f} deg | materials {r[12]}/{s[12]}")
    for s in available:
        print(f"  {b} way {s[2]} ({s[3]}) has no matching exit in {a}")


def check(args, border, assemble):
    grid = border.load_bounds(Path("map/cells.csv"))
    ids = args.cells
    if len(set(ids)) != len(ids) or not set(ids) <= grid.keys():
        raise ValueError("Select distinct cell IDs in map/cells.csv")
    neighbors = {q: set() for q in ids}
    failed = False
    tiles = {}
    for tile in ids:
        folder = args.handoffs / tile
        try:
            tiles[tile] = {
                "bounds": grid[tile],
                "curves": border.reference_curves(folder / "border_heights.csv", grid[tile]),
                "seams": read_exits(folder / "seams.csv", tile, grid, border),
            }
        except (OSError, ValueError, csv.Error) as exc:
            failed = True
            print(f"BLOCKED {tile} | {exc}")
    for a, b in combinations(ids, 2):
        try:
            sa, sb = border.shared_sides(grid[a], grid[b])
        except border.ProfileError:
            continue
        neighbors[a].add(b)
        neighbors[b].add(a)
        if a not in tiles or b not in tiles:
            continue
        left, right = tiles[a], tiles[b]
        count, delta = border.compare_curves(left["curves"][sa], right["curves"][sb])
        label = f"{a}/{sa} {b}/{sb}"
        try:
            assemble.check_pair(a, left, b, right)
        except ValueError as exc:
            failed = True
            print(f"FAIL {label} | {count} knots | height {delta*1000:.5f} mm | {exc}")
            exit_details(a, b, left, right, sa, sb, assemble)
        else:
            print(f"PASS {label} | {count} knots | height {delta*1000:.5f} mm | exits matched")
    reachable = set()
    pending = [ids[0]]
    while pending:
        tile = pending.pop()
        reachable.add(tile)
        pending.extend(neighbors[tile] - reachable)
    if len(reachable) != len(ids):
        failed = True
        print("BLOCKED disconnected selection:", *sorted(set(ids) - reachable))
    print("CSV preflight only. Geometry, coverage and Unity require separate checks.")
    return int(failed)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--handoffs", type=Path, required=True)
    parser.add_argument("cells", nargs="+")
    args = parser.parse_args()
    if len(args.cells) < 2:
        parser.error("Select at least two cells")
    tools = Path.cwd() / "tools"
    if not all((tools / name).is_file() for name in ("check_border_profile.py", "assemble.py")):
        parser.error("Run from the trusted rullina/map checkout root")
    sys.path.insert(0, str(tools))
    import check_border_profile as border
    import assemble
    try:
        return check(args, border, assemble)
    except (OSError, ValueError, csv.Error) as exc:
        print(f"BLOCKED {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
