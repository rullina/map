"""Offline replay for Q17. Run with -B and a writable scratch directory outside Base."""
import csv
import hashlib
import json
import math
from pathlib import Path
import struct
import sys
from tempfile import TemporaryDirectory

import numpy as np
import shapely as sh

base, pack, survey, scratch = (Path(arg).resolve() for arg in sys.argv[1:])
if not __debug__ or any(scratch.is_relative_to(p) for p in (base, pack, survey)):
    raise ValueError("Use assertions and independent scratch space")
sys.path.insert(0, str(base / "tools/District15"))
import geometry
from common import QUARTERS, STREAM, read, sha
from probe import load_part

key = "Q17-129176945"
manifest = read(QUARTERS / "q17_override.json")
district = read(QUARTERS / "district.json")
placement = read(pack / "placement.json")
assert placement["cell"] == manifest["quarter_id"] == "Q17"
item, = placement["objects"]
assert all(item[k] == key + ext for k, ext in (("glb", ".glb"), ("blend", ".blend"), ("collision", "-solid.glb")))
assert (item["id"], item["feature"], item["epoch"], item["replace"], item["yaw"], item["status"]) == (
    key, "129176945", "2024-09", [], 0, "review")
origin = np.array(item["world_xyz"])
assert origin.tolist() == [-746.945831, 19.377378, -908.4561]
pins = {k: sha(pack / item[k]) for k in ("glb", "collision", "blend")}
pins.update(placement=sha(pack / "placement.json"), terrain=sha(QUARTERS / manifest["terrain"]), geometry_only=True)
assert pins["placement"] in (pack / "READY.txt").read_text()
recipe = read(pack / "surfaces/recipe.json")
report = dict(id=key, epoch=item["epoch"], world_xyz=origin.tolist(), yaw=0, replace=[], pins=pins,
              baseline="308c627be6149702612258d82ec5e3fb83acad2b")
inputs = [QUARTERS / f for f in ("district.json", "q17_override.json")] + [
    base / f for f in ("tools/District15/geometry.py", "tools/District15/common.py", "tools/District15/probe.py",
                        "Assets/Resources/FieldSurface.shader", "Assets/Scripts/Tavda/TavdaStudies.cs",
                        "Assets/Scripts/Tavda/TavdaParcels.cs", "Assets/Scripts/Tavda/TavdaFreeCameraController.cs",
                        "tools/District16/parcels.py", "tools/District16/check_parcels.py", "ProjectSettings/ProjectSettings.asset")]
report["base_sha256"] = {p.relative_to(base).as_posix(): sha(p) for p in inputs}
report["survey_sha256"] = {f: sha(survey / f) for f in ("building_vertices.csv", "buildings.csv", "profile_summary.csv")}
report["pack_sha256"] = {f: sha(pack / f) for f in ("views/cameras.json", "surfaces/recipe.json", "evidence.md")}


def bake(field, style):
    solid = style == "collision"
    src = pack / item[field]
    row = geometry.bake(src, key + ("-solid" if solid else ""), style)
    raw = (geometry.TARGET / row["file"]).read_bytes()
    mats = row["materials"]
    n, size = row["vertices"], row["triangles"] * 3
    assert struct.unpack_from("<4sIII", raw) == (b"TVD1", n, size, len(mats))
    assert not row["degenerate"] and not row["opposed"] and len(raw) == 16 + 36*n + 4*size
    assert all(m["indices"] > 0 and m["indices"] % 3 == 0 for m in mats)
    assert row["source"] == pins[field] and sum(m["indices"] for m in mats) == size
    v = np.frombuffer(raw, geometry.LAYOUT, n, 16)
    idx = np.frombuffer(raw, "<u4", size, 16 + 36*n).reshape(-1, 3)
    assert idx.max() < n and np.all(v["color"] == 255)
    local = v["pos"][idx].astype(float)
    a, b, c = local.transpose(1, 0, 2)
    normals = geometry.unit(np.cross(b-a, c-a))
    dot = np.einsum("ij,ikj->ik", normals, v["norm"][idx]).min()
    _, welded = np.unique(local.reshape(-1, 3), axis=0, return_inverse=True)
    faces = np.sort(welded.reshape(-1, 3), axis=1)
    assert dot > .999 and len(np.unique(faces, axis=0)) == len(idx)
    if solid:
        assert len(mats) == 1 and not (mats[0]["normal"] or mats[0]["albedo"])
    else:
        assert {m["name"] for m in mats} == {"67."+name for name in recipe if name != "Oxide"}
        for m in mats:
            name = m["name"][3:]
            assert not (m["both"] or m["leaf"] or m["cutoff"])
            assert abs(m["rough"] - recipe[name]["roughness"]) < 1e-6
            assert abs(m["metallic"] - recipe[name]["metallic"]) < 1e-6
            for channel, ext in [("normal", "_n.png"), ("albedo", ".png")]:
                digest = sha(pack / "surfaces" / (name + ext))
                assert digest == sha(geometry.TARGET / "Textures" / m[channel])
                assert m[channel] == digest[:24]+".bytes"
        u, w, t = v["uv"][idx].astype(float).transpose(1, 0, 2)
        assert np.min(abs(np.linalg.det(np.stack([w-u, t-u], axis=1)))) > 1e-8
    report[field] = dict(tvd1_sha256=row["sha256"], vertices=n, triangles=len(idx), batches=len(mats),
                         min_signed_dot=float(dot), duplicate_faces=0, degenerate=0, opposed=0,
                         matched_map_pairs=0 if solid else len(mats),
                         min_xyz=(origin+local.min((0,1))).tolist(), max_xyz=(origin+local.max((0,1))).tolist())
    return local + origin


with TemporaryDirectory(dir=scratch) as tmp:
    geometry.TARGET = Path(tmp)
    visual = bake("glb", "building")
    collider = bake("collision", "collision")

def rows(file):
    with (survey / file).open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def ring(feature):
    return sh.Polygon([(float(r["x"]), float(r["z"])) for r in rows("building_vertices.csv")
                       if r["way_id"] == feature])


def hull(tris):
    return sh.MultiPoint(tris.reshape(-1, 3)[:, [0, 2]]).convex_hull


north, south = ring(item["feature"]), ring("129176948")
assert {r["way_id"] for r in rows("buildings.csv") if r["house_number"] == "67"} == {"129176945", "129176948"}
assert north.centroid.y < south.centroid.y and np.allclose(
    sh.get_coordinates(north)[:-1].mean(0), origin[[0, 2]], atol=1e-6, rtol=0)
bounds = manifest["bounds"]
tile = sh.box(bounds["min_x"], bounds["min_z"], bounds["max_x"], bounds["max_z"])
outer = hull(visual)
solid = hull(collider)
assert tile.contains_properly(outer) and tile.contains_properly(solid)
body = hull(collider[collider[:, :, 1].max(1) < origin[1]])
assert body.hausdorff_distance(north) < .005 and outer.disjoint(south) and solid.disjoint(south)
report["identity"] = dict(north=129176945, separate=129176948, wall_error_m=body.hausdorff_distance(north),
    south_gap_m=dict(body=body.distance(south), visual_hull=outer.distance(south), solid_hull=solid.distance(south)))

# Conservative XZ screening, including modules outside Q17 that could cross a seam.
zone = outer.union(solid).envelope
assert district["cells"].count("Q17") == 1 and not manifest["house_ids"]
part, = manifest["modules"]
assert part["cache"] == manifest["terrain"] and part["origin_world"] == [-619, 16, -956]
count = 0
context = [STREAM / "Details" / f for f in ("parcels.json", "fire59.json", "index.json")]
for cell in district["cells"]:
    context.append(QUARTERS / (cell.lower()+"_override.json"))
    meta = read(context[-1])
    assert 129176945 not in map(int, meta["house_ids"])
    for mod in meta["modules"]:
        if mod["cache"] != meta["terrain"]:
            context.append(QUARTERS / mod["cache"])
            verts, _ = load_part(context[-1])
            xz = (verts[:, :3]+mod["origin_world"])[:, [0, 2]]
            assert zone.disjoint(sh.box(*xz.min(0), *xz.max(0))), mod["cache"]
            count += 1
parcels = read(STREAM / "Details/parcels.json")["objects"] + [read(STREAM / "Details/fire59.json")]
for obj in parcels:
    assert obj["id"] != key
    for field in ("glb", "collision"):
        corners = np.array([obj[field]["low"], obj[field]["high"]]) + obj["world_xyz"]
        assert zone.disjoint(sh.box(*corners[:, [0, 2]].ravel()))
studies = read(STREAM / "Details/index.json")["objects"]
for study in studies:
    size = np.maximum(np.abs(study["mesh"]["low"]), np.abs(study["mesh"]["high"]))
    assert zone.distance(sh.Point(np.array(study["origin"])[[0, 2]])) > np.linalg.norm(size)
# Pin the larger set without duplicating a per-module inventory.
report["context_sha256"] = hashlib.sha256("".join(
    f"{p.relative_to(base).as_posix()} {sha(p)}\n" for p in context).encode()).hexdigest()
report["disjoint_xz"] = dict(cells=len(district["cells"]), non_ground_modules=count,
                             existing_parcels_including_fire=len(parcels), studies=len(studies))

v, groups = load_part(QUARTERS / part["cache"])
world = v[:, :3] + part["origin_world"]
ground = np.concatenate([world[i] for _, _, i in groups])
walk = (np.array(district["walk_vertices"]) + district["origin_world"])[
    np.array(district["walk_triangles"]).reshape(-1, 3)]
walk = walk[(walk[:, :, 0].max(1) >= -769) & (walk[:, :, 0].min(1) <= -469) &
            (walk[:, :, 2].max(1) >= -1106) & (walk[:, :, 2].min(1) <= -806)]
roads = {name: sh.union_all(sh.polygons(world[i][:, :, [0, 2]]))
         for name, _, i in groups if name != "terrain_grass"}
report["surface_gap_m"] = {name: [outer.distance(shape), solid.distance(shape)] for name, shape in roads.items()}
assert all(min(gaps) > 0 for gaps in report["surface_gap_m"].values())


def height(tris, x, z):
    a, b, c = tris.transpose(1, 0, 2)
    n = np.cross(b-a, c-a)
    assert (n[:, 1] > 0).all()
    inside = np.ones(len(a), bool)
    for p, q in ((a, b), (b, c), (c, a)):
        inside &= (q[:, 0]-p[:, 0])*(z-p[:, 2]) - (q[:, 2]-p[:, 2])*(x-p[:, 0]) <= 1e-7
    levels = (a[:, 1] - ((x-a[:, 0])*n[:, 0]+(z-a[:, 2])*n[:, 2])/n[:, 1])[inside]
    assert len(levels) and np.ptp(levels) < .001, (x, z)
    return float(levels.mean())


def grade(shape):
    # Linear surface extrema occur at clipped triangle vertices, including interior knots.
    pts = np.unique(np.vstack([sh.get_coordinates(sh.intersection(sh.polygons(t[:, :, [0, 2]]), shape))
                               for t in (ground, walk)]), axis=0)
    samples = np.array([[x, height(walk, x,z), z, height(ground, x,z)] for x,z in pts])
    delta = abs(samples[:, 1]-samples[:, 3]).max()
    assert delta < .001
    return dict(knots=len(pts), low=samples[samples[:, 1].argmin(), :3].tolist(),
                high=samples[samples[:, 1].argmax(), :3].tolist(), max_render_walk_delta_m=float(delta))


for name, mesh in [("glb", visual), ("collision", collider)]:
    # Upper bound for terrain under any projecting part, lower bound for burial of every low skin.
    low = mesh[:, :, 1].min(1)
    base_faces = mesh[low < origin[1]]
    g = grade(hull(base_faces))
    g["burial_at_least_m"] = g["low"][1] - float(low[low < origin[1]].max())
    g["upper_clearance_at_least_m"] = float(low[low >= origin[1]].min()) - grade(hull(mesh))["high"][1]
    assert min(g["burial_at_least_m"], g["upper_clearance_at_least_m"]) > 0
    report[name]["foundation"] = g

# Preserve the source pose. Match its 92 degree horizontal angle on a 16:9 desktop.
cameras = read(pack / "views/cameras.json")
eye, target, hfov = cameras["front"]
assert (eye, target, hfov) == (item["front_eye"], item["target"], 92)
eyes = {}
for label in ("front", "road", "east_approach", "side", "detail"):
    p, aim, angle = cameras[label]
    x, y, z = p
    level = height(walk, x, z)
    assert abs(y - level - 1.72) < .001 and abs(height(ground, x, z)-level) < .001
    eyes[label] = dict(xyz=p, target=aim, horizontal_deg=angle, walk_y=level, above_walk_m=y-level)
report["eyes"] = eyes
forward = geometry.unit(np.subtract(target, eye))
right = geometry.unit(np.cross([0, 1, 0], forward))
up = np.cross(forward, right)
x, y, z = ((visual.reshape(-1, 3)-eye) @ np.stack([right, up, forward]).T).T
assert z.min() > 0
pins["verticalFov"] = math.degrees(2*math.atan(math.tan(math.radians(hfov/2))*9/16))
report["front_projection_16_9"] = {}
for label, fov in (("default", 46), ("proposed", pins["verticalFov"])):
    u, v = np.array([x*9/16, y]) / z / math.tan(math.radians(fov/2))
    report["front_projection_16_9"][label] = dict(vertical_deg=fov, ndc_xy=[float(k) for k in
        (u.min(), v.min(), u.max(), v.max())])
    assert (v.max() > 1) if label == "default" else (np.max(np.abs([u, v])) < 1)


def first_hit(tris, p, d):
    a, b, c = tris.transpose(1, 0, 2)
    ab, ac = b-a, c-a
    h = np.cross(d, ac)
    det = (ab*h).sum(1)
    front = det > 1e-10
    det[~front] = 1
    s = p-a
    q = np.cross(s, ab)
    u, v, t = np.array([(s*h).sum(1), q@d, (ac*q).sum(1)])/det
    valid = front & (u >= 0) & (v >= 0) & (u+v <= 1) & (t > 0)
    return float(t[valid].min()) if valid.any() else None


rays = report["rays"] = {}
def ray(label, p, d, length, expected=True):
    p, d = np.array(p, float), geometry.unit(np.array(d, float))
    row = rays[label] = dict(start=p.tolist(), direction=d.tolist(), length_m=length)
    for kind, tris in (("visual", visual), ("solid", collider)):
        t = first_hit(tris, p, d)
        assert (t is not None and t <= length) == expected, (label, kind, t)
        row[kind] = dict(distance_m=t, xyz=(p+t*d).tolist()) if expected else None
    surface = first_hit(walk, p, d)
    assert surface is None or surface > length
    if expected and label != "roof_upstand":
        assert abs(row["visual"]["distance_m"] - row["solid"]["distance_m"]) < .15


angle = math.radians(17.597588)
east = np.array([math.cos(angle), 0, math.sin(angle)])
southward = np.array([-east[2], 0, east[0]])
roof = origin + 3.2*east + 2.2*southward
roof[1] = 40
ray("roof_slope", roof, [0, -1, 0], 12)
ray("roof_upstand", origin - 1.17*east + .3*southward + [0, 21, 0], [0, -1, 0], 12)
ray("roof_air", origin - 14*east - 2*southward + [0, 16.5, 0], east, 30, False)
for label, u, v, d, length in [
    ("wall_north", 1, -22, southward, 8), ("wall_west", -14, -7.8, east, 8),
    ("loggia", -14, -14, east, 7), ("wall_east", 13, 1.4, -east, 8),
    ("wall_south", 3, 16.6, -southward, 2)]:
    p = origin + u*east + v*southward
    p[1] = height(walk, p[0], p[2]) + 1.72
    ray(label, p, d, length)
for label in ("front", "road", "east_approach"):
    p, aim, _ = cameras[label]
    ray(label, p, np.subtract(aim, p), math.dist(p, aim)+4)

track = sh.LineString([(-747,-961), (-748,-949), (-751,-941), (-762,-913), (-767,-898)])
points = [[x, height(walk, x, z)+1.72, z] for x,z in track.coords]
for i, (p, q) in enumerate(zip(points, points[1:])):
    ray(f"approach_{i+1}", p, np.subtract(q, p), math.dist(p, q), False)
assert track.distance(outer) > 6 and track.distance(solid) > 6
report["west_trace"] = dict(eye_xyz=points, visual_gap_m=track.distance(outer), solid_gap_m=track.distance(solid))
profile, = [r for r in rows("profile_summary.csv") if r["route"] == "way-129088224-1"]
report["gorkogo"] = {k:float(profile[k]) for k in ("length_m", "preview_rise_m", "dsm_rise_m")}
report["status"] = "offline candidate only"
report["surface_gap_order"] = ["visual_hull", "solid_hull"]
def encode(obj):
    return json.dumps(obj, sort_keys=True, allow_nan=False, separators=(",", ":"))


print("{\n" + ",\n".join(f'  "{k}": {encode(value)}' for k, value in report.items()) + "\n}")
