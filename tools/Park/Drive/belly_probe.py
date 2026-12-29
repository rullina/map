"""Probe the synthetic F7 channel using both validated route-2 runs.

TavdaDriveReview logs lane-local origins, not body rotations or contact points.
Report measured flags separately from signed vertical clearances for assumed
poses. Distances are metres, +Z is forward, positive pitch is nose down.
"""

import argparse
import csv
from functools import cache
import hashlib
import io
from itertools import chain, groupby
import json
import math
from pathlib import Path
import sys
from typing import NamedTuple

import validate_drive as drive


# TavdaDriveCar.Build at 705493c. The sole pad is the continuous box bottom.
HALF_WIDTH, HALF_LENGTH = 1.52 / 2, 3.84 / 2
BOTTOM = .455 - .62 / 2
# TavdaDriveSurface.Vertices, indices relative to the middle of the lane.
CELL, NX, NZ = .05, 144 // 2, 560 // 2


def _blend(t):
    t = min(1., max(0., t))
    return t * t * (3 - 2 * t)


@cache
def channel(i, j):
    """Profile 2 vertex height. Evaluate the depth function only at knots."""
    x, z = i * CELL, j * CELL
    u = x - (-1.28)
    end = _blend((1.93 - u) / .58) * _blend((u + 2.25) / .62)
    edge = abs(z + .025 * math.sin(4 * u))
    taper = max(_blend((abs(x) - 3.05) / .55), _blend((abs(z) - 11) / 3))
    return taper * (-.61 + .014417 * z - .047157 * x) - .425 * end * _blend((.86 - edge) / .4)


def _height(x, z, node):
    """Mesh interpolation in cell units. The shared diagonal is (0,1)-(1,0)."""
    i, j = min(math.floor(x), NX - 1), min(math.floor(z), NZ - 1)
    a, b = x - i, z - j
    if a + b <= 1:
        return (1 - a - b) * node(i, j) + a * node(i + 1, j) + b * node(i, j + 1)
    return ((a + b - 1) * node(i + 1, j + 1) + (1 - a) * node(i, j + 1)
            + (1 - b) * node(i + 1, j))


def _knots(lo, hi):
    return range(math.ceil(lo), math.floor(hi) + 1)


def _candidates(left, right, rear, front, node):
    # On each clipped triangle the gap is affine. Check its vertices. Among
    # grid vertices in one row only the highest can win (no roll).
    columns, rows = _knots(left, right), _knots(rear, front)
    for j in rows:
        i = max(columns, key=lambda k: node(k, j))
        yield i, j, node(i, j)
    # Rectangle corners and intersections with grid lines and diagonals x+z=k.
    for x in (left, right):
        diagonals = (k - x for k in _knots(x + rear, x + front))
        for z in chain((rear, front), rows, diagonals):
            yield x, z, _height(x, z, node)
    for z in (rear, front):
        diagonals = (k - z for k in _knots(z + left, z + right))
        for x in chain(columns, diagonals):
            yield x, z, _height(x, z, node)


class Gap(NamedTuple):
    gap_m: float
    lane_x_m: float
    lane_z_m: float
    road_y_m: float
    pad_y_m: float
    pad_local_x_m: float
    pad_local_z_m: float

    def report(self):
        # Suppress binary tails only after choosing the minimum.
        return {k: round(v, 9) or 0. for k, v in self._asdict().items()}


def minimum(x, y, z, pitch_deg=0., *, node=channel, bottom=BOTTOM):
    """Minimise pad Y minus road Y. Ties prefer forward Z, then smaller X."""
    if not all(map(math.isfinite, (x, y, z, pitch_deg, bottom))) or abs(pitch_deg) >= 90:
        raise ValueError("expected finite coordinates and pitch strictly within +/-90 degrees")
    angle = math.radians(pitch_deg)
    c, s = math.cos(angle), math.sin(angle)
    # Rotate (a, bottom, b) about the body origin, not the centre of mass.
    centre = z + bottom * s
    left, right = (x - HALF_WIDTH) / CELL, (x + HALF_WIDTH) / CELL
    rear, front = (centre - HALF_LENGTH * c) / CELL, (centre + HALF_LENGTH * c) / CELL
    if left < -NX or right > NX or rear < -NZ or front > NZ:
        raise ValueError("underbody footprint leaves the F7 mesh")

    def pad_y(lane_z):
        return y + bottom * c - (lane_z - centre) * s / c

    gap, neg_z, lane_x, road = min(
        (pad_y(j * CELL) - height, -j * CELL, i * CELL, height)
        for i, j, height in _candidates(left, right, rear, front, node))
    lane_z = -neg_z
    return Gap(gap, lane_x, lane_z, road, pad_y(lane_z), lane_x - x, (lane_z - centre) / c)


def _sensitivity(origin):
    """One conditional zero if a five-degree nose-down trial brackets it."""
    lo, hi = 0., 5.
    level, tilted = minimum(*origin), minimum(*origin, hi)
    result = {"gap_at_5_deg_m": round(tilted.gap_m, 9), "zero_example": None}
    if level.gap_m > 1e-12 and tilted.gap_m <= 0:
        for _ in range(32):
            mid = (lo + hi) / 2
            if minimum(*origin, mid).gap_m > 0:
                lo = mid
            else:
                hi = mid
        result["zero_example"] = {"pitch_deg": round(hi, 8), **minimum(*origin, hi).report()}
    return result


def _run(run, rows):
    samples = []
    for row in rows:
        step = int(row[1])
        sample = drive.parse(row, f"run {run} step {step}", 2, step)
        samples.append((step, sample, minimum(*sample[:3])))

    def first(predicate):
        return next((tick for tick, s, _ in samples if predicate(s)), None)

    def lowest(entries):
        # On a level plateau prefer the origin closest to the channel axis,
        # then the earliest step. Neither wheel data nor flags break ties.
        step, s, gap = min(entries, key=lambda item: (item[2].gap_m, abs(item[1].z)))
        return {"step": step, "origin_m": s[:3], "support": s.support,
                "stuck": s.stuck, **gap.report()}

    level = lowest(samples)
    return {
        "run": run, "route": 2, "samples": len(samples),
        "first_zero_front_N_step": first(lambda s: s.front == 0),
        "first_support_step": first(lambda s: s.support),
        "first_stuck_step": first(lambda s: s.stuck),
        "level_minimum": level,
        "level_minimum_while_stuck": lowest(entry for entry in samples if entry[1].stuck),
        "pitch_test_at_level_minimum": _sensitivity(level["origin_m"]),
    }


def analyze(raw):
    """Validate the complete, immutable CSV snapshot before selecting runs."""
    stream = io.StringIO(raw.decode("utf-8-sig"), newline="")
    drive.validate(stream)
    stream.seek(0)
    reader = csv.reader(stream, strict=True)
    next(reader)
    blocks = groupby(reader, key=lambda row: int(row[0]))
    return {
        "trace_sha256": hashlib.sha256(raw).hexdigest(),
        "model": "F7 channel, continuous box bottom, zero roll and yaw. "
                 "Positive gap means separation. Nose-down pitch trials are hypothetical. "
                 "Orientation and contact points are absent. CSV support records road "
                 "collision with normal.y > 0.7. Stuck requires sustained support.",
        "ties": "Prefer maximum lane z then minimum x. Across steps prefer the "
                "origin nearest z=0 then the earliest sample.",
        "tick_s": .01, "sample_stride": drive.STRIDE,
        "runs": [_run(n, rows) for n, (route, rows) in enumerate(blocks, 1) if route == 2],
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace", type=Path, metavar="drive.csv")
    args = parser.parse_args(argv)
    try:
        report = analyze(args.trace.read_bytes())
    except OSError as exc:
        print(f"Cannot read trace: {exc}", file=sys.stderr)
        return 2
    except (ValueError, csv.Error) as exc:
        print(f"Invalid probe input: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
