"""Offline Q17 transects in Unity metres. Render and shared district floor sampled separately."""
from hashlib import sha256
import json
from math import ceil, dist, isfinite, sqrt
import runpy
import struct

REV = "f82f279250760f64dd713158a900c1958e6d199e"
TILES = "Assets/StreamingAssets/quarters/"
PINS = {
    "tools/Park/observations.json": "c4dcf3d69479fa0fb84f40bae08d461279f41f0b0dbdb202d7b6250c9f24fde5",
    "tools/Park/check_routes.py": "29ff48d0548f3ba8393a2ea88fa66b441521abb731f3782d899514eb39401ae3",
    TILES+"q17_override.json": "63b631418e24e43631412dcc691a1ac16d1957650c90ad0d53c94f129caad1e9",
    TILES+"q17_ground.bytes": "42228f64e0007465cc8c0faaa718775d8f297b1f6e4de700af79bfa4309635b8",
    TILES+"district.json": "053f455f56633e875db79be2968176c9f232762c476f65a33e114475b4d38bcd",
}
RINGS = ("west_outer", "west_inner")
EDGE_EPS = 1e-5  # Q01M float32 edge rounding. Preserve raw knots and heights.


def geometry(obs):
    """Pair opposite edge vertices in each observed ring, then average both strips."""
    rings = {s["id"]: s["xz"] for s in obs["surfaces"]}
    edges = []
    for name in RINGS:
        poly = rings[name]
        if len(poly) != 24:
            raise ValueError("Review edge order")
        edges.extend((poly[:11:-1], poly[:12]))
    axis = [tuple(sum(v)/4 for v in zip(*p)) for p in zip(*edges)]
    return axis, edges


def cut(axis, edges, station):
    for a, b in zip(axis, axis[1:]):
        length = dist(a, b)
        if station <= length:
            break
        station -= length
    else:
        raise ValueError("Station beyond axis")
    if station < 0:
        raise ValueError("Station before axis")
    u, v = (b[0]-a[0])/length, (b[1]-a[1])/length
    origin = a[0]+station*u, a[1]+station*v

    def project(p):
        x, z = p[0]-origin[0], p[1]-origin[1]
        return x*u + z*v, x*v - z*u

    bounds = []
    for edge in edges:
        pts = list(map(project, edge))
        hits = [p - s*(q-p)/(t-s) for (s,p),(t,q) in zip(pts,pts[1:]) if s <= 0 < t or t <= 0 < s]
        if len(hits) != 1:
            raise ValueError("Incomplete or ambiguous strip crossing")
        bounds.append(hits[0])
    if any(a >= b for a,b in zip(bounds,bounds[1:])):
        raise ValueError("Strips overlap")
    return origin, (v, -u), bounds


def meshes(files, root):
    """Reuse the pinned map reader and barycentric interval clipper, preserving groups."""
    park = runpy.run_path(str(root/"tools/Park/check_routes.py"))
    walk = park["walk_mesh"]()
    faces = park["render_mesh"]("Q17")
    blob = files[TILES+"q17_ground.bytes"]
    _, _, count, groups = struct.unpack_from("<4siii", blob)
    offset, start, visible = 16 + 24*count, 0, {}
    for _ in range(groups):
        n = blob[offset]
        name = blob[offset+1:offset+1+n].decode("ascii")
        offset += n+4
        size, = struct.unpack_from("<i", blob, offset)
        visible[name] = faces[start:start+size//3]
        start += size//3
        offset += 4 + 4*size
    if sum(map(len, visible.values())) != len(faces) or offset != len(blob):
        raise ValueError("Q01M material layout changed")
    for path, digest in park["SOURCES"]:
        if digest != PINS[path.as_posix()]:
            raise ValueError("Source changed during sampling")
    return park["intervals"], visible, walk


def sample(mesh, origin, normal, bounds, station):
    clip, visible, walk = mesh
    def xz(d):
        return tuple(a+d*b for a,b in zip(origin, normal))

    a, b, c, d = bounds
    start, stop = a-.60, d+.60
    width = stop-start
    p, q = xz(start), xz(stop)
    render = [(*span, key) for key, faces in visible.items() for span in clip(faces, p, q)]
    floor = clip(walk, p, q)
    mid = [(a+b)/2, (b+c)/2, (c+d)/2]
    knots = sorted({start, stop, *bounds, *mid, *(start+t*width for s in render+floor for t in s[:2])})
    profile, centres = [], []
    bands = [set(), set(), set()]
    for lo, hi in zip(knots, knots[1:]):
        if hi-lo < 1e-8:
            continue
        t = ((lo+hi)/2-start)/width
        r, = [s for s in render if s[0] <= t <= s[1]]
        w, = [s for s in floor if s[0] <= t <= s[1]]
        for keys, left, right in zip(bands, bounds, bounds[1:]):
            if hi > left+EDGE_EPS and lo < right-EDGE_EPS:
                keys.add(r[-1])
        def row(x):
            f = (x-start)/width
            return [x, r[2]+r[3]*f, w[2]+w[3]*f]
        profile.append([*row(lo), r[-1]])
        for x in mid:
            if abs(lo-x) < 1e-8:
                centres.append([*xz(x), *row(x)[1:], r[-1]])
    profile.append([*row(stop), None])
    if len(centres) != 3:
        raise ValueError("Missing centre")
    grass = bands[1] == {"terrain_grass"}
    eligible = grass and bands[0] == bands[2] == {"unpaved_estimate"}
    return dict(station_m=station, origin_xz=origin, normal_xz=normal, edges_m=bounds, centres=centres,
                materials_by_band=list(map(sorted,bands)), grass_between=grass, trial_eligible=eligible, profile=profile)


def baseline(root):
    files = {name: (root/name).read_bytes() for name in PINS}
    for name, data in files.items():
        # The two tools/ inputs lack an eol attribute. Their reference hashes use CRLF.
        if name.startswith("tools/"):
            data = data.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
        if sha256(data).hexdigest() != PINS[name]:
            raise ValueError("Unverified input "+name)
    obs = json.loads(files["tools/Park/observations.json"])
    terrain = meshes(files, root)
    axis, edges = geometry(obs)
    length = sum(dist(p,q) for p,q in zip(axis,axis[1:]))
    sections = [sample(terrain, *cut(axis, edges, s), s) for s in range(1, ceil(length-1))]
    gap = max(abs(v-w) for s in sections for x,v,w,_ in s["profile"])
    if gap > .001:
        raise ValueError("Render/walk discrepancy exceeds 1 mm")
    return dict(revision=REV, sha256=PINS, cell="Q17", observation_date=obs["date"],
                source="docs/Park/README.md", attribution="docs/District15/Sources/Q17/TERRAIN_ATTRIBUTION.md",
                observed_rings=RINGS, observed_depth_m=None, surveyed_wheel_spacing_m=None,
                coordinates="Unity world metres. Y up. Southbound chainage on inferred mean axis. Offset toward west_inner.",
                axis_xz=axis, axis_length_m=length, sample_step_m=1,
                visible="q17_ground.bytes", collision="district.json / walk_triangles",
                centre_order=["west_outer","between","west_inner"], centre_columns=["x","z","visible_y","collision_y","material"],
                profile_columns=["offset_m","visible_y","collision_y","material_to_next"],
                max_abs_visible_collision_m=gap, edge_tolerance_m=EDGE_EPS,
                grass_sections=sum(s["grass_between"] for s in sections),
                eligible_sections=sum(s["trial_eligible"] for s in sections), sections=sections)


def depression(x, edges, *, depth_m):
    """C1 depression, confined to each strip, zero at each edge and on the median."""
    if not isfinite(depth_m) or depth_m < 0:
        raise ValueError("Expected finite nonnegative scenario depth")
    for left, right in zip(edges[::2], edges[1::2]):
        if left < x < right:
            u = (2*x-left-right)/(right-left)
            return depth_m*(1-u*u)**2
    return 0.


def heights(section, x, *, depth_m):
    if depth_m and not section["trial_eligible"]:
        raise ValueError("Observed bands interrupted by other materials")
    rows = section["profile"]
    for (a,v,w,_), (b,p,q,_) in zip(rows,rows[1:]):
        if a <= x <= b:
            t = (x-a)/(b-a)
            drop = depression(x, section["edges_m"], depth_m=depth_m)
            return v+(p-v)*t-drop, w+(q-w)*t-drop
    raise ValueError("Outside measured transect")


def wheel(section, side, *, depth_m, width_m):
    """Rigid flat tread centred on one strip. A local transverse contact test only."""
    a, b = section["edges_m"][2*side:2*side+2]
    if not 0 < width_m <= (b-a)/sqrt(3):
        raise ValueError("Tread outside convex centre of the trial curve")
    x = (a+b)/2
    lo, hi = x-width_m/2, x+width_m/2
    # Convex between terrain knots inside |u| <= 1/sqrt(3). Maxima lie at endpoints.
    offsets = [lo, hi, *(r[0] for r in section["profile"] if lo < r[0] < hi)]
    contact_y, contact_x = max((heights(section,t,depth_m=depth_m)[1],t) for t in offsets)
    return dict(axis_offset_m=x, contact_offset_m=contact_x, contact_y_m=contact_y)
