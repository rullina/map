"""Offline 63 Kalinina replay. Run with -B, assertions enabled, Base and Model16/Q15."""
import os
for var in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[var] = "1"

import contextlib
import hashlib
import io
import json
import math
from pathlib import Path
import struct
import sys
from unittest.mock import patch

import numpy as np
from PIL import Image
import shapely as sh

if not __debug__:
    raise RuntimeError("Assertions required")
base, pack = map(lambda s: Path(s).resolve(), sys.argv[1:3])
here = Path(__file__).resolve().parent
sys.path[:0] = [str(base/"tools"/d) for d in ("District16", "District15")]
import geometry as geo
import parcels
from common import QUARTERS, STREAM, read, sha
from probe import load_part
from check_parcels import eye_height, project

assert pack.name == "Q15"
pin = here/"sources.json"
manifest = QUARTERS/"q15_override.json"
walk_file = QUARTERS/"district.json"
inputs = pack.parents[1]/"Q15/pass2/inputs.json"
meta, district, source = map(read, [manifest, walk_file, inputs])
place, = read(pack/"placement.json")["objects"]
poses = read(pack/"poses.json")
assert place["id"] == "Q15-273447653" and place["epoch"] == "unknown"
origin = np.array(place["world_xyz"])
assert origin.tolist() == [-642.715556, 29.922091, -390.54217]
house = np.array(source["building_exclusions"][place["feature"]][:-1])
assert np.max(abs(house.mean(0)-origin[[0, 2]])) < 5e-7
c, s = (house[1]-house[0])/np.linalg.norm(house[1]-house[0])


def point(u, v, h):
    return origin + [u*c+v*s, h, u*s-v*c]


# Substitute only the single-cell pin and capture both importer outputs in RAM.
cache = {}
original_read = Path.read_bytes
def input_bytes(path):
    return original_read(pin if path == base/"docs/District16/sources.json" else path)


def digest(path):
    return hashlib.sha256(cache[path]).hexdigest() if path in cache else sha(path)


with patch.object(Path, "read_bytes", input_bytes), patch.object(geo, "save", cache.__setitem__), \
        patch.object(geo, "sha", digest), patch.object(parcels, "save", cache.__setitem__), \
        contextlib.redirect_stdout(io.StringIO()):
    parcels.build(pack.parent)
    item, = cache[STREAM/"Details/parcels.json"]["objects"]
    models = {key: geo.GLB(pack/place[key]) for key in ("glb", "collision")}
    assert item["verticalFov"] == poses["front"]["vfov"]
    assert item["front_eye"] == poses["front"]["eye"] and item["target"] == poses["front"]["target"]

files = [manifest, walk_file, STREAM/"Details/index.json", STREAM/"Details/parcels.json",
         base/"tools/District15/geometry.py", base/"tools/District16/parcels.py",
         base/"tools/District15/common.py", base/"tools/District15/probe.py", base/"tools/District16/check_parcels.py",
         base/"Assets/Scripts/Tavda/TavdaStudies.cs", base/"Assets/Scripts/Tavda/TavdaParcels.cs",
         base/"Assets/Resources/FieldSurface.shader"]
report = dict(base="308c627be6149702612258d82ec5e3fb83acad2b", id=item["id"], epoch=item["epoch"],
              world_xyz=origin.tolist(), yaw=place["yaw"], pins=read(pin)["Q15"],
              sha256={p.relative_to(base).as_posix():sha(p) for p in files},
              source_sha256={name:sha(pack/name) for name in
                  ("evidence.md", "poses.json", "materials.json", "checks.json", "READY.txt")})
report["source_sha256"]["../../Q15/pass2/inputs.json"] = sha(inputs)
for tag, checksum in read(pack/"checks.json")["renders"].items():
    assert sha(pack/(tag+".png")) == checksum
assert len(poses) == 6 and set(poses) == set(read(pack/"checks.json")["renders"])
spec = read(pack/"materials.json")
mats = item["glb"]["materials"]
assert len(mats) == len(spec) == 24
assert [m["name"] for m in mats if m["leaf"]] == ["63 | needles"]
for m in mats:
    key = m["name"].split(" | ")[1]
    _, _, rough, metal, mask = spec[key]
    assert max(abs(rough-m["rough"]), abs(metal-m["metallic"])) < 1e-6
    assert mask == m["both"] == m["leaf"] == bool(m["cutoff"])
    for field, suffix in (("albedo", ""), ("normal", "_n")):
        blob = cache[geo.TARGET/"Textures"/m[field]]
        assert hashlib.sha256(blob).hexdigest()[:24]+".bytes" == m[field]
        with Image.open(io.BytesIO(blob)) as tex, Image.open(pack/"maps"/(key+suffix+".png")) as ref:
            assert np.array_equal(np.asarray(tex.convert("RGBA")), np.asarray(ref.convert("RGBA")))
            if mask and field == "albedo":
                assert tex.convert("RGBA").getchannel("A").getextrema() == (0, 255)
                assert abs(m["cutoff"]-.42) < 1e-6
                report["mask"] = m
report["maps_matched"] = 2*len(mats)


def payload(key):
    row = item[key]
    raw = cache[geo.TARGET/row["file"]]
    tag, n, count, batches = struct.unpack_from("<4sIII", raw)
    assert (tag, n, count, batches) == (b"TVD1", row["vertices"], row["triangles"]*3, len(row["materials"]))
    assert len(raw) == 16+36*n+4*count and count == sum(m["indices"] for m in row["materials"])
    vertices = np.frombuffer(raw, geo.LAYOUT, n, 16)
    ids = np.frombuffer(raw, "<u4", offset=16+36*n).reshape(-1, 3)
    assert ids.size == count and ids.max() < n and (vertices["color"] == 255).all()
    uv = vertices["uv"][ids].astype(float)
    u, v = uv[:, 1]-uv[:, 0], uv[:, 2]-uv[:, 0]
    assert np.min(abs(u[:, 0]*v[:, 1]-u[:, 1]*v[:, 0])) > 1e-12
    xyz = vertices["pos"].astype(float)+origin
    triangles = xyz[ids]
    a, b, d = triangles.transpose(1, 0, 2)
    normal = geo.unit(np.cross(b-a, d-a))
    dot = np.einsum("ij,ikj->ik", normal, vertices["norm"][ids])
    assert dot.min() > .9999
    # Recover original component names and validate the baked index ranges.
    gl = models[key]
    assert gl.j["scenes"][0]["nodes"] == list(range(len(gl.j["nodes"])))
    groups, indices, offset = {}, {}, 0
    for node in gl.j["nodes"]:
        assert np.array_equal(geo.pose(node), np.eye(4)) and not node.get("children")
        label = node["name"].split(" | ")[0 if key == "glb" else 1]
        for prim in gl.j["meshes"][node["mesh"]]["primitives"]:
            mat = gl.j["materials"][prim["material"]]["name"] if key == "glb" else "Collision"
            ix = gl.array(prim["indices"]).astype(int).reshape(-1, 3)+offset
            pos = gl.array(prim["attributes"]["POSITION"])
            assert np.array_equal(pos, vertices["pos"][offset:offset+len(pos)])
            offset += len(pos)
            indices.setdefault(mat, []).append(ix)
            groups.setdefault(label, []).append(xyz[ix])
            if mat != "63 | needles":
                a, b, d = (xyz[ix]-origin).transpose(1, 0, 2)
                assert np.einsum("ij,ij->", np.cross(b-a, d-a), a) > 0
    assert offset == n and np.array_equal(ids, np.vstack([i for m in row["materials"] for i in indices[m["name"]]]))
    lo, hi = xyz.min(0), xyz.max(0)
    assert -769 <= lo[0] <= hi[0] < -469 and -506 <= lo[2] <= hi[2] < -206
    report[key] = dict(tvd1=row["sha256"], vertices=n, triangles=count//3, batches=batches,
                       bounds=[lo.tolist(), hi.tolist()], min_signed_dot=dot.min())
    return triangles, {k:np.vstack(v) for k, v in groups.items()}


visual, vis = payload("glb")
solid, col = payload("collision")

assert district["cells"].count("Q15") == 1 and meta["house_ids"] == []
part, = meta["modules"]
assert part["cache"] == meta["terrain"] == meta["collider"] == "q15_ground.bytes"
assert not any(place["feature"].encode() in p.read_bytes() for p in STREAM.rglob("*.json"))
v, groups = load_part(QUARTERS/part["cache"])
verts = v[:, :3]+part["origin_world"]
surfaces = {name:project(verts[ix]) for name, _, ix in groups}
road = sh.union_all([surfaces[k] for k in ("gravel_road", "paving_asphalt", "sand_road", "unpaved_estimate", "sidewalk_grey")])
shoulder = surfaces["road_shoulder"]
axes = sh.union_all([sh.LineString(source["roads"][str(r["id"])]["points"]).buffer(r["width_m"]/2)
                     for r in meta["road_profiles"]])
others = sh.union_all([sh.Polygon(p) for k, p in source["building_exclusions"].items() if k != place["feature"]])
details = read(STREAM/"Details/index.json")
old = read(STREAM/"Details/parcels.json")["objects"]
assert not any(p["target"].startswith("Q15/") for p in details["parts"])
for key, tris in (("glb", visual), ("collision", solid)):
    hull = sh.MultiPoint(np.unique(tris[:, :, [0, 2]].reshape(-1, 2), axis=0)).convex_hull
    for obj in details["objects"]+old:
        mesh = obj.get("mesh", obj.get("glb"))
        x, _, z = obj.get("origin", obj.get("world_xyz"))
        radius = np.linalg.norm(np.max(np.abs([mesh["low"], mesh["high"]]), axis=0)[[0, 2]])
        assert hull.distance(sh.Point(x, z)) > radius
    gaps = dict(road_path=hull.distance(road), buffered_axes=hull.distance(axes), buildings=hull.distance(others))
    assert min(gaps.values()) > 0
    report[key]["hull_gap_m"] = gaps
report["base_screen"] = dict(module=part["cache"], ground_origin=part["origin_world"], house_ids=[],
                             details=len(details["objects"]), other_parcels=len(old), replace=[])
walk = (np.asarray(district["walk_vertices"])+district["origin_world"])[np.reshape(district["walk_triangles"], (-1, 3))]
walk = walk[(walk[:, :, 0].min(1)<-610) & (walk[:, :, 0].max(1)>-670) &
            (walk[:, :, 2].min(1)<-360) & (walk[:, :, 2].max(1)>-425)]
walk_xz = sh.polygons(walk[:, :, [0, 2]])
tree = sh.STRtree(walk_xz)


def level(t, xz):
    a, b, d = t.transpose(1, 0, 2)
    n = np.cross(b-a, d-a)
    return a[:, 1]-np.sum(n[:, [0, 2]]*(xz-a[:, [0, 2]]), axis=1)/n[:, 1]


def offsets(tris, up):
    # Linear height differences reach extrema at vertices of the triangle overlay.
    a, b, d = tris.transpose(1, 0, 2)
    t = tris[np.cross(b-a, d-a)[:, 1]*up > 1e-8]
    shapes = sh.polygons(t[:, :, [0, 2]])
    i, j = tree.query(shapes, predicate="intersects")
    xy, k = sh.get_coordinates(sh.intersection(shapes[i], walk_xz[j]), return_index=True)
    diff = level(t[i[k]], xy)-level(walk[j[k]], xy)
    return [float(diff.min()), float(diff.max())]


def base_faces(group, h):
    return group[group[:, :, 1].max(1) < origin[1]+h]


contact = dict(apron_top=offsets(vis["14"], 1), apron_base=offsets(vis["14"], -1),
               concrete_base=offsets(base_faces(vis["13"], .25), -1),
               threshold_top=offsets(col["Threshold"], 1))
for label, h in (("Masonry", 0), ("Wing", 0), ("Threshold", .25), ("Estimated cover", 0),
                 ("Mesh", 1), ("Timber", 1), ("Trunks and poles", 1)):
    contact[label] = offsets(base_faces(col[label], h), -1)
for name, h in (("01", 0), ("07", 0), ("12", .13), ("15", 0), ("23", 1)):
    contact["visual_"+name] = offsets(base_faces(vis[name], h), -1)
rear = vis["24"]
contact["visual_24"] = offsets(rear[rear[:, :, 1].max(1) < rear[:, :, 1].min()+.08], -1)
for key, pair in contact.items():
    if key not in ("apron_top", "threshold_top"):
        assert pair[1] < 0, (key, pair)
assert .03 < contact["apron_top"][0] <= contact["apron_top"][1] < .04
posts = []
for name in ("17", "18", "19", "20", "21"):
    pts = np.unique(vis[name].reshape(-1, 3), axis=0)
    i, j = tree.query(sh.points(pts[:, [0, 2]]), predicate="intersects")
    diff = pts[i, 1]-level(walk[j], pts[i][:, [0, 2]])
    posts.extend(diff[(diff < -.16) & (diff > -.18)])
assert len(posts) == 46*8
contact["post_base_points"] = len(posts)
contact["post_base"] = [min(posts), max(posts)]
report["walk_offsets_m"] = contact
drive = project(vis["14"])
barriers = project(solid)
ends = [point(4.64, v, 0)[[0, 2]] for v in (-15.3, -5.55)]
line = sh.LineString(ends)
strip = line.buffer(.35)
surface = sh.union_all([road, shoulder, drive])
assert surface.covers(strip) and barriers.distance(line) > .35 and barriers.disjoint(shoulder)
overlap = {}
for key, tris in vis.items():
    xz = sh.polygons(tris[:, :, [0, 2]])
    hit = sh.intersects(xz, shoulder)
    if hit.any():
        overlap[key] = project(tris[hit]).intersection(shoulder).area
assert set(overlap) == {"14", "22", "26"}
report["visual_shoulder_projection_m2"] = overlap
assert drive.disjoint(road) and drive.intersection(shoulder).area > 0
cover, = tree.query(strip, predicate="covered_by")
a, b, d = walk[cover]
normal = geo.unit(np.cross(b-a, d-a))
report["approach"] = dict(radius_skin=.35, length=line.length, clearance=line.distance(barriers),
                          slope_deg=math.degrees(math.acos(abs(normal[1]))),
                          ends_xyz=[[x, level(walk[[cover]], [np.array([x,z])])[0], z] for x,z in ends],
                          road_gap=drive.distance(road), shoulder_overlap_m2=drive.intersection(shoulder).area,
                          shoulder_overlap_axis_m=line.intersection(drive).intersection(shoulder).length,
                          solid_shoulder_gap=barriers.distance(shoulder), uncovered_m2=strip.difference(surface).area)
eye = np.array(item["front_eye"])
delta = np.array(item["target"])-eye
heights = {k:eye_height(district, poses[k]["eye"]) for k in ("front", "east", "side", "detail")}
assert max(abs(h-1.72) for h in heights.values()) < .001
assert abs(eye_height(district, origin)) < 1e-5
report["camera"] = dict(eye=eye.tolist(), target=item["target"], walk_y=eye[1]-heights["front"],
                        offsets=heights, correction=None, size=poses["front"]["size"],
                        yaw_deg=math.degrees(math.atan2(delta[0], delta[2])),
                        pitch_down_deg=math.degrees(math.atan2(-delta[1], math.hypot(delta[0], delta[2]))))


def first(tris, start, direction, limit):
    a, b, d = tris.transpose(1, 0, 2)
    r, t, w = b-a, d-a, start-a
    h, q = np.cross(direction, t), np.cross(w, r)
    dot = lambda x, y: np.sum(x*y, axis=1)
    det = dot(r, h)
    inv = np.divide(1., det, out=np.zeros_like(det), where=det > 1e-10)
    u, v, dist = dot(w, h)*inv, dot(direction, q)*inv, dot(t, q)*inv
    valid = (u >= 0) & (v >= 0) & (u+v <= 1) & (dist > 0) & (dist <= limit)
    if valid.any():
        distance = float(dist[valid].min())
        return dict(m=distance, xyz=(start+distance*direction).tolist())


aim = first(visual, eye, geo.unit(delta), np.linalg.norm(delta))
assert aim and aim == first(vis["03"], eye, geo.unit(delta), np.linalg.norm(delta))
report["camera"]["first_visual_sash"] = aim
report["rays"] = {}
for name, begin, end, surface_id, collider in (
    ("roof", (-.3, 0, 8), (-.3, 0, -1), "08", "Masonry"),
    ("wall", (-3.55, -6.25, 1.8), (-3.55, -4.4, 1.8), "02", "Masonry"),
    ("gate", (4.54, -7, 1.51), (4.54, -4, 1.51), "13", "Gate"),
    ("wicket", (2.76, -7, 1.48), (2.76, -4, 1.48), "13", "Wicket"),
    ("threshold", (4.6, -5.2, .411), (4.6, -4.2, .411), "13", "Threshold"),
    ("approach", (4.64, -12.14, 1.7), (4.64, -5.13, 1.7), None, None),
    ("behind", (4.64, -4.45, 1.7), (4.64, 4, 1.7), None, None)):
    start = point(*begin)
    step = point(*end)-start
    length = float(np.linalg.norm(step))
    direction = step/length
    ray = dict(origin=start.tolist(), direction=direction.tolist(), limit=length)
    for field, tris, parts, label in (("visual", visual, vis, surface_id), ("solid", solid, col, collider)):
        hit = first(tris, start, direction, length)
        if label:
            assert hit and hit == first(parts[label], start, direction, length), (name, field, hit)
            hit["group"] = label
        else:
            assert hit is None, (name, field, hit)
        ray[field] = hit
    if name in ("gate", "wicket"):
        assert first(np.vstack([v for k,v in col.items() if k != collider]), start, direction, length) is None
    report["rays"][name] = ray

if len(sys.argv) == 4:
    if report != read(Path(sys.argv[3])):
        raise SystemExit("Replay differs from pinned findings")
    print("PASS Q15-273447653 / both bakes, maps, walk, contacts, approach, rays and hashes")
else:
    print(json.dumps(report, sort_keys=True, allow_nan=False, indent=1))
