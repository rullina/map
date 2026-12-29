"""Compare front tyre support at sampled F7 drive.csv positions (Map 705493c).

Synthetic lane only. Level body, straight ahead, no steer. Local xyz is logged
after Simulate, drop_m before it. The trace lacks attitude. Neither forces nor
the recorded suspension motion can be reconstructed. Positive gaps mean droop.
Raw geometry extends beyond ray reach. Only per-wheel travel is capped at 90 mm.

Centre29 and width29 use the same TavdaDriveCar.Circle angles, with either a
single ray or the full lateral interval at each angle. Disk and cylinder allow
continuous angles. The rigid 200 mm width is an experiment, independent of the
195 mm visual mesh. Double precision, no tyre deformation or PhysX replay.
"""

import argparse
from bisect import bisect_left, bisect_right
import csv
from functools import lru_cache, partial
from hashlib import sha256
import io
from itertools import groupby
import math
from pathlib import Path
import sys
from typing import NamedTuple

import validate_drive


RADIUS, TRAVEL, AXLE, HALF_TRACK = .315, .09, 1.275, .735
HALF_WIDTH, TRACK = .100, -1.28
GRID = 20  # cells per metre on the 50 mm mesh
ANGLES = tuple(d for d in range(-72, 73, 3) if abs(d) <= 9 or d % 6 == 0)
OFFSETS = tuple(RADIUS * math.sin(math.radians(d)) for d in ANGLES)
SAGS = tuple(RADIUS * (1 - math.cos(math.radians(d))) for d in ANGLES)


def blend(t):
    t = min(1., max(0., t))
    return t * t * (3 - 2 * t)


@lru_cache(maxsize=8192)
def vertex(profile, i, j):
    """TavdaDriveSurface.Vertices and Depth at integer grid nodes only."""
    x, z = i / GRID, j / GRID
    u = x - TRACK
    taper = max(blend((abs(x) - 3.05) / .55), blend((abs(z) - 11) / 3))
    y = taper * (-.61 + .014417 * z - .047157 * x)
    if profile == 0:
        return y
    if profile == 1:
        return y - .05 * blend(1 - ((u - .735) / .4)**2 - (z / .6)**2)
    if profile != 2:
        raise ValueError("unknown surface profile")
    end = blend((1.93 - u) / .58) * blend((u + 2.25) / .62)
    edge = abs(z + .025 * math.sin(4 * u))
    return y - .425 * end * blend((.86 - edge) / .4)


def sections(height, x, z, half):
    """Yield (forward offset, height) segments of the clipped tyre strip.

    At fixed z, height on each triangle is affine across x. Its maximum
    occurs at a strip boundary, grid line or mesh diagonal. Include all
    three, even when the winning point is inside the width.
    """
    left, right = (x - half) * GRID, (x + half) * GRID
    rows = range(math.floor((z - RADIUS) * GRID), math.ceil((z + RADIUS) * GRID))
    first = math.floor(left)
    last = max(first, math.ceil(right) - 1)
    for i in range(first, last + 1):
        lo, hi = max(0., left - i), min(1., right - i)
        for j in rows:
            a, b = height(i, j), height(i + 1, j)
            c, d = height(i, j + 1), height(i + 1, j + 1)
            start, end = j / GRID - z, (j + 1) / GRID - z
            # Triangles (a,c,b), (c,d,b) meet where fx + fz = 1.
            p = ((j + 1 - lo) / GRID - z, c + lo * (b - c))
            q = ((j + 1 - hi) / GRID - z, c + hi * (b - c))
            if hi > lo:
                yield q, p
            # Each interior grid line is shared by two adjacent cells.
            cuts = [(lo, p)]
            if hi > lo and i == last:
                cuts.append((hi, q))
            for f, mid in cuts:
                if f < 1:
                    yield (start, a + f * (b - a)), mid
                if f > 0:
                    yield mid, (end, c + f * (d - c))


def gaps(height, x, z, half):
    """Minimum 29-probe and continuous gaps relative to a level body at y=0."""
    sampled = continuous = math.inf
    for (a, ya), (b, yb) in sections(height, x, z, half):
        if a >= b or a > RADIUS or b < -RADIUS:
            continue
        slope = (yb - ya) / (b - a)
        # Minimise R - sqrt(R^2 - t^2) - terrain(t) on this edge.
        t = min(b, max(a, RADIUS * slope / math.hypot(1., slope)))
        sag = RADIUS - math.sqrt(max(0., RADIUS**2 - t*t))
        continuous = min(continuous, sag - (ya + slope * (t - a)))
        for k in range(bisect_left(OFFSETS, a), bisect_right(OFFSETS, b)):
            sampled = min(sampled, SAGS[k] - (ya + slope * (OFFSETS[k] - a)))
    return sampled, continuous


class Drop(NamedTuple):
    centre29: float
    width29: float
    disk: float
    cylinder: float

    def limited(self):
        return Drop(*(min(TRAVEL, gap) for gap in self))

    def biases(self):
        return (self.centre29 - self.width29, self.disk - self.cylinder,
                self.centre29 - self.disk, self.centre29 - self.cylinder)


def wheel(height, x, y, z):
    """Wheel x and z, body y, in local metres. Require a full footprint."""
    if not all(map(math.isfinite, (x, y, z))):
        raise ValueError("non-finite pose")
    if abs(x) + HALF_WIDTH > 72 / GRID or abs(z) + RADIUS > 280 / GRID:
        raise ValueError("tyre extends beyond the F7 mesh")
    if y + RADIUS + .35 <= 0:
        raise ValueError("ray origin must be above the F7 surface")
    centre29, disk = gaps(height, x, z, 0.)
    width29, cylinder = gaps(height, x, z, HALF_WIDTH)
    return Drop(y + centre29, y + width29, y + disk, y + cylinder)


def front(route, x, y, z):
    """TavdaDriveTrial.Restart uses the washout mesh for the bypass too."""
    height = partial(vertex, min(route, 2))
    return tuple(wheel(height, x + side, y, z + AXLE)
                 for side in (-HALF_TRACK, HALF_TRACK))


def runs(data):
    """Validate the same bytes used for geometry. Keep the two traps separate."""
    stream = io.StringIO(data.decode("utf-8-sig"), newline="")
    validate_drive.validate(stream)
    stream.seek(0)
    blocks = groupby(csv.DictReader(stream), key=lambda row: int(row["route"]))
    for run, (route, rows) in enumerate(blocks, 1):
        samples = []
        for row in rows:
            step = int(row["step"])
            x, y, z = (float(row[k]) for k in ("x", "y", "z"))
            try:
                left, right = front(route, x, y, z)
            except ValueError as exc:
                raise ValueError(f"run {run} step {step} - {exc}") from exc
            samples.append((step, x, y, z, left, right))
        yield run, route, samples


def contacts(left, right):
    # Limit each spring before taking the front mean, as in DriveCar.Wheel.
    for mode in ("raw", "limited"):
        if mode == "limited":
            left, right = left.limited(), right.limited()
        yield mode, "L", left
        yield mode, "R", right
        yield mode, "front", Drop(*((a + b) / 2 for a, b in zip(left, right)))


BIASES = ("width29", "width_continuous", "arc_centre", "total")


def summary(blocks, digest):
    print(f"Synthetic F7 | sha256={digest} | level, straight, front | 29 probes | 200 mm")
    print("Peak excess drop in mm @ step (50 ms samples). Raw extends past ray reach.")
    print("Limited = cap each wheel at 90 mm before averaging. No pose or force replay.")
    print("bias_width29=centre29-width29  bias_width_continuous=disk-cylinder  "
          "bias_arc_centre=centre29-disk  bias_total=centre29-cylinder")
    for run, route, samples in blocks:
        # Compare geometric reach only. A ray in range need not carry load.
        regained = sum(d.centre29 >= TRAVEL > d.cylinder
                       for *_, left, right in samples for d in (left, right))
        print(f"run={run} route={route} samples={len(samples)} "
              f"centre29_out_cylinder_in={regained}/{2*len(samples)}")
        peaks = {}
        for step, *_, left, right in samples:
            for mode, side, drop in contacts(left, right):
                series = peaks.setdefault((mode, side), [])
                series.append((step, drop.biases()))
        for (mode, side), series in peaks.items():
            fields = []
            for i, name in enumerate(BIASES):
                step, values = max(series, key=lambda p: p[1][i])
                fields.append(f"bias_{name}={1000*values[i]:.4f}@{step}")
            print(f"  {mode:7} {side:5}", *fields)


def table(blocks):
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["run", "route", "step", "x_m", "y_m", "z_m", "front_z_m",
                     "mode", "side"] + [f"{k}_mm" for k in Drop._fields] +
                    [f"bias_{k}_mm" for k in BIASES])
    for run, route, samples in blocks:
        for step, x, y, z, left, right in samples:
            for mode, side, drop in contacts(left, right):
                writer.writerow([run, route, step, x, y, z, f"{z + AXLE:.5f}", mode, side] +
                                [f"{1000*v:.6f}" for v in (*drop, *drop.biases())])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace", type=Path, metavar="drive.csv")
    parser.add_argument("--csv", action="store_true", help="emit per-pose comparisons on stdout")
    args = parser.parse_args(argv)
    try:
        data = args.trace.read_bytes()
        blocks = list(runs(data))
    except OSError as exc:
        print(f"Cannot read trace: {exc}", file=sys.stderr)
        return 2
    except (ValueError, csv.Error) as exc:
        print(f"Invalid trace: {exc}", file=sys.stderr)
        return 1
    if args.csv:
        table(blocks)
    else:
        summary(blocks, sha256(data).hexdigest())
    return 0


if __name__ == "__main__":
    sys.exit(main())
