"""Read one TavdaDriveReview drive.csv in file order. No Unity or sibling files needed."""

import argparse
import csv
import math
from pathlib import Path
import re
import sys
from typing import NamedTuple


HEADER = "route,step,x,y,z,speed_mps,front_N,drop_m,slip_mps,support,stuck".split(",")
ROUTES = (0, 1, 2, 3, 2)
STRIDE = 5
HOLD = 300 // STRIDE
# For the unsteered bypass, use the 55 mm margin in docs/Park/Traction.md
# around x=1.85 as a sampled path tolerance. The CSV has no yaw or tyre positions.
BYPASS_MIN_X, BYPASS_MAX_X = 1.795, 1.905
MAX_SINGLE = 3.4028234663852886e38
DECIMAL = re.compile(r"-?[0-9]+(?:\.[0-9]+)?")
BOOL = {"True": True, "False": False}


class Sample(NamedTuple):
    x: float
    y: float
    z: float
    speed: float
    front: float
    drop: float
    slip: float
    support: bool
    stuck: bool

    def qualifies(self):
        # TavdaDriveCar.Advance, with forward input and no brake in Exercise.
        return (self.support and self.speed < .09 and self.front <= 600
                and self.drop >= .07 and self.slip >= 1)


def parse(row, where, route, step):
    if row is None:
        raise ValueError(f"{where} - unexpected EOF")
    if len(row) != len(HEADER):
        raise ValueError(f"{where} - expected 11 columns, got {len(row)}")
    if row[:2] != [str(route), str(step)]:
        raise ValueError(f"{where} - found route,step {row[0][:20]!r},{row[1][:20]!r}")
    numbers = []
    for key, token in zip(HEADER[2:9], row[2:9]):
        if not DECIMAL.fullmatch(token):
            raise ValueError(f"{where} - expected finite decimal in {key}")
        value = float(token)
        if not math.isfinite(value) or abs(value) > MAX_SINGLE:
            raise ValueError(f"{where} - expected finite Unity float in {key}")
        numbers.append(value)
    if row[9] not in BOOL or row[10] not in BOOL:
        raise ValueError(f"{where} - support and stuck must be True or False")
    s = Sample(*numbers, BOOL[row[9]], BOOL[row[10]])
    # Two driven wheel loads, each capped at 11200 N. Compression can make drop negative.
    if s.speed < 0 or s.slip < 0 or not 0 <= s.front <= 22400 or s.drop > .09:
        raise ValueError(f"{where} - impossible speed, slip, front load or drop")
    return s


def check_trap(rows, run):
    """Require a qualifying 300-tick window for each onset, then keep its anchor."""
    prefix = f"run {run} route 2"
    final = rows[-1]
    if not final.stuck:
        raise ValueError(f"{prefix} step 920 - missing sustained stuck flag")
    if not -2.125 <= final.z <= -.425:
        raise ValueError(f"{prefix} step 920 - outside trench z range")
    end = 0
    for i, sample in enumerate(rows):
        if i < end or not sample.stuck:
            continue
        # The first true sample is already the 60th observation, not the start.
        start = i + 1 - HOLD
        onset = (i + 1) * STRIDE
        if start < end:
            raise ValueError(f"{prefix} step {onset} - premature stuck flag")
        end = i + 1
        while end < len(rows) and rows[end].stuck:
            end += 1
        # contactStart is private. Use the first guaranteed sample as a proxy.
        anchor = rows[start][:3]
        peak = 0.0
        for j in range(start, end):
            s = rows[j]
            if not s.qualifies():
                raise ValueError(f"{prefix} step {(j + 1) * STRIDE} - "
                                 f"invalid support/speed/load/drop/slip for stuck at {onset}")
            peak = max(peak, math.dist(anchor, s[:3]))
            if peak > .08 + 1e-12:
                raise ValueError(f"{prefix} step {(j + 1) * STRIDE} - "
                                 f"3D displacement {peak:.6f} m exceeds 0.08 m")
        if end == len(rows):
            return (f"hold_samples={end - start} stuck_from={onset} "
                    f"max_displacement_m={peak:.5f}")


def validate(stream):
    reader = csv.reader(stream, strict=True)
    if next(reader, None) != HEADER:
        raise ValueError("line 1 - expected " + ",".join(HEADER))
    summaries = []
    total = traps = 0
    flat = first_trap = None
    for run, route in enumerate(ROUTES, 1):
        rows = []
        end = 920 if route == 2 else 620
        for step in range(STRIDE, end + 1, STRIDE):
            where = f"line {reader.line_num + 1} run {run} route {route} step {step}"
            s = parse(next(reader, None), where, route, step)
            if not rows:
                lane = 1.85 if route == 3 else -1.28
                if s.support or s.stuck or math.dist(s[:3], (lane, 0, -7)) > .025:
                    raise ValueError(f"{where} - expected a fresh start on x={lane}, z=-7")
            elif math.dist(s[:3], rows[-1][:3]) > .5:
                raise ValueError(f"{where} - position jump over 0.5 m in 0.05 s")
            if route != 2 and (s.support or s.stuck):
                raise ValueError(f"{where} - false support or stuck on control")
            if route == 3 and not BYPASS_MIN_X <= s.x <= BYPASS_MAX_X:
                raise ValueError(f"{where} - bypass x={s.x} m outside "
                                 f"[{BYPASS_MIN_X}, {BYPASS_MAX_X}] m")
            rows.append(s)

        total += len(rows)
        if route == 2:
            detail = check_trap(rows, run)
            traps += 1
            if first_trap is None:
                first_trap = rows
            elif rows == first_trap:
                detail += " (identical sampled repeat)"
        else:
            if not 3 <= s.z <= 8 or s.speed < 1:
                raise ValueError(f"{where} - control needs z in [3,8], speed >= 1 m/s")
            # A launch transient is present even on the flat lane. Require
            # extension and compression while the front axle crosses the cut.
            band = [r.drop for r in rows if abs(r.z + 1.275) <= .6]
            if not band:
                raise ValueError(f"{where} - missing lip window")
            if route == 0:
                flat = rows
            if route == 1:
                if rows == flat:
                    raise ValueError("run 2 route 1 - repeats the flat trace")
                if max(band) < .006 or min(band) > -.006:
                    raise ValueError("run 2 route 1 - missing sampled bowl response")
            elif max(map(abs, band)) > .001:
                raise ValueError(f"{where} - non-flat trace in control window")
            detail = (f"speed_mps={s.speed:.5f} lip_drop_m={max(0., max(band)):.5f} "
                      f"lip_rise_m={max(0., -min(band)):.5f}")
        summaries.append(f"run={run} route={route} samples={len(rows)} z={s.z:.5f} {detail}")

    if next(reader, None) is not None:
        raise ValueError("unexpected data after run 5 route 2 step 920")
    summaries.append(f"PASS sampled CSV: runs={len(ROUTES)} samples={total} "
                     f"traps={traps} controls={len(ROUTES) - traps}")
    return "\n".join(summaries)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace", type=Path, metavar="drive.csv", help="completed UTF-8 trace")
    args = parser.parse_args(argv)
    try:
        with args.trace.open("r", encoding="utf-8-sig", newline="") as stream:
            result = validate(stream)
    except OSError as exc:
        print(f"Cannot read trace: {exc}", file=sys.stderr)
        return 2
    except (ValueError, csv.Error) as exc:
        print(f"FAIL sampled CSV: {exc}", file=sys.stderr)
        return 1
    print(result)
    return 0


if __name__ == "__main__":
    sys.exit(main())
