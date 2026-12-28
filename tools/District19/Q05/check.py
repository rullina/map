"""Q05 / 129127851 offline replay. Run with -B and an unused staging directory."""
import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
import shapely as sh
from PIL import Image

if not __debug__:
    raise SystemExit("Run without -O")
cli = argparse.ArgumentParser(description=__doc__)
cli.add_argument("base", type=Path)
cli.add_argument("model16_q05", type=Path)
cli.add_argument("output", type=Path)
args = cli.parse_args()
base, src, out = (p.resolve() for p in vars(args).values())
assert not any(out.is_relative_to(p) for p in [base, src.parent.parent])
sys.path[:0] = [str(base / "tools" / d) for d in ("District15", "District16")]
import geometry
import check_parcels as parcels
from common import QUARTERS, checked, read, sha
from probe import load_part, write_part

pins = {
    "placement.json": "696bb4b3f13fecf87160391c83c95240a541d6986f47b45951ec4c9a89ca7406",
    "proxy-ranges.json": "abdd0fe98fa9663b896daae031fc552a5b246b2897c84cf92d8d17ea75590a27",
    "Q05-129127851.blend": "b872011913fcffd3429923dae41b94ca4906abb5c49f604672be91dac3090d70",
    "Q05-129127851.glb": "1a99c25c44f3908c250f26b9f785ba7b0f22648c8e24caf6a646e2418a3f6fa4",
    "Q05-129127851-solid.glb": "ff611f8f7f40d815d64ee8abdc274de82444ee1a00507dba43af7a59dc191493",
}
for name, digest in pins.items():
    checked(src / name, digest)
assert pins["placement.json"] in (src / "READY.txt").read_text()
item, = read(src / "placement.json")["objects"]
origin = np.array(item["world_xyz"])
assert item["status"] == "hold" and item["replace"] == ["129127851"]
assert item["yaw"] == 0 and origin.tolist() == [-930.97276, 23, -785.64844]
district = read(QUARTERS / "district.json")
manifest = read(QUARTERS / "q05_override.json")
assert manifest["house_ids"].count(129127851) == 1
assert "Q05" not in read(base / "docs/District16/sources.json")
survey = {r["id"]: r["p"] for r in read(src.parent.parent / "Q05/survey.json")}
foot = sh.Polygon(survey[129127851])
owner = np.mean(survey[129127851][:-1], axis=0)
assert -1069 <= owner[0] < -769 and -806 <= owner[1] < -506
out.mkdir(parents=True, exist_ok=False)
geometry.TARGET = parcels.DETAILS = out
stats = dict(id=item["id"], status="hold", epoch=item["epoch"], origin_m=origin.tolist(),
             yaw=0, owner_xz_m=owner.tolist(), source_sha256=pins, exports={})
maps = read(src / "materials.json")



def bake(key, style, count):
    path = src / item[key]
    row = geometry.bake(path, path.stem, style)
    t = parcels.payload(row, origin)
    assert len(t) == count and np.all(t[:, :, [0, 2]] >= [-1069, -806])
    assert np.all(t[:, :, [0, 2]] < [-769, -506])
    glb = geometry.GLB(path)
    assert all(np.array_equal(geometry.pose(n), np.eye(4)) for n in glb.j["nodes"])
    names = {m["name"] for m in glb.j["materials"]}
    assert names == (set(maps) if key == "glb" else {"Cast"})
    # Check the solid's authored materials too, even when baking only geometry.
    materials = [glb.material(i) for i in range(len(names))]
    for mat, tint in materials:
        label = mat["name"]
        assert np.all(tint == 1) and not mat["both"] and not mat["cutoff"]
        assert abs(mat["metallic"] - maps[label]["metallic"]) < 1e-6
        assert abs(mat["rough"] - maps[label]["roughness"]) < 1e-6
        for field, suffix in (("albedo", ""), ("normal", "-n")):
            png = src / "maps" / (label + suffix + ".png")
            with Image.open(out / "Textures" / mat[field]) as tex, Image.open(png) as ref:
                assert np.array_equal(np.asarray(tex.convert("RGB")), np.asarray(ref))
    v = np.fromfile(out / row["file"], geometry.LAYOUT, count=row["vertices"], offset=16)
    ids = np.fromfile(out / row["file"], "<u4", offset=16 + 36 * len(v)).reshape(-1, 3)
    a, b, c = v["pos"][ids].astype(float).transpose(1, 0, 2)
    normal = geometry.unit(np.cross(b-a, c-a))
    dot = np.einsum("ij,ikj->ik", normal, v["norm"][ids])
    uv = v["uv"][ids].astype(float)
    assert dot.min() > .98 and np.all(np.linalg.det(uv[:, 1:] - uv[:, :1]) > 0)
    stats["exports"][key] = dict(sha256=row["sha256"], triangles=len(t),
        xyz_min=t.min((0, 1)).tolist(), xyz_max=t.max((0, 1)).tolist(),
        minimum_signed_dot=float(dot.min()), opposed=row["opposed"],
        degenerate=row["degenerate"], png_matches=2*len(names))
    return row, t


visual, vis = bake("glb", "building", 100132)
collision, sol = bake("collision", "collision", 204)
solid = parcels.project(sol)
# Check the real projection of every triangle near the nearest boundary, including
# edge-on faces. A convex hull alone bridges unrelated parts of the courtyard.
points = vis[:, :, [0, 2]]
envelopes = sh.box(*points.min(1).T, *points.max(1).T)
tree = sh.STRtree(envelopes)


def gap(shape):
    nearest = sh.distance(shape, sh.multipoints(points.reshape(-1, 2)))
    candidates = tree.query(shape, predicate="dwithin", distance=nearest + 1e-7)
    faces = sh.convex_hull(sh.multipoints(points[candidates]))
    return float(sh.distance(faces, shape).min())



def subset(mod, v, groups, mask):
    # Remove whole indexed faces. Compact vertices and keep all retained attributes.
    keep, cut = [], []
    layer = mod["cache"][4:-6]
    for name, rgb, f in groups:
        ok = np.ones(len(f), bool)
        for lo, hi in mask.pop(layer + "/" + name, []):
            assert 0 <= lo <= hi < len(f) and ok[lo:hi+1].all()
            ok[lo:hi+1] = False
        if name == "q05_track":
            assert ok[122:149].all()
        if ok.any():
            keep.append((name, rgb, f[ok]))
        cut.append(f[~ok])
    removed = np.concatenate(cut)
    assert len(removed) == {"context": 144, "sites": 339}[layer]
    used = np.unique(np.concatenate([f for _, _, f in keep]))
    file = out / ("q05_retained_" + layer + ".bytes")
    write_part(file, v[used], [(n, c, np.searchsorted(used, f)) for n, c, f in keep])
    w, retained = load_part(file)
    for (n, c, f), (n2, c2, f2) in zip(keep, retained, strict=True):
        assert (n, c) == (n2, c2) and v[f].tobytes() == w[f2].tobytes()
    return dict(cache=file.name, sha256=sha(file), origin_world=mod["origin_world"],
                vertices=len(w), triangles=mod["triangles"]-len(removed),
                removed=len(removed)), w, retained, v[removed, :3] + mod["origin_world"]


ranges = read(src / "proxy-ranges.json")
mask = ranges["inclusive_zero_based_per_material"].copy()
roads, retained, grounds, cuts, parts = [], [], [], [], {}
for cell in ("q05", "q18"):
    for mod in read(QUARTERS / (cell + "_override.json"))["modules"]:
        path = QUARTERS / mod["cache"]
        v, groups = load_part(path)
        if path.stem in ("q05_context", "q05_sites"):
            checked(path, ranges[path.stem])
            parts[path.stem], v, groups, dropped = subset(mod, v, groups, mask)
            cuts.append(dropped)
        xyz = v[:, :3] + mod["origin_world"]
        for name, _, ids in groups:
            if path.stem.endswith("_ground"):
                grounds.append(xyz[ids])
                if name != "terrain_grass":
                    roads.append(xyz[ids])
            else:
                retained.append(xyz[ids])
assert not mask
road, kept, removed = [parcels.project(np.concatenate(a)) for a in (roads, retained, cuts)]
assert foot.difference(removed).area < .001
stats["retained"] = parts
stats["proxy_solid_overlap_m2"] = solid.intersection(removed).area
assert stats["proxy_solid_overlap_m2"] > 890
for label, shape in (("all_non_grass", road), ("retained_modules", kept)):
    stats[label] = dict(visual_gap_m=gap(shape), solid_gap_m=solid.distance(shape),
                        solid_overlap_m2=solid.intersection(shape).area)
    assert stats[label]["visual_gap_m"] > 0 and stats[label]["solid_gap_m"] > 0

# Probe both surface meshes and both exported buffers in the same coordinate frame.
walk = (np.array(district["walk_vertices"]) + district["origin_world"])[
    np.array(district["walk_triangles"]).reshape(-1, 3)]
ground = np.concatenate(grounds)


def hit(t, p, direction):
    lo, hi = t.min(1), t.max(1)
    match = ((lo <= p+1e-7) & (hi >= p-1e-7)) | (direction != 0)
    a, b, c = t[match.all(1)].transpose(1, 0, 2)
    e, f, r = b-a, c-a, p-a
    h = np.cross(direction, f)
    det = (e*h).sum(1)
    den = np.where(abs(det) > 1e-12, det, np.nan)
    u, v = (r*h).sum(1)/den, np.cross(r, e) @ direction/den
    d = (np.cross(r, e)*f).sum(1)/den
    valid = (u >= -1e-7) & (v >= -1e-7) & (u+v <= 1.0000001) & (d > 0)
    assert valid.any(), p
    i = np.argmin(np.where(valid, d, np.inf))
    assert det[i] > 0, p
    return (p + d[i]*direction).tolist()


down = np.array([0., -1., 0.])
def level(t, x, z, y=100.):
    return hit(t, np.array([x, y, z]), down)[1]


stats["cameras"] = {}
cams = read(src / "cameras.json")
assert cams["front"]["eye"] == item["front_eye"] and cams["front"]["target"] == item["target"]
for name in ("front", "west", "side", "entry", "court"):
    x, y, z = cams[name]["eye"]
    h = parcels.eye_height(district, [x, y, z])
    gy = level(ground, x, z)
    assert abs(h-1.72) < .001 and abs(y-h-gy) < .001
    stats["cameras"][name] = dict(eye=[x,y,z], target=cams[name]["target"],
        walk_y=y-h, ground_y=gy, eye_above_walk=h, correction=None)
angle = math.radians(16.5764360640834)
c, s = math.cos(angle), math.sin(angle)
basis = np.array([[c,0,s], [0,1,0], [-s,0,c]])
stats["rays"] = []
for p, d in [([-50,7,1],[1,0,0]), ([50,7,1],[-1,0,0]), ([1,6,-20],[0,0,1]),
             ([1,6,20],[0,0,-1]), ([4,26,2],[0,-1,0])]:
    start, direction = origin + p @ basis, d @ basis
    stats["rays"].append(dict(start=start.tolist(), direction=direction.tolist(),
        visual=hit(vis,start,direction), solid=hit(sol,start,direction)))

i, top = 0, []
for m in visual["materials"]:
    chunk = vis[i:i+m["indices"]//3]
    i += len(chunk)
    if m["name"] in ("Sward", "Worn", "Walk", "Dust"):
        pa,pb,pc = chunk.transpose(1,0,2)
        top.extend(chunk[np.cross(pb-pa,pc-pa)[:,1] > 1e-8])
top = np.array(top)
drape = parcels.project(top)
deltas = [y-level(ground,x,z) for x,y,z in np.unique(top.reshape(-1,3),axis=0)]
assert max(abs(np.array(deltas)-.018)) < .00005
stats["drape"] = dict(area_m2=drape.area, offset_range_m=[min(deltas),max(deltas)],
                      north_edge_z=float(top[:,:,2].min()))

# Follow the mapped street entry axis through the drape cut and the actual Q18 path.
x, z = survey[1660689256][0]
axis = sh.LineString([(x,z), (x+30*s,z-30*c)])
north = read(QUARTERS / "q18_override.json")["modules"][0]
v, groups = load_part(QUARTERS / north["cache"])
ids, = [f for label, _, f in groups if label == "sidewalk_grey"]
path = parcels.project((v[:,:3] + north["origin_world"])[ids])
line = axis.intersection(path)
seam = sh.Point(x+(z+806)*s/c, -806)
end = axis.intersection(drape).boundary
edge = min(end.geoms, key=seam.distance)
start = min(line.boundary.geoms, key=seam.distance)
assert edge.y > -806 > start.y and 2 < edge.distance(start) < 2.5
def probe_xyz(point):
    y = level(walk,point.x,point.y)
    assert abs(y-level(ground,point.x,point.y)) < .001
    return [point.x,y,point.y]
stats["north_axis"] = dict(overlay_end=probe_xyz(edge), seam=probe_xyz(seam),
    footway_start=probe_xyz(start), unsurfaced_m=edge.distance(start))
for path in [src / f for f in ("evidence.md","cameras.json","materials.json","checks.json",
        "front.jpg","rear.jpg","entry.jpg","court.jpg","side.jpg","west.jpg","overhead.jpg")]:
    pins[path.name] = sha(path)
pins["../../Q05/survey.json"] = sha(src.parent.parent / "Q05/survey.json")
inputs = [QUARTERS / n for n in ("district.json","q05_override.json","q18_override.json")]
inputs += [QUARTERS / m["cache"] for p in inputs[1:] for m in read(p)["modules"]]
inputs += [base / p for p in ("tools/District15/geometry.py","tools/District15/common.py",
    "tools/District15/probe.py","tools/District16/check_parcels.py","tools/District16/parcels.py",
    "Assets/Scripts/Tavda/TavdaParcels.cs","Assets/Scripts/Tavda/TavdaQuarterMesh.cs",
    "Assets/Scripts/Tavda/TavdaWorldBootstrap.cs","docs/District16/sources.json","docs/District16/Q18/evidence.md","docs/District16/README.md")]
stats["base_sha256"] = {p.relative_to(base).as_posix():sha(p) for p in inputs}
stats["hold"] = ["North elevation lacks dated confirmation. Mirrors 3026252860 identifies 57.",
                 "No Q05 replacement path in the baseline parcel loader."]
stats["review"] = dict(house="hold", yard="partial", vegetable_garden="unresolved",
                       unity="untested", owner="pending")
def save(name, data):
    (out/name).write_bytes((json.dumps(data, indent=1, allow_nan=False)+"\n").encode())
save("isolated.json", dict(status="hold", active=False, placement=item, visual=visual,
                           solid=collision, substitute_only=parts, ranges=ranges))
save("findings.json", stats)
print("PASS offline / HOLD", stats["proxy_solid_overlap_m2"], stats["all_non_grass"],
      stats["retained_modules"], stats["drape"])
