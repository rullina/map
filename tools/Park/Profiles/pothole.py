"""Build a synthetic local patch with one indexed surface for display and collision."""
import argparse
import json
from math import hypot, isfinite
from pathlib import Path


def number(value):
    if type(value) not in (float, int):
        raise ValueError("Expected a finite number")
    try:
        value = float(value)
    except OverflowError as exc:
        raise ValueError("Number exceeds float range") from exc
    if not isfinite(value):
        raise ValueError("Expected a finite number")
    return value or 0.0


def pair(value):
    if not isinstance(value, list) or len(value) != 2:
        raise ValueError("Expected a numeric pair")
    return tuple(map(number, value))


def fields(obj, names):
    if not isinstance(obj, dict) or set(obj) != set(names.split()):
        raise ValueError(f"Expected exactly these keys: {names}")


def cross(a, b, c):
    """Signed double area in XZ. Negative means an upward XYZ triangle."""
    return (b[0]-a[0])*(c[1]-a[1]) - (b[1]-a[1])*(c[0]-a[0])


def rings(outline, width, length, bottom, eps):
    if not isinstance(outline, list) or len(outline) < 3:
        raise ValueError("Expected at least three rim points")
    rays = []
    for row in outline:
        fields(row, "uv lip_inset_m lip_fraction floor_radius_m floor_fraction")
        u, v = pair(row["uv"])
        rays.append(((u*width/2, v*length/2), row))
    for axis, extent in enumerate((width, length)):
        values = [p[axis] for p, _ in rays]
        if (min(values), max(values)) != (-extent/2, extent/2):
            raise ValueError("Outline must span [-1,1] on both axes")

    # Keep the supplied adjacency. Canonicalize only winding and first vertex.
    if cross(bottom, rays[0][0], rays[1][0]) > 0:
        rays.reverse()
    first = min(range(len(rays)), key=lambda i: rays[i][0])
    rays = rays[first:] + rays[:first]
    turns = 0
    for i, (p, _) in enumerate(rays):
        prev, before = rays[i-1][0], rays[i-2][0]
        if abs(cross(before, prev, p)) <= eps:
            raise ValueError("Repeated or collinear rim points")
        if cross(bottom, prev, p) >= -eps:
            raise ValueError("Bottom must be strictly inside every directed rim half-plane")
        # Each wedge turns clockwise by < pi. Exactly one circuit excludes
        # multiply wound stars, repeated rays and non-adjacent intersections.
        turns += prev[1] > bottom[1] >= p[1]
    if turns != 1:
        raise ValueError("Rim must wind around the bottom exactly once")

    seam, lip, floor = [], [], []
    bx, bz = bottom
    for (x, z), row in rays:
        dx, dz = x-bx, z-bz
        radius = hypot(dx, dz)
        inset, inner = number(row["lip_inset_m"]), number(row["floor_radius_m"])
        shallow, deep = number(row["lip_fraction"]), number(row["floor_fraction"])
        if not (0 < inner < radius-inset < radius and 0 < shallow < deep <= 1):
            raise ValueError("Require nested seam, lip and floor with increasing drop")
        seam.append((x, z, 0.0))
        lip.append((x-dx*(inset/radius), z-dz*(inset/radius), shallow))
        floor.append((bx+dx*(inner/radius), bz+dz*(inner/radius), deep))
    return seam, lip, floor


def sample(mesh, xz_m):
    """Find vertical drop on the actual indexed surface, including shared edges."""
    p = pair(xz_m)
    gx, gz = mesh["grade_xz"]
    ids = mesh["indices"]
    for offset in range(0, len(ids), 3):
        vertices = [mesh["vertices"][i] for i in ids[offset:offset+3]]
        a, b, c = [v[::2] for v in vertices]
        area = cross(a, b, c)
        weights = [cross(b, c, p)/area, cross(c, a, p)/area, cross(a, b, p)/area]
        if not all(-1e-12 <= w <= 1+1e-12 for w in weights):
            continue
        weights = [0.0 if abs(w) < 1e-12 else w for w in weights]
        # Grade is affine. Interpolate drops to keep a flat control exactly zero.
        drops = [gx*x + gz*z - y for x, y, z in vertices]
        depth = sum(w*d for w, d in zip(weights, drops)) / sum(weights)
        return dict(xz_m=list(p), triangle=offset//3, depth_m=depth)
    raise ValueError(f"Station outside patch: {p}")


def build(spec, *, depth_m):
    fields(spec, "width_m length_m grade_xz bottom_xz_m outline stations_xz_m")
    width, length, depth = map(number, (spec["width_m"], spec["length_m"], depth_m))
    gx, gz = pair(spec["grade_xz"])
    bottom = pair(spec["bottom_xz_m"])
    eps = max(width, length)*max(width, length)*1e-12
    if min(width, length) <= 0 or depth < 0 or eps == 0 or not isfinite(eps):
        raise ValueError("Use positive finite spans and nonnegative depth in metres")
    if abs(bottom[0]) >= width/2 or abs(bottom[1]) >= length/2:
        raise ValueError("Bottom outside outline bounds")
    stations = spec["stations_xz_m"]
    if not isinstance(stations, list) or not stations:
        raise ValueError("Supply at least one station")
    seam, lip, floor = rings(spec["outline"], width, length, bottom, eps)
    vertices, indices = [], []
    for x, z, fraction in seam + lip + floor + [(*bottom, 1.0)]:
        grade = gx*x + gz*z
        y = grade - depth*fraction
        if not isfinite(y) or (depth > 0 and fraction > 0 and y >= grade):
            raise ValueError("Cannot represent the requested drop at this grade")
        vertices.append([x, y, z])

    n = len(seam)
    for start in (0, n):
        for i in range(n):
            a, b = start+i, start+(i+1) % n
            indices.extend((a, b, b+n, a, b+n, a+n))
    for i in range(n):
        indices.extend((2*n+i, 2*n+(i+1) % n, 3*n))
    for i in range(0, len(indices), 3):
        area = cross(*(vertices[j][::2] for j in indices[i:i+3]))
        if not isfinite(area) or area >= -eps:
            raise ValueError("Degenerate or inverted triangle")

    mesh = dict(mode="synthetic_only", observed_depth_m=None,
                coordinates="local XYZ metres, Y up", uses=["surface", "collision"],
                width_m=width, length_m=length, depth_m=depth, grade_xz=[gx, gz],
                seam=list(range(n)), lip=list(range(n, 2*n)),
                floor=list(range(2*n, 3*n)), bottom=3*n,
                vertices=vertices, indices=indices)
    mesh["stations"] = [sample(mesh, p) for p in stations]
    return mesh


def encode(mesh):
    return (json.dumps(mesh, sort_keys=True, separators=(",", ":"), allow_nan=False)+"\n").encode("utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("spec", type=Path)
    parser.add_argument("--depth-m", type=float, required=True, help="Synthetic drop in metres, 0 for control")
    parser.add_argument("--out", type=Path, required=True, help="New JSON file")
    args = parser.parse_args()
    try:
        spec = json.loads(args.spec.read_text(encoding="utf-8"))
        data = encode(build(spec, depth_m=args.depth_m))
        with args.out.open("xb") as stream:
            stream.write(data)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
