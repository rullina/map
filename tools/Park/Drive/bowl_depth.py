"""Offline F7 profile 1 (key 2), local metres at Map 705493c.

Straight, level, zero steer. Depth is positive down from the flat lane.
Use nominal dimensions in double precision. The arc is a geometric comparison
only. No body motion, tyre width, float transforms or PhysX raycasts.
"""

from bisect import bisect_right
import math
from typing import NamedTuple


# TavdaDriveSurface.Depth / Vertices, TavdaDriveTrial.Restart, TavdaDriveCar.Hub
TRACK, HALF_TRACK, AXLE = -1.28, .735, 1.275
RADIUS = .315
PITCH = .05
CENTRE_X = TRACK + .735  # Surface.Depth has its own fixed offset.
FRONT_X = TRACK + HALF_TRACK
HALF_LENGTH = .6
DEPTH = .05
PEAK_TOL = 2e-10  # metres, numerical error in a peak value, not its location

# TavdaDriveCar.Circle. Forward offset and vertical sag from the lowest point,
# in units of radius. The centre ray bounds drop by 50 mm < 90 mm travel.
ANGLES = [deg for deg in range(-72, 73, 3) if abs(deg) <= 9 or deg % 6 == 0]
ARC = tuple((math.sin(a), 1 - math.cos(a)) for a in map(math.radians, ANGLES))


def bowl(x, z):
    """SmoothStep(0, 1, 1 - r²) before sampling the 50 mm grid."""
    t = max(0., 1 - ((x - CENTRE_X) / .4)**2 - (z / HALF_LENGTH)**2)
    return DEPTH * t*t * (3 - 2*t)


def cut(rows, fraction, split="mesh"):
    """Cut a strip of (z, low-X depth, high-X depth) rows at fixed X."""
    if not 0 <= fraction <= 1 or split not in ("mesh", "flipped", "bilinear"):
        raise ValueError("invalid strip cut")
    t = fraction
    points = []
    for i, (z, left, right) in enumerate(rows):
        if i and 0 < t < 1 and split != "bilinear":
            z0, a, b = rows[i-1]
            # Triangles (k,next,k+1) and (next,next+1,k+1) share next--k+1.
            if split == "mesh":
                points.append((z0 + (1-t)*(z-z0), (1-t)*left + t*b))
            else:
                points.append((z0 + t*(z-z0), (1-t)*a + t*right))
        points.append((z, (1-t)*left + t*right))
    return Section(points)


def front_section(x=FRONT_X, *, flat=False, split="mesh"):
    """One column of cells, including a full radius beyond both lips."""
    # All vertices used here have zero taper, so profile 0 has Y = 0.
    if not -3.05 <= x <= 3.05:
        raise ValueError("outside the untapered lane")
    q = x / PITCH
    # A grid line needs one edge, never a near-zero diagonal segment.
    if abs(q-round(q)) < 1e-12:
        q = round(q)
    i = math.floor(q)
    left, right = i * PITCH, math.ceil(q) * PITCH
    rows = []
    for j in range(-20, 21):
        z = j * PITCH
        rows.append((z, 0., 0.) if flat else (z, bowl(left, z), bowl(right, z)))
    return cut(rows, q-i, split)


class Minimum(NamedTuple):
    z: float           # longitudinal hub coordinate
    drop: float        # radius minus hub Y
    contact_z: float   # one limiting point, possibly tied


class Section:
    """Piecewise linear road depth. Retain row edges and triangle diagonals."""

    def __init__(self, points):
        self.points = tuple(points)
        if len(self.points) < 2 or not all(math.isfinite(z) and math.isfinite(d)
                                          for z, d in self.points):
            raise ValueError("need finite road points")
        self.z = tuple(z for z, d in self.points)
        self.segments = []
        for (a, d), (b, e) in zip(self.points, self.points[1:]):
            if b <= a:
                raise ValueError("road coordinates must increase")
            m = (e-d)/(b-a)
            self.segments.append((a, b, d, m, -m/math.hypot(1, m)))

    def at(self, z):
        if not self.z[0] <= z <= self.z[-1]:
            raise ValueError("outside the road section")
        if z == self.z[-1]:
            return self.points[-1][1]
        a, _, d, m, _ = self.segments[bisect_right(self.z, z)-1]
        return d + m*(z-a)

    def _cover(self, lo, hi, radius):
        if not (math.isfinite(radius) and radius > 0 and lo <= hi
                and self.z[0] <= lo-radius and hi+radius <= self.z[-1]):
            raise ValueError("need a positive radius and full wheel coverage")

    def disk(self, z, radius=RADIUS):
        """Minimise depth(u) + R - sqrt(R² - (u-z)²) over the lower semicircle."""
        self._cover(z, z, radius)
        best = math.inf
        for a, b, d, m, offset in self.segments:
            if b < z-radius or a > z+radius:
                continue
            # Convex on this segment. Clamp its tangent to the nearer endpoint.
            u = min(b, max(a, z + radius*offset))
            s2 = (u-z)**2
            sag = s2 / (radius + math.sqrt(max(0., radius**2 - s2)))
            drop = d + m*(u-a) + sag
            if drop < best:
                best, contact = drop, u
        return Minimum(z, best, contact)

    def rays(self, z, radius=RADIUS):
        """For a level hub Y = R, hit.distance - raise - p.y = depth + sag."""
        self._cover(z, z, radius)
        drop, contact = min((self.at(z + radius*s) + radius*h, z + radius*s)
                            for s, h in ARC)
        return Minimum(z, drop, contact)

    def lowest(self, lo=-HALF_LENGTH, hi=HALF_LENGTH, radius=RADIUS, *, rays=False):
        """Find the lowest hub over one bowl without assuming symmetry.

        If the limiting contact is on the increasing-depth flank, every hub
        farther back can use that same offset and can sink no deeper. Discard
        that half. The decreasing flank gives the converse. This works for
        both a continuum of offsets and the fixed arc. Depth error is bounded
        by the final bracket width times the largest absolute segment slope.
        """
        self._cover(lo, hi, radius)
        peak, depth = max(self.points, key=lambda point: point[1])
        if any((a < peak and m < 0) or (a >= peak and m > 0)
               for a, b, d, m, offset in self.segments):
            raise ValueError("expected one bowl with monotone flanks")
        support = self.rays if rays else self.disk
        while hi-lo > 1e-10:
            hit = support((lo+hi)/2, radius)
            if hit.drop >= depth or hit.z == lo or hit.z == hi:
                return hit
            if hit.contact_z < peak:
                lo = hit.z
            else:
                hi = hit.z
        return support((lo+hi)/2, radius)


def differences(mesh, other):
    """Signed extrema of mesh depth minus the alternative, with locations."""
    # Both profiles are affine between adjacent knots of their union.
    deltas = [(mesh.at(z)-other.at(z), z) for z in set(mesh.z + other.z)]
    return min(deltas), max(deltas)


def peak_gap(gap, slope_bound):
    """Bound the maximum gap across both lips, including between mesh knots.

    A function with slope bounded by L lies below both lines rising inward
    from the endpoints at slope L. Their intersection bounds the interval.
    """
    a, b = -HALF_LENGTH, HALF_LENGTH
    fa, fb = gap(a), gap(b)
    best = max((fa, a), (fb, b))
    pending = [(a, fa, b, fb)]
    while pending:
        a, fa, b, fb = pending.pop()
        if (fa + fb + slope_bound*(b-a))/2 <= best[0] + PEAK_TOL:
            continue
        z = (a+b)/2
        value = gap(z)
        best = max(best, (value, z))
        pending.extend(((z, value, b, fb), (a, fa, z, value)))
    return best


def crossing_errors(mesh):
    """Peak depth and arc errors on the nominal profile 1 front track."""
    # On the centreline |d'| = 12 D/L * t³(1-t²), t = |z|/L, peak t² = 3/5.
    # Both wheel envelopes are minima of shifted mesh profiles plus constants,
    # so neither can vary faster than the steepest segment.
    smooth = 12*DEPTH/HALF_LENGTH * (3/5)**1.5 * (2/5)
    slope = max(abs(seg[3]) for seg in mesh.segments)
    shape = peak_gap(lambda z: abs(mesh.at(z)-bowl(FRONT_X, z)), slope+smooth)
    arc = peak_gap(lambda z: mesh.rays(z).drop-mesh.disk(z).drop, 2*slope)
    return shape, arc


def main():
    mesh = front_section()
    # An affine triangle reaches its maximum depth at a vertex. SmoothStep
    # decreases with elliptical distance, so the nearest grid vertex wins.
    vx = round(CENTRE_X / PITCH) * PITCH
    z, depth = max(mesh.points, key=lambda point: point[1])
    print("F7 key 2 | nominal local geometry (binary64) | straight single wheel | +Y up")
    print(f"radius_m={RADIUS:.3f} pitch_m={PITCH:.3f} sweep_z_m=[{-HALF_LENGTH},{HALF_LENGTH}]")
    print(f"analytic_mm={1000*DEPTH:.6f} centre_x_m={CENTRE_X:.6f} z_m=0")
    print(f"mesh_vertex_mm={1000*bowl(vx, 0):.6f} x_m={vx:.6f} z_m=0")
    print(f"track_mm={1000*depth:.6f} x_m={FRONT_X:.6f} z_m={z:.6f}")
    for name, hit in (("disk", mesh.lowest()), ("arc29", mesh.lowest(rays=True))):
        print(f"{name} drop_mm={1000*hit.drop:.6f} min_hub_y_m={RADIUS-hit.drop:.9f} "
              f"hub_z_m={hit.z:.9f} body_z_m={hit.z-AXLE:.9f}")
    for method in ("bilinear", "flipped"):
        low, high = differences(mesh, front_section(split=method))
        print(f"mesh_minus_{method} min_mm={low[0]*1000:.6f} at_z_m={low[1]:.6f} "
              f"max_mm={high[0]*1000:.6f} at_z_m={high[1]:.6f}")
    shape, arc = crossing_errors(mesh)
    print(f"max_abs_mesh_minus_analytic_mm={shape[0]*1000:.6f} near_z_m={shape[1]:.6f}")
    print(f"max_arc_minus_disk_mm={arc[0]*1000:.6f} near_z_m={arc[1]:.6f}")
    for name, control in (("profile0", front_section(flat=True)),
                          ("opposite_front", front_section(TRACK-HALF_TRACK))):
        print(f"{name} disk_mm={1000*control.lowest().drop:.6f} "
              f"arc29_mm={1000*control.lowest(rays=True).drop:.6f}")
    print("Static geometry only. AxleDrop averages both front suspensions in motion.")


if __name__ == "__main__":
    main()
