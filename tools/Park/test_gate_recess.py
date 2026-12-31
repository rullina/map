"""Read-only Q16 pedestrian clearance in the TVD1 visual mesh. World metres."""
import hashlib
import json
import struct
from unittest.mock import patch

import numpy as np
import shapely as geo

import check_routes as routes
import entrance as e
from entrance import require


RADIUS = .32  # TavdaWalk.cs, full horizontal radius even at the capsule ends
LIMIT = 1.20  # entrance.check_clearance reserves this much around each axis
WAYS = {"west": (145117955, "1585601520"), "east": (129401812, "1583891180")}
# Probe the foot plate, ankle collar, picket tops and upper shoulder separately.
# Also test the continuous height range reserved by entrance.check_clearance.
LEVELS = {"foot": (.05, .05), "ankle": (.22, .22), "shoulder": (1.35, 1.35),
          "upper": (1.48, 1.48), "all": (0., 2.30)}


def packed_gate():
    doc = json.loads((e.DATA / (e.NAME+".json")).read_bytes())
    raw = (e.DATA / (e.NAME+".bytes")).read_bytes()
    require(doc["file"] == e.NAME+".bytes" and hashlib.sha256(raw).hexdigest() == doc["sha256"]
            and np.array_equal(doc["origin"], e.ORIGIN), "Wrong entrance buffer or origin")
    sizes = np.array([m["indices"] for m in doc["materials"]])
    n = doc["vertices"]
    require(len(sizes) == 5 and np.all(sizes > 0)
            and struct.unpack_from("<4sIII", raw) == (b"TVD1", n, 3*doc["triangles"], 5)
            and sizes.sum() == 3*doc["triangles"] and not (sizes % 3).any(), "TVD1 header")
    vertices = np.frombuffer(raw, e.LAYOUT, n, 16)
    indices = np.frombuffer(raw, "<u4", offset=16+vertices.nbytes)
    require(len(indices) == sizes.sum() and indices.max() < n, "TVD1 indices")
    batches = np.split(indices.reshape(-1, 3), sizes.cumsum()[:-1]//3)
    pos = vertices["pos"]

    # entrance() precedes verge(), sign and benches. Recover component identity
    # from this stage only. Never select the Galvanized rail batch by proximity.
    gate, lamps = e.Mesh(), set()
    lantern = e.lantern

    def mark(mesh, p, *, gate=False):
        first = len(mesh.bars)
        lantern(mesh, p, gate=gate)
        lamps.update(range(first, len(mesh.bars)))

    with patch.object(e, "lantern", mark):
        e.entrance(gate)
    e.check_clearance(gate)
    gate.boxes()
    source = np.concatenate(gate.parts)["pos"]

    def prefix(material, expected):
        actual = batches[material][:len(expected)]
        require(doc["materials"][material]["name"] == e.MATERIALS[material]["name"]
                and np.array_equal(pos[actual], source[expected]), "Gate packing order changed")
        return actual

    # Mesh.boxes appends one batch per material. The TRIM boxes here are
    # the six lantern lenses above 3.5 m. All preceding TRIM faces are loops.
    boxes = prefix(e.IRON, gate.groups[e.IRON][-1]).reshape(-1, 12, 3)
    loops = prefix(e.TRIM, np.concatenate(gate.groups[e.TRIM][:-1]))
    bars = [(i in lamps, bar[2]) for i, bar in enumerate(gate.bars) if bar[6] == e.IRON]
    lamp = np.array([flag for flag, _ in bars])
    require(len(boxes) == len(bars) == 1806 and lamp.sum() == 6*14 and len(loops) == 92960,
            "Review gate, lamp and rosette inventory")
    groups = {"lamp": boxes[lamp].reshape(-1, 3),
              "grille": np.vstack([boxes[~lamp].reshape(-1, 3), loops])}
    pickets = boxes[[width == .021 for _, width in bars]]
    return pos, groups, pickets


def approaches():
    """Split both legs of each way at the serialized walk floor diagonals."""
    floor = routes.walk_mesh()
    gates = json.loads((e.HERE / "survey.json").read_bytes())["gates"]
    paths = {}
    for side, (way, node) in WAYS.items():
        line, = (w["xz"] for w in e.PLAN["Q16"] if w["id"] == way)
        require(len(line) == 3 and line[1] == gates[node], "Gate route changed")
        segments = []
        line = np.asarray(line)
        for a, b in zip(line, line[1:]):
            end = 0.
            for span in sorted(routes.intervals(floor, a, b)):
                lo, hi = span[:2]
                require(abs(lo-end) < 1e-9 and hi >= lo, "Gap or overlap in walk floor")
                segments.append([np.insert(a+t*(b-a), 1, routes.height(span, t))
                                 for t in (lo, hi)])
                end = hi
            require(abs(end-1) < 1e-9, "Incomplete walk floor")
        paths[side] = np.array(segments)
    return paths


# A triangle minus a walk segment is the convex hull of its six offsets.
# Its nine edges suffice to clip it to a height interval above the moving foot.
EDGE_A = np.array([0, 1, 2, 3, 4, 5, 0, 1, 2])
EDGE_B = np.array([1, 2, 0, 4, 5, 3, 3, 4, 5])


def clearance(tri, path, low, high):
    """Minimum horizontal offset at matching heights, including exact contacts."""
    best = np.inf
    for p, q in path:
        v = np.concatenate([tri-p, tri-q], axis=1)
        y = v[:, :, 1]
        v = v[(y.min(1) <= high) & (y.max(1) >= low)]
        if not len(v):
            continue
        y = v[:, :, 1]
        rows, k = np.where((y >= low) & (y <= high))
        owners, points = [rows], [v[rows, k, ::2]]
        for h in sorted({low, high}):
            rows, k = np.where((y[:, EDGE_A]-h)*(y[:, EDGE_B]-h) < 0)
            a, b = v[rows, EDGE_A[k]], v[rows, EDGE_B[k]]
            t = (h-a[:, 1])/(b[:, 1]-a[:, 1])
            owners.append(rows)
            points.append(a[:, ::2]+t[:, None]*(b-a)[:, ::2])
        # One hull per face preserves openings between bars and inside loops.
        ids = np.concatenate(owners)
        order = ids.argsort()
        cuts = geo.multipoints(np.concatenate(points)[order], indices=ids[order])
        distance = geo.distance(geo.Point(0, 0), geo.convex_hull(cuts))
        require(len(distance) == len(v) and np.isfinite(distance).all(), "Invalid section")
        best = min(best, distance.min())
    return best


def measure(pos, groups, paths):
    xyz = pos.astype(float)+e.ORIGIN
    result = {}
    reach = 4.  # Broad phase only. Every reported minimum must be strictly closer.
    for part, faces in groups.items():
        tri = xyz[faces]
        lower, upper = tri.min(1)[:, ::2], tri.max(1)[:, ::2]
        for side, path in paths.items():
            lo, hi = path.min((0, 1))[::2]-reach, path.max((0, 1))[::2]+reach
            near = tri[((lower <= hi) & (upper >= lo)).all(1)]
            for level, band in LEVELS.items():
                d = clearance(near, path, *band)
                require(d < reach, f"Missing nearby {side} {level} {part}")
                result[side, level, part] = d
    return result


def obstructions(table):
    return {key: d for key, d in table.items() if d <= LIMIT}


def test_gate_recess():
    pos, groups, pickets = packed_gate()
    paths = approaches()
    baseline = measure(pos, groups, paths)
    print(f"Q16 TVD1 distances in m, walk radius {RADIUS:.2f}, required axis clearance > {LIMIT:.2f}")
    print("way        side level     height      lamp   grille     axis  -radius   -limit")
    for side, (way, _) in WAYS.items():
        for level, (lo, hi) in LEVELS.items():
            lamp, grille = (baseline[side, level, part] for part in ("lamp", "grille"))
            d = min(lamp, grille)
            h = f"{lo:.2f}" if lo == hi else f"{lo:.1f}-{hi:.1f}"
            print(f"{way}  {side} {level:8} {h:>7}  {lamp:8.5f} {grille:8.5f} "
                  f"{d:8.5f} {d-RADIUS:8.5f} {d-LIMIT:8.5f}")
    blocked = obstructions(baseline)
    require(not blocked, f"Gate obstructions: {blocked}")
    for side in WAYS:
        # The projecting foot plate and collar must both register ahead of the shaft.
        foot, collar, shaft = (baseline[side, h, "lamp"] for h in ("foot", "ankle", "upper"))
        require(foot < collar < shaft, f"Missing lamp projection on the {side}")

    # Lean one 21 mm western picket in a private float32 copy. Its axis still
    # clears the reserve, but the inward face must fail at shoulder height.
    centres = pos[pickets].astype(float).mean((1, 2))[:, ::2]+e.ORIGIN[::2]
    picket = pickets[np.linalg.norm(centres-e.WEST, axis=1).argmin()]
    ids = np.unique(picket)
    y = pos[ids, 1]
    foot, tip = ids[y == y.min()], ids[y == y.max()]
    require(len(ids) == 24 and len(foot) == len(tip) == 12, "Picket topology")
    changed = pos.copy()
    changed[tip] += .384*e.ARM
    axis = geo.LineString([changed[k].astype(float).mean(0)[::2]+e.ORIGIN[::2]
                           for k in (foot, tip)])
    control = axis.distance(geo.multilinestrings(paths["west"][:, :, ::2]))
    require(control > LIMIT, "Centreline alone must miss this intrusion")
    bad = measure(changed, groups, paths)
    blocked = obstructions(bad)
    require(blocked.keys() == {("west", level, "grille") for level in ("shoulder", "all")},
            f"Unexpected intrusion: {blocked}")
    require(all(bad[k] == d for k, d in baseline.items() if k[0] == "east" or k[2] == "lamp"),
            "Unrelated clearance changed")
    face = clearance(changed[picket].astype(float)+e.ORIGIN, paths["west"], *LEVELS["shoulder"])
    require(face == bad["west", "shoulder", "grille"], "Wrong limiting picket")
    print(f"PASS west picket {ids[0]}..{ids[-1]} rejected, axis {control:.6f}, "
          f"face at 1.35 m {face:.6f} ({1000*(LIMIT-face):.3f} mm inside reserve), "
          f"full sweep {bad['west', 'all', 'grille']:.6f}")


if __name__ == "__main__":
    test_gate_recess()
