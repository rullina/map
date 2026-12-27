"""Read-only offline replay on TVD1 files baked by check.py. Standard output is JSON."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys
import numpy as np
import shapely as sh
from shapely.affinity import translate

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("base", type=Path)
parser.add_argument("pack", type=Path)
parser.add_argument("stage", type=Path, help="directory containing the check.py Details bake")
parser.add_argument("team", type=Path, help="Q19 handoff root")
parser.add_argument("--compare", action="store_true")
args = parser.parse_args()
if not __debug__:
    raise ValueError("Assertions required")
sys.path.insert(0, str(args.base/"tools/District15"))
from geometry import GLB, LAYOUT
from common import sha, read
from probe import load_part

docs = args.team/"deliver/docs/District19/Q19"
data = read(docs/"findings.json")
q = args.base/"Assets/StreamingAssets/quarters"
pack = args.pack
item, = read(pack/"placement.json")["objects"]
origin = np.array(item["world_xyz"])
rotation = np.array(read(pack/"layout.json")["rotation"])
assert item["world_xyz"] == data["world_xyz"]
assert sha(q/"q19_ground.bytes") == data["inputs_sha256"]["base/Assets/StreamingAssets/quarters/q19_ground.bytes"]


def payload(role):
    f = args.stage/"Details"/(Path(item[role]).stem+".bytes")
    assert sha(f) == data[role]["tvd1"]
    blob = f.read_bytes()
    _, n, ni, _ = struct.unpack_from("<4sIII", blob)
    v = np.frombuffer(blob, LAYOUT, n, 16)["pos"].astype(float)
    faces = np.frombuffer(blob, "<u4", ni, 16+36*n).reshape(-1, 3)
    return v, faces


def bounds(points, view, overhead):
    eye = np.array(view["camera"], dtype=float)
    d = np.array(view["target"])-eye
    d /= np.linalg.norm(d)
    if overhead:
        assert np.array_equal(d, [0, 0, -1])
        xy = (points-eye)[:, :2]*(960/59)
    else:
        right = np.cross(d, [0, 0, 1])
        right /= np.linalg.norm(right)
        rays = (points-eye)@np.array([right, np.cross(right, d), d]).T
        assert rays[:, 2].min() > 0
        xy = rays[:, :2]/rays[:, 2:]*(960*view["lens"]/36)
    pix = xy*[1, -1]+[480, 300]
    return [pix.min(0), pix.max(0)]


v, idx = payload("glb")
c, ci = payload("collision")
raw = GLB(pack/item["glb"]).j
nodes = [raw["nodes"][k] for k in raw["scenes"][raw.get("scene", 0)]["nodes"]]
n = sum(raw["accessors"][pr["attributes"]["POSITION"]]["count"]
        for node in nodes[:next(i for i, node in enumerate(nodes) if node["name"] == "G01 mixed strip")]
        for pr in raw["meshes"][node["mesh"]]["primitives"])
assert n == 137957
blender = v[:, [0, 2, 1]]*[1, -1, 1]
frames = {}
for label, path in (("archived", pack), ("corrected", args.team/"asset")):
    views = read(path/"views.json")
    frames[label] = {}
    for key in ("overhead", "garden"):
        house = bounds(blender[:n], views[key], key == "overhead")
        strip = bounds(blender[n:], views[key], key == "overhead")
        assert (house[0] > 0).all() and (house[1] < [960, 600]).all()
        if key == "overhead" and label == "corrected":
            assert (strip[0] > 0).all() and (strip[1] < [960, 600]).all()
        else:
            assert strip[1][1] > 600
        frames[label][key] = dict(house_px=house, cover_px=strip)

# The owner center is a credible but invalid substitute for the authored origin.
ground, groups = load_part(q/"q19_ground.bytes")
ground = ground[:, :3]+data["terrain"]["origin"]
road = sh.union_all([sh.union_all(sh.polygons(ground[f][:, :, [0, 2]]))
                     for name, _, f in groups if name not in ("terrain_grass", "road_shoulder")])
shoulder = sh.union_all(sh.polygons(ground[next(f for name, _, f in groups if name == "road_shoulder")][:, :, [0, 2]]))
solid = sh.union_all(sh.convex_hull(sh.polygons(c[ci][:, :, [0, 2]]+origin[[0, 2]])))
wrong = np.array(data["owner_center_xz"])
shift = wrong-origin[[0, 2]]
mistake = translate(solid, *shift)
wrong_shoulder = mistake.intersection(shoulder)
failure = dict(actual_collider_shoulder_gap_m=solid.distance(shoulder),
               wrong_collider_shoulder_overlap_m2=wrong_shoulder.area,
               shoulder_witness_xz=list(wrong_shoulder.representative_point().coords[0]),
               rejected_origin_xz=wrong, delta_xz=shift, displacement_m=np.linalg.norm(shift),
               actual_collider_gap_m=solid.distance(road), wrong_collider_gap_m=mistake.distance(road),
               wrong_collider_road_overlap_m2=mistake.intersection(road).area)
# A collider-only overlap test misses this error. Measure the visible projection separately.
wrong_faces = sh.convex_hull(sh.polygons(v[idx][:, :, [0, 2]]+wrong))
hits = sh.STRtree(wrong_faces).query(road, predicate="intersects")
failure["wrong_visual_road_overlap_m2"] = sh.union_all(wrong_faces[hits]).intersection(road).area
failure["wrong_visual_faces_touching_road"] = len(hits)
assert failure["actual_collider_shoulder_gap_m"] > .51 and wrong_shoulder.area > 3.75
assert failure["actual_collider_gap_m"] > .59 and 0 < failure["wrong_collider_gap_m"] < .08
assert failure["wrong_collider_road_overlap_m2"] == 0 and failure["wrong_visual_road_overlap_m2"] > 2
assert data["glb"]["gaps"]["road"]["m"] > .12

# Cast from the central gap across the recessed court. Keep only front-facing triangles.
a, b, e = c[ci].transpose(1, 0, 2)
norm = np.cross(b-a, e-a)
def cast(x, y, h, dx, dy):
    start = np.array([*([x, y]@rotation), h])[[0, 2, 1]]
    direction = np.array([*([dx, dy]@rotation), 0])[[0, 2, 1]]
    denom = norm@direction
    t = np.divide(((a-start)*norm).sum(1), denom, out=np.zeros(len(a)), where=denom < -1e-10)
    points = start + t[:, None]*direction
    ok = t > 0
    for u, w in ((a, b), (b, e), (e, a)):
        ok &= (np.cross(w-u, points-u)*norm).sum(1) >= -1e-10
    i = np.flatnonzero(ok)[np.argmin(t[ok])]
    return dict(world_start=origin+start, direction=direction, distance_m=t[i],
                hit_xyz=origin+points[i], face=int(i))


wall = cast(0, 6.6, 1.25, 0, -1)
sides = [cast(0, 5.5, .12, sign, 0) for sign in (-1, 1)]
assert abs(wall["distance_m"]-2.5) < 1e-5
assert all(abs(r["distance_m"]-1.256) < 1e-5 for r in sides)
# Adjacent quarter caches and optional parcel bounds. All are disjoint even in plan.
extent = sh.box(*np.minimum(v.min(0), c.min(0))[[0, 2]], *np.maximum(v.max(0), c.max(0))[[0, 2]])
extent = translate(extent, *origin[[0, 2]])
gaps = {}
caches = {}
for cell in ("q05", "q06", "q07", "q18", "q20"):
    other = read(q/(cell+"_override.json"))
    for module in other["modules"]:
        path = q/module["cache"]
        if path.name == other["terrain"]:
            continue
        caches[path.name] = sha(path)
        verts, _ = load_part(path)
        xz = (verts[:, :3]+module["origin_world"])[:, [0, 2]]
        gaps[path.name] = extent.distance(sh.box(*xz.min(0), *xz.max(0)))
for parcel in read(q.parent/"Details/parcels.json")["objects"]:
    for key in ("glb", "collision"):
        mesh = parcel[key]
        lo, hi = (np.array([mesh["low"], mesh["high"]])+parcel["world_xyz"])[:, [0, 2]]
        gaps[mesh["file"]] = extent.distance(sh.box(*lo, *hi))
assert len(gaps) == 23 and min(gaps.values()) > 0
ring = read(pack/"layout.json")
outline = sh.Polygon(ring["source_world"])
walls = sh.Polygon(np.array(ring["walls"])@rotation+origin[[0, 2]])
result = dict(module_gaps_m=gaps, cache_sha256=caches, wall_outside_osm_m2=walls.difference(outline).area,
              id=item["id"], status="hold", preview_projection_only=frames,
              rejected_center_substitution=failure, court_wall=wall, stair_sides=sides,
              findings_sha256=sha(docs/"findings.json"), views_sha256=sha(args.team/"asset/views.json"))
out = json.dumps(result, sort_keys=True, allow_nan=False, default=lambda x: x.tolist())
if args.compare:
    assert (docs/"replay.json").read_text().strip() == out
    print("PASS camera framing, rejected origin, wall and stair rays")
else:
    print(out)
