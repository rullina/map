"""Low, illustrative grass for the two Q16 branches of ГПКиО. No ground edits.

Use from tools/Park/trees.py. X east, Z south, metres. Geometry from the
project's 2026-12-26 extract © OpenStreetMap contributors, ODbL 1.0.
"""
import json

import numpy as np
import shapely as geo

# Preview choices in metres. The radius encloses the tips as well as the bases.
RADIUS = .080
PAVING = .36
GATE = 2.50
MERGE = 2.40
STEM = .65
SINK = .0004
MAX_TUFTS = 256


def _branches(g, survey):
    ways = {w["id"]: w for w in g.PLAN["Q16"]}
    common = 142907021
    north, = (w for w in g.PLAN["Q17"] if w["id"] == common)
    if ways[common]["xz"] != north["xz"]:
        raise ValueError("Q16/Q17 alley mismatch")
    for route, gate in zip(survey["approaches"], ("1583891180", "1585601520"), strict=True):
        # Stop at the confluence. The west branch uses 142907023 in reverse.
        coords, widths = [], set()
        for key, a, b in route[:-1]:
            step = 1 if b > a else -1
            piece = [ways[key]["xz"][i] for i in range(a, b + step, step)]
            if coords and coords[-1] != piece[0]:
                raise ValueError("Disconnected approach")
            coords.extend(piece[1:] if coords else piece)
            widths.add(ways[key]["width"])
        if (route[-1][0] != common or coords[-1] != north["xz"][0]
                or coords[1] != survey["gates"][gate]):
            raise ValueError("Check gate and junction")
        width, = widths
        yield geo.LineString(coords), width / 2, np.linalg.norm(np.subtract(coords[1], coords[0]))


def _turf(g):
    # Use positive terrain_grass faces from the shipped mesh as well as the plan.
    from District15.probe import load_part

    manifest = json.loads((g.TILES / "q16_override.json").read_bytes())
    cache = manifest["terrain"]
    module, = (m for m in manifest["modules"] if m["cache"] == cache)
    vertices, batches = load_part(g.TILES / cache)
    xz = vertices[:, [0, 2]].astype(float) + np.asarray(module["origin_world"])[[0, 2]]
    faces, = (ix for name, _, ix in batches if name == "terrain_grass")
    rendered = geo.coverage_union_all(geo.polygons(xz[faces]))
    planned = g.add_park(g.south(), "Q16")["terrain_grass"]
    plots = [geo.Polygon(w["xz"]) for w in g.PLAN["Q16"] if w["kind"] == "building"]
    return (rendered & planned & g.BOUNDS["Q16"]) - geo.union_all(plots)


def _candidates(branch, side, rng):
    line, half, gate = branch
    lo, hi = gate + GATE, line.length - MERGE
    # Irregular groups, with gaps. Thin and shorten the ends and the worn edge.
    count = 28
    centres = lo + (hi - lo) * (np.arange(count) + rng.random(count)) / count
    s = np.repeat(centres, 4) + rng.uniform(-.44, .44, 4 * count)
    edge = np.repeat(rng.uniform(.48, .81, count), 4) + rng.uniform(-.13, .13, len(s))

    def at(t):
        return geo.get_coordinates(geo.line_interpolate_point(line, t))

    d = at(s + .005) - at(s - .005)
    normal = d[:, ::-1] * [1, -1] / np.linalg.norm(d, axis=1, keepdims=True)
    xz = at(s) + side * normal * (half + edge[:, None])
    # At a right-angle bend an offset point can be closer to the next segment.
    pts = geo.points(xz)
    s = geo.line_locate_point(line, pts)
    edge = geo.distance(line, pts) - half
    end = np.clip(np.minimum(s - lo, hi - s) / 4.5, 0, 1)
    taper = end * end * (3 - 2 * end) * np.clip((edge - PAVING) / .29, 0, 1)
    keep = (end > 0) & (rng.random(len(s)) < .32 + .68 * taper)
    return xz[keep], taper[keep]


def _sites(g, confirmed):
    def read(name):
        return json.loads((g.HERE / name).read_bytes())
    survey, crowns = read("survey.json"), read("crowns.json")
    park = geo.Polygon(read("observations.json")["park_xz"])
    turf = _turf(g)
    east, west = (np.array(survey["gates"][k]) for k in ("1583891180", "1585601520"))
    inward = (east - west)[::-1] * [1, -1] / np.linalg.norm(east - west)
    rng = np.random.default_rng(34016)
    patches = [_candidates(line, side, rng) for line in _branches(g, survey) for side in (-1, 1)]
    xz, taper = (np.concatenate(part) for part in zip(*patches))
    pts = geo.points(xz)
    # The entire entrance, including apron, fence and benches, projects at most
    # 1.31 m inward on this base. Test the packed envelope again after any edit.
    ok = (xz - west) @ inward > GATE + RADIUS
    for mask, gap in ((park, GATE), (turf, PAVING)):
        ok &= geo.contains(mask, pts) & ~geo.dwithin(mask.boundary, pts, gap + RADIUS)
    for row in crowns["frontage"] + crowns["alley"]:
        # stemRadius, lean and a sway allowance cover the model's flared collar.
        guard = 2 * row[6] + np.hypot(*row[7:9]) + .12 + STEM + RADIUS
        ok &= np.linalg.norm(xz - row[1:3], axis=1) > guard

    # Apply spacing and the cap across both branches together.
    chosen = []
    for i in rng.permutation(np.flatnonzero(ok)):
        if not chosen or np.min(np.linalg.norm(xz[chosen] - xz[i], axis=1)) > .15:
            chosen.append(i)
            if len(chosen) == MAX_TUFTS:
                break
    # Refining evidence can only remove tufts. Keep every retained blade fixed.
    take = np.ones(len(chosen), dtype=bool)
    if confirmed is not None:
        take = geo.contains(confirmed, pts[chosen]) & ~geo.dwithin(
            confirmed.boundary, pts[chosen], RADIUS)
    return xz[chosen], taper[chosen], take


def grass_tufts(origin, layout, *, confirmed_turf=None, model_preview=False):
    """Return TVD1 vertices and local triangle indices for the Park shoots batch.

    Supply a reviewed Shapely Polygon/MultiPolygon in world XZ. Without it the
    default is empty. Explicit model_preview=True uses model turf only.
    All dimensions, colours and individual positions are illustrative.
    """
    empty = np.empty(0, layout), np.empty((0, 3), "<u4")
    if type(model_preview) is not bool or (model_preview and confirmed_turf is not None):
        raise ValueError("Select reviewed turf or model preview")
    if not model_preview:
        if confirmed_turf is None:
            return empty
        if not isinstance(confirmed_turf, (geo.Polygon, geo.MultiPolygon)) or not confirmed_turf.is_valid:
            raise ValueError("Expected valid world XZ turf polygons")
        if confirmed_turf.is_empty:
            return empty

    import ground as g

    centres, taper, take = _sites(g, confirmed_turf)
    n = len(centres)
    if not np.any(take):
        return empty
    rng = np.random.default_rng(34117)
    # Four splayed blades. Opposite winding and normals support the culled
    # untextured shoot material without changing its flags or adding a batch.
    a = rng.uniform(0, np.pi * 2, (n, 1)) + np.arange(4) * np.pi / 2
    a += rng.uniform(-.46, .46, (n, 4))
    ray = np.stack([np.cos(a), np.sin(a)], axis=2)
    h = (.04 + .07 * taper[:, None]) * rng.uniform(.60, 1, (n, 4))
    root = centres[:, None] + ray * rng.uniform(.003, .017, (n, 4, 1))
    across = ray[:, :, ::-1] * [1, -1] * rng.uniform(.004, .008, (n, 4, 1))
    tip = root + ray * (h * rng.uniform(.14, .51, (n, 4)))[:, :, None]
    xz = np.stack([root - across, root + across, tip], axis=2)
    if np.max(np.linalg.norm(xz - centres[:, None, None], axis=-1)) >= RADIUS:
        raise ValueError("Blade exceeds checked turf footprint")
    floor = np.array([g.height(x, z, "Q16") for x, z in xz.reshape(-1, 2)]).reshape(n, 4, 3)
    floor[:, :, :2] -= SINK
    floor[:, :, 2] += h
    v = np.zeros((n, 4, 3), dtype=layout)
    v["pos"] = np.stack([xz[..., 0], floor, xz[..., 1]], axis=-1) - origin
    p, q, r = np.moveaxis(v["pos"].astype(float), 2, 0)
    normal = np.cross(q - p, r - p)
    v["normal"] = (normal / np.linalg.norm(normal, axis=2, keepdims=True))[:, :, None]
    rgb = [126, 145, 76] + rng.uniform(0, 1, (n, 1, 1)) * [30, 7, 4]
    rgb = rgb * rng.uniform(.84, 1.06, (n, 4, 1))
    # Rotate the tint with blade direction and world tip XZ (3 and 5 rad/m).
    # The red and green shifts largely cancel in brightness. Keep bases fixed.
    phase = a + 3 * tip[..., 0] + 5 * tip[..., 1]
    warm = np.sin(phase)
    tint = np.stack([4 * warm, -warm, 2 * np.cos(phase)], axis=-1)
    v["color"][:, :, :2, :3] = .56 * rgb[:, :, None]
    v["color"][:, :, 2, :3] = rgb + tint
    v["color"][..., 3] = 255
    back = v[:, :, ::-1].copy()
    back["normal"] *= -1
    both = np.concatenate([v, back], axis=2)[take].ravel()
    return both, np.arange(len(both), dtype="<u4").reshape(-1, 3)
