"""Offline F7 centre rib and wheel probes on the synthetic washout, in metres.

Run this test in the Map tree with Python 3.11+. No Unity, capture files or packages required.
-verifyTraction at 1aeb7d8, route 2. SHA-256 prefixes for the archived inputs
are f21c85c24d74 (drive.csv) and d133ba1f7b95 (Wheel.png).
CSV reports post-step position, pre-step mean drop and total front load.
Orientation and spin are absent. The double-precision tolerances pin the offline model only.
"""

from bisect import bisect_right
from itertools import pairwise
from math import atan2, cos, dist, floor, hypot, pi, radians, sin, tan, tau
from pathlib import Path
import re
import unittest


SCRIPTS = Path(__file__).resolve().parents[3] / "Assets/Scripts/Tavda"
R, TRAVEL, AXLE, TRACK_HALF = .315, .090, 1.275, .735
N, GRID = 96, .05
SAG = R * (1 - cos(pi / N))
ARC = [a for a in range(-72, 73, 3) if abs(a) <= 9 or a % 6 == 0]

# step -> local x, y, z, mean front drop, summed front load. Both trap passes.
TRACE = {
    270: (-1.27893, .00001, -2.19961, .00001, 6131.33),
    280: (-1.27905, -.00408, -1.99585, .01702, 1924.30),
    285: (-1.27911, -.01830, -1.89812, .03924, 425.99),
    920: (-1.27999, -.07880, -1.70350, .09000, 0.00),
}


def rotate(x, y, z, pitch, roll, yaw=0):
    """Body to lane, angles in degrees. Aim() removes yaw from the camera."""
    a, b, c = map(radians, (pitch, roll, yaw))
    x, y = x*cos(b) - y*sin(b), x*sin(b) + y*cos(b)
    y, z = y*cos(a) - z*sin(a), y*sin(a) + z*cos(a)
    return x*cos(c) + z*sin(c), y, z*cos(c) - x*sin(c)


def height(x, z):
    """DriveSurface.Vertices(2) at a grid corner inside the untapered lane."""
    def blend(t):
        t = min(1, max(0, t))
        return t*t*(3 - 2*t)

    u = x + 1.28
    end = blend((1.93-u)/.58) * blend((u+2.25)/.62)
    return -.425 * end * blend((.86 - abs(z + .025*sin(4*u))) / .4)


def section(position, side, pitch=0, roll=0, yaw=0):
    """Cut shared road triangles at the front spindle. Return (forward, up)
    knots relative to the undropped pivot. Straight steering, small tilts only.
    """
    x, y, z = position
    axes = [rotate(*v, pitch, roll, yaw) for v in ((1, 0, 0), (0, 1, 0), (0, 0, 1))]
    dx, _, dz = rotate(side*TRACK_HALF, R, AXLE, pitch, roll, yaw)
    i0, j0 = floor((x+dx)/GRID), floor((z+dz)/GRID)
    points = {}
    for i in range(i0-2, i0+4):
        for j in range(j0-10, j0+11):
            X, Z = i*GRID, j*GRID
            Y = height(X, Z)
            across, up, forward = (a*(X-x) + b*(Y-y) + c*(Z-z) for a, b, c in axes)
            points[i, j] = across - side*TRACK_HALF, forward - AXLE, up - R

    knots = set()
    for i in range(i0-2, i0+3):
        for j in range(j0-10, j0+10):
            k, nxt, right = points[i, j], points[i, j+1], points[i+1, j]
            # Include the next -> k+1 diagonal, not a bilinear height lookup.
            for (a, u, v), (b, s, t) in ((k, nxt), (k, right), (nxt, right)):
                if (a < 0) != (b < 0):
                    f = a/(a-b)
                    knots.add((u + f*(s-u), v + f*(t-v)))
    curve = sorted(knots)
    if not curve or curve[0][0] >= -R or curve[-1][0] <= R:
        raise ValueError("incomplete wheel section")
    return curve


def at(curve, u):
    i = bisect_right(curve, (u, float("inf")))
    (a, h), (b, k) = curve[i-1:i+1]
    return h + (u-a)*(k-h)/(b-a)


def probe(curve):
    """TavdaDriveCar.Wheel, in the pivot frame. The ray starts 350 mm up."""
    drop, hit = TRAVEL, None
    for deg in ARC:
        u, depth = R*sin(radians(deg)), R*cos(radians(deg))
        v = at(curve, u)
        gap = -v - depth
        if v <= .35 and gap < drop:
            drop, hit = gap, (deg, u, v)
    return drop, hit


def nearest(curve, drop):
    """Signed radial clearance to the finite section, independent of the rays."""
    def clipped(p, q):
        u, v = p
        du, dv = q[0]-u, q[1]-v
        t = -(u*du + (v+drop)*dv)/(du*du + dv*dv)
        t = max(0, min(1, t))
        u, v = u+t*du, v+t*dv
        return hypot(u, v+drop) - R, u, v
    return min(clipped(a, b) for a, b in pairwise(curve))


def rib(side, spin):
    # Left child reflects Z in this section, then the common X pivot rolls it.
    angles = (spin + side*tau*j/N for j in range(N))
    return [(R*sin(a), R*cos(a)) for a in angles]


def rib_radius(u, v, spin):
    """Radius where a ray from the hub meets the regular polygon."""
    offset = (atan2(u, v) - spin) % (tau/N) - pi/N
    return (R-SAG)/cos(offset)


def visible_gap(curve, drop, side, spin):
    """Exact signed gap along car up. Both traces are linear between knots."""
    ring = rib(side, spin)
    gaps = [v - drop - at(curve, u) for u, v in ring]
    for (a, h), (b, k) in pairwise(ring + ring[:1]):
        if (b-a)*side >= 0:  # upper half
            continue
        for u, v in curve:
            if min(a, b) < u < max(a, b):
                gaps.append(h + (u-a)*(k-h)/(b-a) - drop - v)
    return min(gaps)


def pixel(x, y, z):
    """DriveTrial.Aim pose 2, mirrored 1600 x 900, relative to the body origin."""
    x, y, z = x-2.83, y-.32, z-1.54
    length = hypot(2.83, .12, .35)
    fx, fy, fz = -2.83/length, -.12/length, -.35/length
    depth = x*fx + y*fy + z*fz
    scale = 450 / (tan(radians(17))*depth*hypot(fx, fz))
    return 800 - scale*(fz*x - fx*z), 450 - scale*(y - fy*depth)


class WheelSeatTests(unittest.TestCase):
    def test_runtime_contract(self):
        # Pin the geometry mirrored here. Leave cosmetics and the lane paint free.
        def check(name, *parts):
            text = (SCRIPTS / f"Tavda{name}.cs").read_text(encoding="utf-8-sig")
            code = "".join(re.sub(r"//.*", "", text).split())
            for part in parts:
                self.assertIn("".join(part.split()), code, f"{name} changed: {part}")
            return code

        check("DriveCar",
              "Radius = .315f, Travel = .09f, Axle = 1.275f, HalfTrack = .735f;",
              "var arc = new Vector2[29];", "for (int deg = -72; deg <= 72; deg += 3)",
              "if (Mathf.Abs(deg) > 9 && deg % 6 != 0) continue;",
              "float angle = deg * Mathf.Deg2Rad;",
              "new Vector2(Mathf.Sin(angle), Mathf.Cos(angle)) * Radius;",
              "TavdaTrialWheel.Build(transform, shader, (i & 1) != 0)",
              "new Vector3((i & 1) == 0 ? -HalfTrack : HalfTrack, Radius, i < 2 ? Axle : -Axle)",
              "var pivot = Body.position + Body.rotation * hub;",
              "var up = Body.rotation * Vector3.up;",
              "var turn = Quaternion.Euler(0, driven ? steering : 0, 0);",
              "var facing = Body.rotation * turn * Vector3.forward;",
              "float drop = Travel;", "foreach (Vector2 p in Arc)", "const float raise = .35f;",
              "new Ray(pivot + facing * p.x + up * raise, -up)",
              "road.Raycast(ray,out var hit,raise + p.y + Travel)",
              "float gap = hit.distance - raise - p.y; if (gap >= drop) continue;",
              "drop = gap; contact = hit.point; normal = (up * p.y - facing * p.x) / Radius;",
              "wheels[i].SetLocalPositionAndRotation(hub - Vector3.up * drop,"
              "turn * Quaternion.Euler(angles[i],0,0));",
              "AxleDrop += .5f * drop;",
              "Wheel(i,throttle,brake); scene.Simulate(Step);")
        wheel = check("TrialWheel",
                      "const float Tau = 2f * Mathf.PI;",
                      "root.transform.SetParent(parent, false);",
                      "visual.transform.SetParent(root.transform, false);",
                      "if (!right) visual.transform.localRotation = new Quaternion(0f,1f,0f,0f);",
                      "visual.AddComponent<MeshFilter>().sharedMesh = wheel;",
                      "Turn(Rubber, 96, Vector3.zero,", "(-12,315),(12,315)",
                      "Turn(Alloy,80,Vector3.zero,(68,181),(74,193),(79,202),(84,205),",
                      "Radial(float a) => new Vector3(0, Mathf.Cos(a), Mathf.Sin(a));",
                      "directions[j] = Radial(Tau * j / steps);",
                      "Add(centre + Vector3.right * x + directions[j] * r,",
                      "if (a) Triangle(material, p, after[i] + next, q);",
                      "if (b) Triangle(material, p, q, before[k] + j);",
                      "vertices.Add(position * .001f);")
        self.assertNotRegex(wheel, r"\.local(Position|Scale)\b")
        check("DriveSurface", "Track = -1.28f;", "Pitch = .05f;",
              "triangles[n++] = k; triangles[n++] = next; triangles[n++] = k + 1;"
              "triangles[n++] = next; triangles[n++] = next + 1; triangles[n++] = k + 1;",
              "lane.AddComponent<MeshFilter>().sharedMesh = surface;",
              "Floor = lane.AddComponent<MeshCollider>();",
              "surface.vertices = Vertices(profile);", "Floor.sharedMesh = surface;",
              "Blend(float x) => Mathf.SmoothStep(0, 1, x);",
              "new Vector3(x, y - Depth(profile,x,z), z);",
              "float end = Blend((1.93f-u)/.58f) * Blend((u+2.25f)/.62f);",
              "float edge = Mathf.Abs(z + .025f * Mathf.Sin(4 * u));",
              "return .425f * end * Blend((.86f - edge)/.4f);")
        check("DriveTrial", "eye = new Vector3(2.83f,.32f,1.54f);",
              "target = new Vector3(0,.20f,1.19f); fov = 34;",
              "car.Body.position + bearing * eye, bearing * Quaternion.LookRotation(target-eye)")

    def test_radius_axis_and_spin(self):
        self.assertAlmostEqual(SAG*1000, .168655, places=6)
        for side in (-1, 1):
            ring = rib(side, 0)
            self.assertLess(max(abs(hypot(*p)-R) for p in ring), 1e-14)
            self.assertAlmostEqual(ring[N//4][0], side*R)
            # Label a single tread vertex. A silhouette cannot test spin sign.
            self.assertAlmostEqual(rib(side, pi/2)[0][0], R)
            self.assertAlmostEqual(rib(side, pi/2)[N//2][0], -R)
            flat = [(-.5, -R), (.5, -R)]
            self.assertAlmostEqual(visible_gap(flat, 0, side, 0), 0)
            self.assertAlmostEqual(visible_gap(flat, 0, side, pi/N), SAG)

    def test_arc_and_extension(self):
        self.assertEqual(len(ARC), 29)
        for deg in (-9, 9, 21, 78):
            angle = radians(deg)
            ramp = [(u, u*tan(angle)-R/cos(angle)) for u in (-.4, .4)]
            drop, hit = probe(ramp)
            self.assertIsNotNone(hit, f"missing hit on {deg} degree ramp")
            winner, u, v = hit
            self.assertIn(winner, {21: (18, 24), 78: (72,)}.get(deg, (deg,)))
            self.assertAlmostEqual(drop, R*(1-cos(radians(winner-deg)))/cos(angle))
            self.assertAlmostEqual(hypot(u, v+drop), R)
        for d in (.0899, .0901):
            drop, hit = probe([(-.5, -R-d), (.5, -R-d)])
            self.assertEqual(hit is None, d > TRAVEL)
            self.assertAlmostEqual(drop, min(d, TRAVEL))

    def test_section_diagonal(self):
        # 10% across and 90% forward, exactly on the shared triangle edge.
        curve = section((-1.28, 0, -1.975), 1)
        y = at(curve, -.005) + R
        self.assertAlmostEqual(y, .9*height(-.55, -.70) + .1*height(-.50, -.75))
        self.assertGreater(abs(y - height(-.545, -.705)), .0005)

    def test_front_on_wall(self):
        # Reuse sampled positions with zero rotation. Recompute each drop at
        # that frozen pose separately from the moving car's reported mean.
        for step, angle, expected in ((270, 0, (0, 0)), (280, -24, (-.031, -.117)),
                                      (285, -36, (-1.970, -1.204))):
            for side, radial_mm in zip((-1, 1), expected):
                with self.subTest(step=step, side=side):
                    curve = section(TRACE[step][:3], side)
                    drop, hit = probe(curve)
                    self.assertIsNotNone(hit, "missing support on the frozen surface")
                    deg, u, v = hit
                    self.assertEqual(deg, angle)
                    # Check the winning ray against the exact polygon, then
                    # check between rays. Negative clearance means overlap.
                    self.assertAlmostEqual(hypot(u, v+drop), R)
                    for phase in (0, pi/N, pi-radians(deg)):
                        inset = hypot(u, v+drop) - rib_radius(u, v+drop, phase)
                        self.assertTrue(-1e-12 <= inset <= SAG+1e-12)
                    measured = nearest(curve, drop)[0]*1000
                    self.assertAlmostEqual(measured, radial_mm, delta=.001)
                    gap = visible_gap(curve, drop, side, 0)
                    if step == 285:
                        self.assertLess(measured + 1000*SAG, 0)  # inside even the incircle
                        expected_up = -2.304 if side < 0 else -1.376
                        self.assertAlmostEqual(gap*1000, expected_up, delta=.001)
                    else:
                        self.assertLessEqual(abs(gap), .0002)

    def test_stopped_wheel_projection(self):
        # Wheel.png rim bounds (outer alloy lip, x=84 mm, r=205 mm).
        # Bound the bright lip in x=[636,963), y=[371,707), B>=G>=R>51.
        # Approximate pitch/roll registered to the capture, yaw relative to
        # lane assumed zero. The CSV alone cannot provide these angles.
        pose = (4.5, -.35)
        *position, drop, load = TRACE[920]
        self.assertEqual((drop, load), (TRAVEL, 0))
        lip = [pixel(*rotate(TRACK_HALF+.084, R-drop+.205*cos(tau*j/80),
                             AXLE+.205*sin(tau*j/80), *pose)) for j in range(80)]
        xs, ys = zip(*lip)
        for value, observed in zip((min(xs), max(xs), min(ys), max(ys)), (653, 948, 385, 681)):
            self.assertAlmostEqual(value, observed, delta=1.5)
        curve = section(position, 1, *pose)
        self.assertEqual(probe(curve), (TRAVEL, None))
        gap, u, v = nearest(curve, drop)
        self.assertAlmostEqual(gap*1000, 32.083, delta=.001)
        # Positive separation from the circumscribed circle bounds every spin.
        # Project the centre rib and the road at the same azimuth. Occlusion
        # means this separation need not appear as an empty band of pixels.
        def project(scale):
            return pixel(*rotate(TRACK_HALF, R-drop+scale*(v+drop), AXLE+scale*u, *pose))

        wall = project(1)
        self.assertLess(dist(wall, (987.61, 659.86)), .01)
        for offset, expected in ((0, 21.20), (pi/N, 21.31)):
            spin = atan2(u, v+drop) + offset
            radius = rib_radius(u, v+drop, spin)
            point = project(radius/(R+gap))
            self.assertAlmostEqual(dist(point, wall), expected, delta=.01)


if __name__ == "__main__":
    unittest.main()
