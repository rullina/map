"""Validate the sampled terrain boundary of a tile, and optionally its match to one neighbor."""
from __future__ import annotations

import argparse
from bisect import bisect_right
import csv
from dataclasses import dataclass
import math
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
HEADER = ('side', 'm from west or north edge', 'X', 'Z', 'ground Y')
LEGACY_HEADER = ("сторона", "м от западного или северного края", "X", "Z", "Y грунт")
SIDES = ("N", "E", "S", "W")
POSITION_TOLERANCE_M = 0.0001
HEIGHT_TOLERANCE_M = 0.001
MAX_GAP_M = 1.0


class ProfileError(ValueError):
    """The inputs do not satisfy the shared-edge terrain contract."""


@dataclass(frozen=True)
class Bounds:
    xmin: float
    zmin: float
    xmax: float
    zmax: float


@dataclass(frozen=True)
class Sample:
    offset: float
    x: float
    z: float
    height: float


Curve = list[tuple[float, float]]


def finite_number(value: str | None, label: str) -> float:
    try:
        number = float(value)
    except (ValueError, TypeError):
        raise ProfileError(f"{label}: expected a finite number") from None
    if not math.isfinite(number):
        raise ProfileError(f"{label}: expected a finite number")
    return number


def load_bounds(path: Path) -> dict[str, Bounds]:
    fields = ("xmin", "zmin", "xmax", "zmax")
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.DictReader(stream, strict=True)
        if not {"id", *fields}.issubset(rows.fieldnames or ()):
            raise ProfileError("Cells: missing ID or nominal bounds columns")
        bounds = {}
        for number, row in enumerate(rows, 2):
            label = f"Cells row {number}"
            tile = row["id"]
            if not tile or tile in bounds:
                raise ProfileError(f"{label}: missing or duplicate tile ID")
            box = Bounds(*(finite_number(row[key], label) for key in fields))
            sizes = (box.xmax - box.xmin, box.zmax - box.zmin)
            if not all(math.isfinite(size) and size > POSITION_TOLERANCE_M for size in sizes):
                raise ProfileError(f"{label}: invalid nominal bounds")
            bounds[tile] = box
        return bounds


def shared_sides(reference: Bounds, neighbor: Bounds) -> tuple[str, str]:
    # Nominal grid bounds are exact. Coordinate tolerance applies only to CSV samples.
    if (reference.xmin, reference.xmax) == (neighbor.xmin, neighbor.xmax):
        if reference.zmax == neighbor.zmin:
            return ("S", "N")
        if reference.zmin == neighbor.zmax:
            return ("N", "S")
    if (reference.zmin, reference.zmax) == (neighbor.zmin, neighbor.zmax):
        if reference.xmax == neighbor.xmin:
            return ("E", "W")
        if reference.xmin == neighbor.xmax:
            return ("W", "E")
    raise ProfileError("Tiles do not share one full nominal edge")


def load_profiles(path: Path, label: str) -> dict[str, list[Sample]]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.reader(stream, strict=True)
        if tuple(next(rows, ())) not in (HEADER, LEGACY_HEADER):
            raise ProfileError(f"{label}: incorrect boundary CSV header")
        profiles: dict[str, list[Sample]] = {}
        for number, row in enumerate(rows, 2):
            source = f"{label} row {number}"
            if len(row) != len(HEADER) or row[0] not in SIDES:
                raise ProfileError(f"{source}: expected an edge and four numeric columns")
            profiles.setdefault(row[0], []).append(
                Sample(*(finite_number(value, source) for value in row[1:]))
            )
        return profiles


def edge_curve(samples: list[Sample], box: Bounds, side: str, label: str) -> Curve:
    along_x = side in ("N", "S")
    lower = box.xmin if along_x else box.zmin
    length = (box.xmax if along_x else box.zmax) - lower
    fixed = {"N": box.zmin, "E": box.xmax, "S": box.zmax, "W": box.xmin}[side]
    tolerance = POSITION_TOLERANCE_M
    if (len(samples) < 2 or abs(samples[0].offset) > tolerance
            or abs(samples[-1].offset - length) > tolerance):
        raise ProfileError(f"{label}: profile must span both nominal endpoints")

    # Treat endpoint rounding within tolerance as the exact nominal end.
    curve: Curve = []
    for index, sample in enumerate(samples):
        along, across = (sample.x, sample.z) if along_x else (sample.z, sample.x)
        if abs(along - (lower + sample.offset)) > tolerance or abs(across - fixed) > tolerance:
            raise ProfileError(f"{label}: sample does not follow the nominal edge or orientation")
        offset = 0.0 if index == 0 else length if index == len(samples) - 1 else sample.offset
        if curve:
            gap = offset - curve[-1][0]
            if gap <= tolerance:
                raise ProfileError(f"{label}: offsets are nonmonotone or duplicated")
            if gap > MAX_GAP_M + tolerance:
                raise ProfileError(f"{label}: gap exceeds {MAX_GAP_M:g} metre")
        curve.append((offset, sample.height))

    # Additional breakpoints are permitted; they cannot replace a canonical metre anchor.
    anchor = 0
    for offset, _ in curve:
        if offset > anchor + tolerance:
            if anchor <= math.floor(length):
                raise ProfileError(f"{label}: missing whole-metre anchor")
        elif abs(offset - anchor) <= tolerance:
            anchor += 1
    if anchor <= math.floor(length):
        raise ProfileError(f"{label}: missing whole-metre anchor")
    return curve


def height_mismatches(error: float) -> bool:
    # Ignore only binary rounding at the 1 mm limit.
    return not math.isfinite(error) or error > HEIGHT_TOLERANCE_M + 1e-12


def reference_curves(path: Path, box: Bounds) -> dict[str, Curve]:
    profiles = load_profiles(path, "Reference")
    if set(profiles) != set(SIDES):
        raise ProfileError("Reference must contain all four boundary sides")
    curves = {side: edge_curve(profiles[side], box, side, f"Reference {side}") for side in SIDES}
    corners = (("N", 0, "W", 0), ("N", -1, "E", 0),
               ("S", 0, "W", -1), ("S", -1, "E", -1))
    for a, ia, b, ib in corners:
        if height_mismatches(abs(curves[a][ia][1] - curves[b][ib][1])):
            raise ProfileError(f"Reference: inconsistent corner between {a} and {b}")
    return curves


def curve_height(curve: Curve, offsets: list[float], at: float) -> float:
    if at == offsets[-1]:
        return curve[-1][1]
    i = bisect_right(offsets, at) - 1
    fraction = (at - offsets[i]) / (offsets[i + 1] - offsets[i])
    return (1 - fraction) * curve[i][1] + fraction * curve[i + 1][1]


def compare_curves(reference: Curve, neighbor: Curve) -> tuple[int, float]:
    a = [offset for offset, _ in reference]
    b = [offset for offset, _ in neighbor]
    knots = set(a).union(b)
    # The difference is linear between successive knots, so extrema occur at their endpoints.
    maximum = 0.0
    for offset in knots:
        error = abs(curve_height(reference, a, offset) - curve_height(neighbor, b, offset))
        if not math.isfinite(error):
            raise ProfileError("Shared edge: non-finite difference between profiles")
        maximum = max(maximum, error)
    return len(knots), maximum


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cells", type=Path, default=ROOT / "map/cells.csv", help="Nominal cell bounds")
    parser.add_argument("--tile", default="Q01", help="Reference tile ID")
    parser.add_argument("--reference", type=Path, default=ROOT / "docs/Q01/border_heights.csv",
                        help="Reference CSV containing all four edges")
    parser.add_argument("--neighbor", help="Adjacent nominal tile ID")
    parser.add_argument("--candidate", type=Path, help="Neighbor CSV containing only its shared edge")
    args = parser.parse_args(argv)
    if args.candidate is not None and args.neighbor is None:
        parser.error("--candidate requires --neighbor")

    try:
        cells = load_bounds(args.cells)
        if args.tile not in cells or (args.neighbor is not None and args.neighbor not in cells):
            raise ProfileError("Selected tile or neighbor ID is missing from nominal cells")
        curves = reference_curves(args.reference, cells[args.tile])
        counts = ", ".join(f"{side}: {len(curve)}" for side, curve in curves.items())
        print(f"Reference coverage, orientation and corners: OK ({counts} samples).")
        if args.neighbor is None:
            print("No neighbor selected; shared edge not validated.")
            return 0
        reference_side, neighbor_side = shared_sides(cells[args.tile], cells[args.neighbor])
        pair = f"{args.tile}:{reference_side} / {args.neighbor}:{neighbor_side}"
        if args.candidate is None:
            print(f"{pair}: reference ready; no neighbor profile supplied, shared edge not validated.")
            return 0
        profiles = load_profiles(args.candidate, "Candidate")
        if set(profiles) != {neighbor_side}:
            raise ProfileError(f"Candidate must contain only the opposite side ({neighbor_side})")
        neighbor = edge_curve(profiles[neighbor_side], cells[args.neighbor], neighbor_side, "Candidate")
        knots, maximum = compare_curves(curves[reference_side], neighbor)
        if height_mismatches(maximum):
            raise ProfileError(f"Shared edge height mismatch: max {maximum*1000:.3f} mm"
                               f" exceeds {HEIGHT_TOLERANCE_M*1000:g} mm across {knots} knots")
        print(f"{pair}: profile agreement OK ({knots} combined knots, max delta {maximum*1000:.3f} mm).")
        return 0
    except ProfileError as error:
        print(f"FAIL: {error}", file=sys.stderr)
    except (OSError, UnicodeError, csv.Error):
        print("FAIL: unable to read a complete UTF-8 CSV input", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
