"""Offline Q19 hold review. Run with -B from an isolated work area. See review.md."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import struct
import sys

for key in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[key] = "1"

import numpy as np
import shapely as sh
from PIL import Image

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("base", type=Path)
parser.add_argument("pack", type=Path, help="Model16/Q19")
parser.add_argument("stage", type=Path, help="isolated bake directory")
parser.add_argument("--compare", type=Path)
args = parser.parse_args()
base, pack, stage = (x.resolve() for x in (args.base, args.pack, args.stage))
assert __debug__ and all(not stage.is_relative_to(x) for x in (base, pack))
sys.path.insert(0, str(base/"tools/District15"))
import geometry
from common import sha
from probe import load_part

geometry.TARGET = stage/"Details"
stream = base/"Assets/StreamingAssets"
q = stream/"quarters"
survey = pack.parents[1]/"Q19"
pins = {}


def pin(f):
    for label, root in (("base", base), ("pack", pack), ("survey", survey)):
        if f.is_relative_to(root):
            pins[label+"/"+f.relative_to(root).as_posix()] = sha(f)
            return f
    raise ValueError(f)


def read(f):
    return json.loads(pin(f).read_bytes())


def digest(values):
    return hashlib.sha256(json.dumps(values, sort_keys=True).encode()).hexdigest()


for f in ("District15/geometry.py", "District15/common.py", "District15/probe.py",
          "District16/parcels.py", "District16/check_parcels.py"):
    pin(base/"tools"/f)
pin(base/"Assets/Scripts/Tavda/TavdaParcels.cs")
placement = read(pack/"placement.json")
item, = placement["objects"]
fid = "129703213"
assert placement["cell"] == "Q19" and item["id"] == "Q19-"+fid and item["feature"] == fid
assert item["status"] == "hold" and item["epoch"] == "2024-09"
assert not item["replace"] and item["yaw"] == 0
assert sha(pack/"placement.json") in pin(pack/"READY.txt").read_text()
pin(pack/item["blend"])
pin(pack/"evidence.md")
pin(pack/"materials.md")
layout = read(pack/"layout.json")
views = read(pack/"views.json")
materials = read(pack/"materials.json")
source = read(survey/"pass2/source.json")
manifest = read(q/"q19_override.json")
district = read(q/"district.json")
origin = np.array(item["world_xyz"])
rot = np.array(layout["rotation"])
ring = np.array(source["buildings"][fid][:-1])
axis = ring[1]-ring[0]
axis /= np.linalg.norm(axis)
assert np.array_equal(ring, layout["source_world"])
assert np.allclose(rot, [axis, [axis[1], -axis[0]]], atol=1e-14, rtol=0)
assert np.array_equal(origin[[0, 2]], ring[0]+rot.T@[16.63, 7.76]) and origin[1] == 20
assert np.allclose(ring.mean(0), layout["center"], rtol=0, atol=1e-10)
assert manifest["bounds"] == dict(min_x=-1369, max_x=-1069, min_z=-1106, max_z=-806)
assert manifest["house_ids"] == [] and "Q19" in district["cells"]
part, = manifest["modules"]
assert part["cache"] == manifest["terrain"] == "q19_ground.bytes"
assert all(fid not in map(str, json.loads(f.read_bytes()).get("house_ids", []))
           for f in q.glob("q*_override.json"))
overrides = {f.name: sha(f) for f in sorted(q.glob("q*_override.json"))}
assert len(overrides) == len(district["cells"]) == 24
for name in ("Details/index.json", "Details/parcels.json", "Details/fire59.json",
             "Kirova/sites.json", "East/index.json"):
    assert fid not in pin(stream/name).read_text(encoding="utf8")
parcels = json.loads((stream/"Details/parcels.json").read_bytes())["objects"]
assert all(x["cell"] != "Q19" for x in parcels)


def world(xz):
    return np.asarray(xz)@rot + origin[[0, 2]]


def projected(t):
    shapes = sh.polygons(t[:, :, [0, 2]])
    return sh.union_all(shapes[sh.area(shapes) > 0])


def normals(t):
    a, b, c = t.transpose(1, 0, 2)
    return np.cross(b-a, c-a)


def shells(t):
    # Weld identical positions. Adjacent touching shells may share vertices.
    points, ids = np.unique(t.reshape(-1, 3), axis=0, return_inverse=True)
    f = ids.reshape(-1, 3)
    rev = np.roll(f, 1, axis=1)
    assert np.array_equal(np.sort((f*len(points)+rev).ravel()),
                          np.sort((rev*len(points)+f).ravel()))
    parent = list(range(len(points)))

    def root(i):
        while i != parent[i]:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for a, b, c in f.tolist():
        parent[root(b)] = parent[root(c)] = root(a)
    keys = [root(i) for i in f[:, 0].tolist()]
    volumes = np.bincount(keys, (normals(t)*t[:, 0]).sum(1)/6)[np.unique(keys)]
    assert (volumes > 0).all()
    return volumes.tolist()


def bake(role):
    collision = role == "collision"
    path = pin(pack/item[role])
    meta = geometry.bake(path, path.stem, "collision" if collision else "building")
    assert not (meta["degenerate"] or meta["opposed"])
    target = geometry.TARGET/meta["file"]
    raw = target.read_bytes()
    magic, n, ni, batches = struct.unpack_from("<4sIII", raw)
    assert (magic, n, ni, batches) == (b"TVD1", meta["vertices"], 3*meta["triangles"], len(meta["materials"]))
    assert len(raw) == 16+36*n+4*ni and sum(m["indices"] for m in meta["materials"]) == ni
    v = np.frombuffer(raw, geometry.LAYOUT, n, 16)
    ix = np.frombuffer(raw, "<u4", ni, 16+36*n).reshape(-1, 3)
    assert ix.max() < n and (v["color"] == 255).all()
    t = v["pos"][ix].astype(float)
    normal = normals(t)
    cosine = np.einsum("ijk,ik->ij", v["norm"][ix], normal)/np.linalg.norm(normal, axis=1)[:, None]
    assert cosine.min() > .999 and np.isfinite(t).all()
    texture_hashes = {}
    if not collision:
        uv = v["uv"][ix].astype(float)
        assert np.min(abs(np.linalg.det(uv[:, 1:]-uv[:, :1]))) > 0
        for m in meta["materials"]:
            name = m["name"].removeprefix("Q19 ")
            assert not any(m[k] for k in ("leaf", "both", "cutoff"))
            assert np.allclose([m["rough"], m["metallic"]], materials[name][2:], rtol=0, atol=1e-6)
            for slot, suffix in (("albedo", "color"), ("normal", "normal")):
                image = geometry.TARGET/"Textures"/m[slot]
                filename = f"{name}_{suffix}.png"
                h = sha(image)
                assert h == sha(pack/"maps"/filename) and m[slot] == h[:24]+".bytes"
                with Image.open(image) as im:
                    assert im.size == (512, 512)
                    im.verify()
                texture_hashes[filename] = h
        assert len(texture_hashes) == 32
    else:
        assert batches == 1 and meta["materials"][0]["name"] == "Collision"
    # Recover node ranges in the baked vertex buffer before material batching.
    glb = geometry.GLB(path)
    parts, volumes, start = {}, [], 0
    for k in glb.j["scenes"][glb.j.get("scene", 0)]["nodes"]:
        node = glb.j["nodes"][k]
        assert set(node) == {"mesh", "name"} and node["name"] not in parts
        for prim in glb.j["meshes"][node["mesh"]]["primitives"]:
            start += glb.j["accessors"][prim["attributes"]["POSITION"]]["count"]
        # Group once by node boundary below.
        parts[node["name"]] = start
    assert start == n
    owner = np.searchsorted(list(parts.values()), ix, side="right")
    assert (owner == owner[:, :1]).all()
    for j, name in enumerate(parts):
        tri = t[owner[:, 0] == j]
        volumes.extend(shells(tri))
        parts[name] = tri+origin
    _, ids = np.unique(t.reshape(-1, 3), axis=0, return_inverse=True)
    faces = np.sort(ids.reshape(-1, 3))
    order = np.lexsort(faces.T)
    same = np.flatnonzero(np.all(np.diff(faces[order], axis=0) == 0, axis=1))
    assert np.all((normal[order[same]]*normal[order[same+1]]).sum(1) < 0)
    t += origin
    low, high = t.min((0, 1)), t.max((0, 1))
    assert low[0] >= -1369 and high[0] < -1069 and low[2] >= -1106 and high[2] < -806
    info = dict(sha256=meta["source"], tvd1=sha(target), vertices=n, triangles=len(t), batches=batches,
                textures=len(texture_hashes), nodes=len(parts), world_bounds=[low, high],
                min_normal_cosine=cosine.min(), opposed=0, degenerate=0, opposite_face_pairs=len(same),
                closed_vertex_groups=len(volumes), min_signed_volume_m3=min(volumes))
    if texture_hashes:
        info["map_set_sha256"] = digest(texture_hashes)
    return info, t, parts


visual, vt, vp = bake("glb")
solid, st, sp = bake("collision")

# Compare actual road classes, shoulders and the pre-trim service width independently.
vertices, groups = load_part(pin(q/part["cache"]))
ground = vertices[:, :3]+part["origin_world"]
terrain = np.concatenate([ground[ix] for _, _, ix in groups])
road = sh.union_all([projected(ground[ix]) for name, _, ix in groups
                     if name not in ("terrain_grass", "road_shoulder")])
shoulder = projected(ground[next(ix for name, _, ix in groups if name == "road_shoulder")])
way = "1583910387"
line = sh.LineString(source["roads"][way]["points"])
half = next(x["width_m"]/2 for x in manifest["road_profiles"] if str(x["id"]) == way)
mapped = sh.Polygon(ring)
assert half == 1.8
neighbors = {k: sh.Polygon(r) for k, r in source["buildings"].items() if k != fid}
others = sh.union_all(list(neighbors.values()))


def clearance(t):
    # Include edge-on triangles as lines. No hull bridges over the recesses.
    shapes = sh.convex_hull(sh.polygons(t[:, :, [0, 2]]))
    tree = sh.STRtree(shapes)
    result = {}
    for name, area in (("road", road), ("shoulder", shoulder), ("other_outlines", others), ("axis", line)):
        i = tree.nearest(area)
        seg = sh.shortest_line(shapes[i], area)
        assert seg.length > 0, (name, i)
        result[name] = dict(m=seg.length, xz=list(seg.coords), tvd1_face=int(i))
    result["nominal_edge_gap_m"] = result["axis"]["m"]-half
    assert result["nominal_edge_gap_m"] > 0
    return result


visual["gaps"] = clearance(vt)
solid["gaps"] = clearance(st)
house = projected(sp["Enclosed two storeys"])
foot = projected(vp["Strip and enclosed subfloor"])
expected = sh.Polygon(world(layout["walls"]))
assert max(house.symmetric_difference(x).area for x in (expected, foot)) < .0001
stairs = [projected(sp[f"Court {side} steps"]) for side in "EW"]
assert all(x.distance(house) < .0001 and x.intersection(house).area < .0001 for x in stairs)
gap = stairs[0].distance(stairs[1])
assert abs(gap-2.512) < .0001

walk = (np.array(district["walk_vertices"])+district["origin_world"])[
    np.array(district["walk_triangles"]).reshape(-1, 3)]


def levels(t, xz):
    # Use only nonvertical triangles. Return the uppermost hit at each point.
    p = np.atleast_2d(xz)
    xy = t[:, :, [0, 2]]
    near = (xy.min(1) <= p.max(0)+1e-6).all(1) & (xy.max(1) >= p.min(0)-1e-6).all(1)
    d = xy[:, 1:]-xy[:, :1]
    keep = near & (abs(np.linalg.det(d)) > 1e-12)
    a = xy[keep, 0]
    y = t[keep, :, 1]
    inv = np.linalg.inv(d[keep])
    uv = np.einsum("pni,nij->pnj", p[:, None]-a, inv)
    inside = (uv.min(2) >= -1e-7) & (uv.sum(2) <= 1.0000001)
    assert inside.any(1).all()
    h = y[:, 0]+np.einsum("pni,ni->pn", uv, y[:, 1:]-y[:, :1])
    return np.where(inside, h, -np.inf).max(1)


def xyz(xz, y):
    return np.column_stack((xz[:, 0], y, xz[:, 1]))


wall = world(layout["walls"])
samples = np.concatenate([np.linspace(a, b, int(np.ceil(np.linalg.norm(a-b)/.1)), endpoint=False)
                          for a, b in zip(wall, np.roll(wall, -1, axis=0))])
grade = levels(terrain, samples)
foundation = vp["Strip and enclosed subfloor"][:, :, 1]
assert foundation.min() < grade.min() <= grade.max() < foundation.max()
entry_probes = {}
for side, cx in (("E", 2.165), ("W", -2.165)):
    rows = np.array([[cx+dx, 6.263-d] for dx in (-.70, 0, .70) for d in (.145, .44, .735, 1.25)])
    tread = world(rows)
    height = levels(sp[f"Court {side} steps"], tread)
    porch = vp[f"Court {side} porch"]
    surface = levels(porch[porch[:, :, 1].max(1) < origin[1]+.7], tread)
    assert max(abs(height-np.tile(np.arange(1, 5)*.165+origin[1], 3))) < 1e-5
    assert max(abs(height-surface)) < 1e-5
    entry_probes[side] = xyz(tread, height)[4:8]
clear_path = sh.LineString(world([[0, 6.6], [0, 4.3]]))
assert clear_path.distance(projected(st)) > .19
cover = np.unique(np.concatenate([vp[k] for k in layout["areas"]]).reshape(-1, 3), axis=0)
relief = cover[:, 1]-levels(terrain, cover[:, [0, 2]])
assert -.04 < relief.min() < 0 < relief.max() < .013
camera = {}
stations = []
for name, view in views.items():
    pin(pack/"previews"/(name+".jpg"))
    if name not in ("front", "west", "east", "court", "detail"):
        continue
    eye = np.array(view["world_eye"])
    xz = eye[[0, 2]]
    stations.append(xz)
    surface = levels(walk, xz)[0]
    assert abs(eye[1]-surface-1.72) < .001
    assert not sh.LineString([xz, np.array(view["world_target"])[[0, 2]]]).intersects(others)
    camera[name] = dict(eye=eye, walk_y=surface, above_walk_m=eye[1]-surface)
assert item["front_eye"] == views["front"]["world_eye"] and item["target"] == views["front"]["world_target"]
# Default parcel lens at 1600 x 900 with horizontal reflection. Exclude yard cover.
eye = np.array(item["front_eye"])
direction = np.array(item["target"])-eye
direction /= np.linalg.norm(direction)
right = np.cross([0, 1, 0], direction)
right /= np.linalg.norm(right)
building = np.concatenate([v for k, v in vp.items() if k not in layout["areas"] and not k.endswith(" tufts")])
rays = (building.reshape(-1, 3)-eye)@np.array([-right, np.cross(direction, right), direction]).T
assert rays[:, 2].min() > 0
ndc = rays[:, :2]/rays[:, 2:]/np.tan(np.radians(23))/[16/9, 1]
assert abs(ndc).max() < 1
camera["front"].update(target=item["target"], verticalFov=46, frame=[1600, 900],
                       ndc_bounds=[ndc.min(0), ndc.max(0)], proposed_correction=None)
road_pair = np.array(visual["gaps"]["road"]["xz"])
probe_xz = np.vstack((samples, stations, road_pair, cover[:, [0, 2]],
                      *(x[:, [0, 2]] for x in entry_probes.values())))
delta = abs(levels(terrain, probe_xz)-levels(walk, probe_xz))
assert delta.max() < .001

# Re-evaluate the archived four controls and independent fifth without applying any offset.
with pin(survey/"registration.csv").open(encoding="utf-8-sig") as f:
    controls = list(csv.DictReader(f))
assert [r["role"] for r in controls] == ["control"]*4+["holdout"]
residuals = np.array([[float(r["image_"+k])-float(r["osm_"+k]) for k in "XZ"] for r in controls])
trial = residuals[:4].mean(0)
holdout = np.linalg.norm(residuals[-1])
after = np.linalg.norm(residuals[-1]-trial)
assert after > holdout
result = dict(
    base="308c627be6149702612258d82ec5e3fb83acad2b", id=item["id"], epoch=item["epoch"],
    units="metres, X east Y up Z south", status="hold", default_active=False,
    world_xyz=origin, yaw=0, replace=[], scale=1, owner_center_xz=ring.mean(0),
    overrides_sha256=digest(overrides), existing_parcels=len(parcels), glb=visual, collision=solid,
    registration=dict(osm_sha256=source["osm_sha256"], control_and_holdout_delta_xz=residuals,
                      rejected_translation_xz=trial, holdout_before_after_m=[holdout, after],
                      osm_m2=mapped.area, wall_m2=house.area, service_way=way,
                      nominal_half_width_m=half, mapped_axis_m=mapped.distance(line),
                      mapped_nominal_overlap_m2=mapped.intersection(line.buffer(half)).area,
                      mapped_render_overlap_m2=mapped.intersection(road).area),
    terrain=dict(origin=part["origin_world"], walk_origin=district["origin_world"],
                 probes=len(delta), max_walk_delta_m=delta.max(), min_burial_m=grade.min()-foundation.min(),
                 min_exposure_m=foundation.max()-grade.max(), cover_offset_m=[relief.min(), relief.max()],
                 wall_xyz=xyz(wall, levels(terrain, wall)), road_pair_xyz=xyz(road_pair, levels(terrain, road_pair))),
    court=dict(stair_gap_m=gap, tread_points_xyz=entry_probes, paired_tread_checks=24,
               open_probe_xyz=xyz(world([[0, 4.3]]), levels(walk, world([[0, 4.3]])))[0]),
    camera=camera, inputs_sha256=pins)
data = json.dumps(result, default=lambda x: x.tolist(), sort_keys=True, allow_nan=False, separators=(",", ":"))+"\n"
if args.compare:
    assert data.encode() == args.compare.read_bytes(), "Input or finding changed. Review before replacing pins."
else:
    (stage/"findings.json").write_bytes(data.encode())
print("PASS Q19 offline hold", hashlib.sha256(data.encode()).hexdigest())
