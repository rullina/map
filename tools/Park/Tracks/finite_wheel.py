"""Q17, 60 m. Static horizontal cylinder on the pinned offline trial, in metres."""
import csv
import io
import json
from fractions import Fraction as Q
from hashlib import sha256
from math import ceil, floor, hypot, isqrt
from reference import trial, write_csv
from typing import NamedTuple

PINS = {
    "mesh": "9c40c463e5ba8a237a1533f470144ad18f93f531d8cc254e7087b697e85aea31",
    "sections": "bc4c2685f3fe714698960ae7ccfaa2ee421f0cd14270e72396776976a33d2ea9",
}
R, HALF = Q(3, 10), Q(1, 10)
# (longitudinal half-span, lower and upper axle offsets)
CASES = {"cylinder": (R, -HALF, HALF), "disk": (R, 0, 0),
         "lip_minus": (R, -HALF, -HALF), "lip_plus": (R, HALF, HALF),
         "transverse": (0, -HALF, HALF)}
SCALE = 10**15


def read(name):
    raw = trial()[name + ".json"]
    if sha256(raw).hexdigest() != PINS[name]:
        raise ValueError("Review changed 40 mm mesh input: " + name)
    return json.loads(raw, parse_float=Q)


def patch(mesh, section, column, baseline):
    """Use the centre vertex and the section normal. +u follows station, +v points to west_inner."""
    nx, nz = section["normal_xz"]
    # Rational half-angle parametrization keeps the frame exactly orthonormal.
    t = nz / (1 + nx)
    nx, nz = (1-t*t)/(1+t*t), 2*t/(1+t*t)
    i = mesh["stations_m"].index(section["station_m"]) * mesh["columns"] + column
    x0, _, z0 = mesh["xyz"][i]
    points = []
    for j, (x, y, z) in enumerate(mesh["xyz"]):
        x, z = x-x0, z-z0
        points.append((z*nx-x*nz, x*nx+z*nz, mesh["base_y"][j] if baseline else y))
    faces = []
    for k, ids in enumerate(zip(*[iter(mesh["indices"])]*3, strict=True)):
        tri = [points[j] for j in ids]
        if any(all(sign*p[d] > limit for p in tri)
               for d, limit in enumerate((R, HALF)) for sign in (-1, 1)):
            continue
        faces.append((k, tri))
    return faces


def mix(a, b, t):
    return tuple(x+t*(y-x) for x, y in zip(a, b))


def edges(poly):
    return zip(poly[-1:]+poly[:-1], poly)


def clip(poly, d, bound, sign):
    """Closed half-space, retaining point and line intersections."""
    out = []
    for a, b in edges(poly):
        p, q = sign*(a[d]-bound), sign*(b[d]-bound)
        if p*q < 0:
            out.append(mix(a, b, Q(p, p-q)))
        if q >= 0:
            out.append(b)
    return out


def candidate(a, b, radius):
    """Edge tangency, clamped to the clipped edge. Only the proposal uses float."""
    if a[0] == b[0]:
        return max(a, b, key=lambda p: p[2])
    slope = float(Q(b[2]-a[2], b[0]-a[0]))
    u = Q(float(radius)*slope/hypot(1, slope))
    return mix(a, b, max(0, min(1, (u-a[0])/(b[0]-a[0]))))


def root_down(x):
    return Q(isqrt(x.numerator*SCALE**2 // x.denominator), SCALE)


class Peak(NamedTuple):
    low: Q
    high: Q
    face: int
    u: Q
    v: Q
    y: Q


def peak(faces, span, left, right, radius=R):
    """Use rational (u,v,y) on a conforming mesh. Return bounds and a witness."""
    if radius <= 0 or not 0 <= span <= radius or left > right:
        raise ValueError("Invalid footprint")
    best, upper, area2 = None, None, 0
    intervals = []
    for face, tri in faces:
        poly = tri
        for d, bound, sign in ((0, -span, 1), (0, span, -1), (1, left, 1), (1, right, -1)):
            poly = clip(poly, d, bound, sign)
        if not poly:
            continue
        area2 += abs(sum(a[0]*b[1]-a[1]*b[0] for a, b in edges(poly)))
        if span == 0 or left == right:
            axis = 1 if span == 0 else 0
            coords = [p[axis] for p in poly]
            intervals.append((min(coords), max(coords)))
        # For fixed u, y is affine in v. An edge always attains the slice maximum.
        proposals = [candidate(a, b, radius) for a, b in edges(poly)]
        u, v, y = max(proposals, key=lambda p: p[2]+root_down(radius**2-p[0]**2))
        h = root_down(radius**2-u*u)
        if best is None or y+h > best[0]:
            best = (y+h, face, u, v, y)
        # Circle tangent bounds the entire face. The numerator is nonnegative.
        if h:
            cap = max(height+(radius**2-u*s)/h for s, _, height in poly)
        else:
            cap = max(p[2] for p in poly) + (0 if all(p[0] == u for p in poly) else radius)
        upper = cap if upper is None else max(upper, cap)
    if best is None or area2 != 4*span*(right-left):
        raise ValueError("Missing or incomplete footprint")
    if intervals:
        covered, end = (left, right) if span == 0 else (-span, span)
        for lo, hi in sorted(intervals):
            if lo > covered:
                raise ValueError("Gap in section")
            covered = max(covered, hi)
        if covered < end:
            raise ValueError("Short section")
    low, face, u, v, y = best
    if not 0 <= upper-low <= Q(1, 10**10):
        raise ArithmeticError("Unresolved support interval")
    return Peak(low, upper, face, u, v, y)


def results():
    mesh = read("mesh")
    section, = [s for s in read("sections")["sections"] if s["station_m"] == 60]
    for name, column in zip(mesh["band_names"], mesh["centre_columns"], strict=True):
        base, trial = (patch(mesh, section, column, flag) for flag in (True, False))
        # Pointwise vertex drops also bound the difference of the two maxima.
        drops = [p[2]-q[2] for (_, a), (_, b) in zip(base, trial, strict=True)
                 for p, q in zip(a, b, strict=True)]
        for case, box in CASES.items():
            a, b = peak(base, *box), peak(trial, *box)
            yield name, case, a, b, max(min(drops), a.low-b.high), min(max(drops), a.high-b.low)


def table(rows):
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    fields = ["axis_lo_m", "axis_hi_m", "face", "u_m", "v_m", "contact_y_m"]
    writer.writerow(["station_m", "band", "case", "radius_mm", "width_mm", "trial_depth_mm",
                     "observed_depth_mm", "drop_lo_mm", "drop_hi_mm"] +
                    [s+"_"+f for s in ("base", "trial") for f in fields])

    def contact(p):
        return [f"{floor(p.low*10**9)/1e9:.9f}", f"{ceil(p.high*10**9)/1e9:.9f}",
                p.face, *(f"{float(x):.9f}" for x in (p.u, p.v, p.y))]

    for band, case, a, b, low, high in rows:
        _, left, right = CASES[case]
        writer.writerow([60, band, case, int(R*1000), int((right-left)*1000), 40, "",
                         f"{floor(low*10**9)/1e6:.6f}", f"{ceil(high*10**9)/1e6:.6f}",
                         *contact(a), *contact(b)])
    return out.getvalue()


if __name__ == "__main__":
    write_csv(table(results()).encode("ascii"))
