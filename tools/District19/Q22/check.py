"""Offline Q22 parcel preflight. Run with -B BASE MODEL16/Q22 NEW_STAGE."""
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import struct
import sys
from collections import Counter

for key in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ[key] = "1"
import numpy as np
import shapely as sh
from PIL import Image

if not __debug__:
    raise RuntimeError("Assertions required")
base, src, stage = [Path(a).resolve() for a in sys.argv[1:]]
if any(stage.is_relative_to(p) for p in (src, base)):
    raise ValueError("Use a new scratch directory outside both inputs")
sys.path.insert(0, str(base / "tools/District15"))
import geometry as geo
from common import read, sha, QUARTERS as q, STREAM as stream
from probe import load_part

key = "Q22-274846127"
feature = "274846127"
pins = {"placement.json": "d6d4bdb0a3bd9b0207d041bbd8efbde916cf7fa75e4dce890f94e5617eed08a3",
        key+".blend": "2d9b41de93ae744c6664bd44f6727fbc8b07e2fa69d8f149573461627c1823f9",
        key+".glb": "c1fcc5c6439073f49d6e3314b21769497cdae2e9d8ca844ff616e10865b64b31",
        key+"-solid.glb": "523e4f92c413775deb8604b270acd3e960491f7f9a083a623ccb487ec8fb2fb2"}
assert all(sha(src / k) == v for k, v in pins.items())
assert pins["placement.json"] in (src/"READY.txt").read_text("utf-8-sig")
record = read(src/"placement.json")
item, = record["objects"]
origin = np.array(item["world_xyz"])
assert (record["cell"], item["id"], item["epoch"], item["status"], item["address"]) == (
    "Q22", key, "2014-09", "review", "30 Kuybysheva")
assert origin.tolist() == [-1919.75, 22., -597.5] and item["yaw"] == 0
assert item["replace"] == [feature] and item["feature"] == feature
stage.mkdir()
geo.TARGET = stage / "Details"
report = {"base": "308c627be6149702612258d82ec5e3fb83acad2b", "source_sha256": pins,
          "origin_m": origin.tolist(), "yaw": 0, "epoch": item["epoch"], "id": key}
buildings = src.parents[1] / "Q22/mapped_buildings.csv"
for name in ("READY.txt", "materials.json", "cameras.json", "evidence.md"):
    pins[name] = sha(src/name)
pins["../../Q22/mapped_buildings.csv"] = sha(buildings)
catalog = read(src/"materials.json")
district = read(q/"district.json")
tile = read(q/"q22_override.json")
part, = tile["modules"]
assert district["cells"].count("Q22") == 1 and not tile["house_ids"]
assert part["cache"] == tile["terrain"] == "q22_ground.bytes"
assert part["origin_world"] == [-1819, 22, -656]
ground_file = q/part["cache"]
assert sha(ground_file) == "e78a54f44e6f8fb99604860963b37f51fc1ab35ab51b6c351f042e3cb54c1a66"
inputs = [ground_file, q/"district.json", q/"q22_override.json",
          *[base/"tools/District15"/f for f in ("geometry.py","probe.py","common.py")],
          *[base/"Assets/Scripts/Tavda"/f for f in ("TavdaParcels.cs","TavdaStudies.cs")]]
report["base_sha256"] = {p.relative_to(base).as_posix(): sha(p) for p in inputs}
parcel = {k:item[k] for k in ("id","address","epoch","world_xyz","front_eye","target")}
parcel.update(cell="Q22", frame=0)
leaves = {"Gold", "Canopy", "LimeLeaf"}


def project(tris):
    polys = sh.polygons(tris[:,:,[0,2]])
    return sh.union_all(polys[sh.area(polys) > 1e-11])


def bake(field, count, expected_sha):
    solid = field == "collision"
    path = src/item[field]
    mesh = geo.bake(path, key+("-solid" if solid else ""), "collision" if solid else "building")
    assert mesh["triangles"] == count and mesh["sha256"] == expected_sha
    assert not mesh["opposed"] and not mesh["degenerate"]
    raw = (geo.TARGET/mesh["file"]).read_bytes()
    magic, n, ni, nm = struct.unpack_from("<4sIII", raw)
    assert (magic,n,ni,nm) == (b"TVD1",mesh["vertices"],3*count,len(mesh["materials"]))
    assert len(raw) == 16+36*n+4*ni
    v = np.frombuffer(raw, geo.LAYOUT, n, 16)
    idx = np.frombuffer(raw, "<u4", ni, 16+36*n).reshape(-1,3)
    assert idx.max() < n and sum(m["indices"] for m in mesh["materials"]) == ni
    xyz = v["pos"].astype(float)+origin
    assert np.isfinite(v["uv"]).all() and np.isfinite(xyz).all()
    lo, hi = xyz.min(0), xyz.max(0)
    assert lo[0] >= -1969 and hi[0] < -1669 and lo[2] >= -806 and hi[2] < -506
    tris = xyz[idx]
    a,b,c = tris.transpose(1,0,2)
    cross = np.cross(b-a,c-a)
    dots = np.einsum("ij,ij->i",geo.unit(cross),v["norm"][idx].mean(1,dtype=float))
    assert dots.min() > .999
    doc = geo.GLB(path)
    groups = {}
    start = 0
    # These GLBs contain a flat identity scene. TVD1 groups indices by material.
    for i in doc.j["scenes"][0]["nodes"]:
        node = doc.j["nodes"][i]
        assert np.array_equal(geo.pose(node),np.eye(4)) and "children" not in node
        faces = []
        for prim in doc.j["meshes"][node["mesh"]]["primitives"]:
            pos = doc.array(prim["attributes"]["POSITION"])
            assert np.array_equal(v["pos"][start:start+len(pos)],pos)
            faces.append(xyz[start+doc.array(prim["indices"]).astype(int).reshape(-1,3)])
            start += len(pos)
        tr = np.concatenate(faces)
        groups[node["name"]] = tr
        if solid:
            edges = Counter((tuple(x),tuple(y)) for f in tr for x,y in zip(f,np.roll(f,-1,axis=0)))
            assert all(k == 1 and edges[y,x] == 1 for (x,y),k in edges.items())
            a,b,c = (tr-origin).transpose(1,0,2)
            assert np.einsum("ij,ij->",a,np.cross(b,c)) > 0
    assert start == n and sum(map(len,groups.values())) == len(tris)
    if solid:
        assert nm == 1 and mesh["materials"][0]["name"] == "Collision"
    else:
        mats = {m["name"]:m for m in mesh["materials"]}
        assert set(mats) == set(catalog)
        for name,m in mats.items():
            leaf = m["leaf"] = name in leaves
            assert m["both"] == leaf and m["cutoff"] == (.46 if leaf else 0)
            for k,ext in (("albedo",".png"),("normal","_n.png")):
                dest = geo.TARGET/"Textures"/m[k]
                assert sha(dest)[:24]+".bytes" == m[k]
                with Image.open(dest) as out, Image.open(src/"maps"/(name+ext)) as original:
                    assert np.array_equal(np.asarray(out.convert("RGBA")),np.asarray(original.convert("RGBA")))
            assert abs(m["rough"]-catalog[name]["roughness"]) < 1e-5
            assert abs(m["metallic"]-catalog[name]["metallic"]) < 1e-5
        # G01 is the only Clay batch. Do not present a later soil trace as 2014.
        assert len(groups["22 G01 | two-date soil overlap, 2014 extent unknown"]) == 6
        assert mats["Clay"]["indices"] == 18 and catalog["Clay"]["scale_m"] == catalog["Turf"]["scale_m"]
        mats["Clay"].update(mats["Turf"],name="G01 provisional turf",indices=18)
    parcel[field] = mesh
    report[field] = dict(tvd1_sha256=mesh["sha256"],vertices=n,triangles=count,materials=nm,
                         min_signed_dot=float(dots.min()),world_bounds=[lo.tolist(),hi.tolist()],
                         nodes=len(groups),opposed=0,degenerate=0)
    return tris,groups


visual, vg = bake("glb",53436,"2115a230cc8c3d7b00ed8418ba1aae9c9ad62b3b79a48da0ac309f74a60f0dd1")
solid, sg = bake("collision",348,"680d5051b821513ce5d6c7c4399958736c2605dc7d052ab0bfcd485f5098d1ff")
report["surface"] = dict(leaf_masks=sorted(leaves),cutoff=.46,checked_visual_maps=52,
                         G01="Clay to provisional Turf, 18 indices, metadata only")

# Resolve ownership from the loaded content, separately from OSM attribution.
files = sorted(stream.rglob("*.json"))
assert all(feature.encode() not in p.read_bytes() for p in files)
modules = []
for cell in district["cells"]:
    manifest = read(q/(cell.lower()+"_override.json"))
    for m in manifest["modules"]:
        modules.append((q/m["cache"],m["origin_world"]))
for folder, name, field in (("Details","index","parts"),("Kirova","sites","modules"),("East","index","parts")):
    for m in read(stream/folder/(name+".json"))[field]:
        modules.append((stream/folder/(m.get("cache") or m["file"]),m.get("origin_world") or m["origin"]))
bounds = sh.box(*np.array(report["glb"]["world_bounds"])[:,[0,2]].ravel())
overlap = []
distances = []
for p, offset in modules:
    vertices, batches = load_part(p)
    xz = (vertices[:,:3]+offset)[:,[0,2]]
    gap = bounds.distance(sh.box(*xz.min(0),*xz.max(0)))
    if gap == 0:
        overlap.append(p.name)
    else:
        distances.append((gap,p.name))
assert overlap == ["q22_ground.bytes"]
details = read(stream/"Details/index.json")["objects"]
parcels = read(stream/"Details/parcels.json")["objects"]+[read(stream/"Details/fire59.json")]
for obj in details+parcels:
    for k in ("mesh","glb","collision"):
        if k not in obj:
            continue
        bb = np.array([obj[k]["low"],obj[k]["high"]])[:,[0,2]]
        radius = np.linalg.norm(np.max(abs(bb),axis=0))
        pos = np.array(obj.get("origin") or obj["world_xyz"])[[0,2]]
        assert sh.Point(pos).distance(bounds) > radius
paths = sorted(set(files+[p for p,_ in modules]))
report["district"] = dict(source_replace=item["replace"],effective_replace=[],replaces=0,
    parent="Q22",house_ids=[],overlapping_caches=overlap,modules=len(modules),
    nearest_other_cache_bounds_m=min(distances),details=len(details),parcels_and_fire=len(parcels),
    scan_sha256=hashlib.sha256("".join(p.relative_to(base).as_posix()+" "+sha(p)+"\n" for p in paths).encode()).hexdigest())
v, batches = load_part(ground_file)
xyz = v[:,:3]+part["origin_world"]
layers = {k:xyz[faces] for k,_,faces in batches}
road = sh.union_all([project(t) for k,t in layers.items() if k!="terrain_grass"])
ground = np.concatenate(list(layers.values()))
walk = (np.array(district["walk_vertices"])+district["origin_world"])[
    np.array(district["walk_triangles"]).reshape(-1,3)]
walk = walk[(walk[:,:,0].min(1)<-1880)&(walk[:,:,0].max(1)>-1950)&
            (walk[:,:,2].min(1)<-560)&(walk[:,:,2].max(1)>-640)]


def height(x,z,surface=walk):
    a,b,c = surface.transpose(1,0,2)
    u,v,d = b-a,c-a,[x,0,z]-a
    det = u[:,0]*v[:,2]-u[:,2]*v[:,0]
    with np.errstate(divide="ignore",invalid="ignore"):
        r = (d[:,0]*v[:,2]-d[:,2]*v[:,0])/det
        t = (d[:,2]*u[:,0]-d[:,0]*u[:,2])/det
    mask = (r>=-1e-7)&(t>=-1e-7)&(r+t<=1.0000001)
    levels = a[mask,1]+r[mask]*u[mask,1]+t[mask]*v[mask,1]
    assert len(levels) and np.ptp(levels)<.001
    return float(levels.mean())


foot = sh.union_all([project(sg["SOLID "+k]) for k in ("House","Link","Garage closed","Shed")])
sol = project(solid)
with buildings.open(encoding="utf-8-sig") as f:
    rows = list(csv.DictReader(f))
mapped = {r["way"]:sh.from_wkt(r["outline_xz_wkt"]) for r in rows}
target = mapped.pop(feature)
center = np.mean(target.exterior.coords[:-1],axis=0)
assert -1969 <= center[0] < -1669 and -806 <= center[1] < -506
assert foot.intersects(target) and sol.disjoint(road)
assert next(r for r in rows if r["way"]==feature)["number_source"] == "30"
# Conservative hull per node for mapped neighbors, all visual triangles for road overlap.
other = sh.union_all(list(mapped.values()))
hulls = {k:sh.MultiPoint(t.reshape(-1,3)[:,[0,2]]).convex_hull for k,t in vg.items()}
assert foot.convex_hull.disjoint(other) and sol.disjoint(other)
near = lambda shape: min((shape.distance(p),k) for k,p in mapped.items())
visual_conflicts = {k:[i for i,p in mapped.items() if h.intersects(p)]
                    for k,h in hulls.items() if h.intersects(other)}
road_hits = {k:project(vg[k]).intersection(road).area for k,h in hulls.items() if h.intersects(road)}
report["footprint"] = dict(center_xz=center.tolist(),mapped_m2=target.area,building_boxes_m2=foot.area,
    shared_m2=foot.intersection(target).area,iou=foot.intersection(target).area/foot.union(target).area,
    other_outlines=len(mapped),nearest_other_building_m=near(foot),nearest_other_solid_m=near(sol),
    nearest_other_visual_hull_m=near(sh.union_all(list(hulls.values()))),visual_hull_contacts=visual_conflicts,
    solid_to_road_m=sol.distance(road),visual_road_intersection_m2=road_hits,
    approach_to_shoulder_m=min(project(vg[k]).distance(road) for k in vg if k[:2] in ("23","24")))
assert not visual_conflicts
core = sh.union_all([project(t) for k,t in layers.items() if k not in ("road_shoulder","terrain_grass")])
shoulder = project(layers["road_shoulder"])
report["footprint"].update(visual_core_clearance_lower_bound_m=min(h.distance(core) for h in hulls.values()),
                           shoulder_contact_area_below_1e_6=all(a<1e-6 for a in road_hits.values()))
assert all(h.disjoint(core) for h in hulls.values())
assert {k[:2] for k in road_hits} == {"23","24"}
for k in road_hits:
    assert project(vg[k]).disjoint(shoulder.buffer(-.000001))
report["footprint"]["shoulder_interior_1um_clear"] = True
report["footprint"]["max_shoulder_vertex_depth_m"] = max(
    float(sh.distance(sh.points(sh.get_coordinates(project(vg[k]).intersection(shoulder))),
                      shoulder.boundary).max()) for k in road_hits)
report["disposition"] = "conditional"
report["open"] = ["Shoulder contact exceeds 1e-6 m2 for layer 23", "OSM footprint mismatch",
                  "Provisional rear, yard, flat collider and narrow joint gaps",
                  "Unity Editor, Player, physical traversal and owner review"]
assert not any("sign" in name.lower() for name in [*vg,*sg,*layers])
context = buildings.with_name("mapped_context.csv")
pins["../../Q22/mapped_context.csv"] = sha(context)
with context.open(encoding="utf-8-sig") as f:
    rows = list(csv.DictReader(f))
assert all("traffic_sign" not in r["tags_source"] for r in rows)
border = sh.from_wkt(next(r["xz_wkt"] for r in rows if r["osm_id"]=="93323517")).boundary
report["context"] = dict(signs="No named sign nodes, ground sign batches or traffic_sign tags in context.",
    paint_201906_distance_m=sol.distance(project(layers["paint_q22_201906"])),
    inactive_fence_93323517_crossings_m={k:project(t).intersection(border).length
                                        for k,t in sg.items() if "Gate" in k},
    neighbor_solid_m={i:sol.distance(mapped[i]) for i in ("274846132","274846097")},
    min_cell_margin_m=bounds.distance(sh.box(-1969,-806,-1669,-506).boundary))
assert all(x>0 for x in report["context"]["inactive_fence_93323517_crossings_m"].values())
deltas = []
report["grade_m"] = {}
for name,tr in {**sg,**vg}.items():
    if name not in sg and name[:2] not in ("21","22","23","24"):
        continue
    pts = np.unique(tr.reshape(-1,3),axis=0)
    if name in sg:
        pts = pts[pts[:,1]<pts[:,1].min()+.0002]
    offsets = []
    for x,y,z in pts:
        level = height(x,z)
        offsets.append(y-level)
        deltas.append(abs(level-height(x,z,ground)))
    report["grade_m"][name] = [min(offsets),max(offsets)]
    if name not in sg:
        assert .003 < min(offsets) <= max(offsets) < .006
    elif "Gate" in name:
        assert .025 < min(offsets) and max(offsets)<.36
    else:
        assert min(offsets) <= 0
report["walk_ground_max_delta_m"] = max(deltas)
assert max(deltas) < .001

angle = math.radians(18)
c,s = math.cos(angle),math.sin(angle)


def point(u,v,y=None):
    x,z = origin[0]+u*c-v*s,origin[2]+u*s+v*c
    return np.array([x,height(x,z) if y is None else y,z])


cams = read(src/"cameras.json")
eye, aim = map(np.array,(item["front_eye"],item["target"]))
assert eye.tolist() == cams["front"]["world_eye"] and aim.tolist() == cams["front"]["world_target"]
levels = {k:y-height(x,z) for k,cam in cams.items() for x,y,z in [cam["world_eye"]]
          if k not in ("overhead","oblique")}
assert max(abs(h-1.72) for h in levels.values()) < .001
direction = geo.unit(aim-eye)
right = np.array([-direction[2],0,direction[0]])
assert (point(17,-6)-eye)@right < 0 < (point(3,-5)-eye)@right
hfov = cams["front"]["fov"]
parcel["verticalFov"] = math.degrees(2*math.atan(math.tan(math.radians(hfov/2))*9/16))
report["camera"] = dict(eye=eye.tolist(),target=aim.tolist(),walk_y=height(eye[0],eye[2]),
    render_y=height(eye[0],eye[2],ground),height_above_walk_m=levels,adjustment_m=0,
    yaw_deg=math.degrees(math.atan2(direction[0],direction[2]))%360,pitch_deg=0,
    horizontal_deg=hfov,vertical_deg_1600x900=parcel["verticalFov"],reflected="garage left, house right")


def first_hit(tri,o,d,limit,front=True):
    a,b,c = tri.transpose(1,0,2)
    u,v,t = b-a,c-a,o-a
    p = np.cross(d,v)
    det = np.einsum("ij,ij->i",p,u)
    valid = (det if front else abs(det)) > 1e-11
    inv = np.divide(1.,det,where=valid,out=np.zeros_like(det))
    h = np.cross(t,u)
    r = np.einsum("ij,ij->i",p,t)*inv
    s = (h@d)*inv
    f = np.einsum("ij,ij->i",h,v)*inv
    mask = valid & (r>=0)&(s>=0)&(s+r<=1)&(f>0)&(f<=limit)
    if mask.any():
        return float(f[mask].min())


def cast(o,end,expected,front=True):
    length = np.linalg.norm(end-o)
    d = (end-o)/length
    row = dict(origin=o.tolist(),direction=d.tolist(),limit_m=float(length))
    for name,tr in (("visual",visual),("collision",solid)):
        dist = first_hit(tr,o,d,length,front)
        assert (dist is None) == (expected is None), (name,o,end,dist,expected)
        row[name] = None if dist is None else dict(distance_m=dist,hit=(o+d*dist).tolist())
        if dist is not None and name=="collision":
            wanted = first_hit(sg["SOLID "+expected],o,d,length,front)
            assert wanted is not None and abs(dist-wanted)<1e-7
            row[name]["node"] = expected
    return row


report["rays"] = {
    "roof":cast(point(2,-1.475,34),point(2,-1.475,21),"House"),
    "front_wall":cast(point(2.2,-8,23.15),point(2.2,-4,23.15),"House"),
    "west_wall":cast(point(-4.7,1.2,22.6),point(-1.04,1.2,22.6),"House"),
    "rear_wall":cast(point(4.3,7.6,22.9),point(4.3,3.76,22.9),"House"),
    "open_entry":cast(point(17.04,-15,23.4),point(17.04,-8.53,23.4),None,False),
    "garage_stop":cast(point(17.24,-15,23.4),point(17.24,-5.7,23.4),"Garage closed"),
    "east_leaf":cast(point(18.32,-12.08,23.1),point(20.12,-12.08,23.1),"20 Gate east"),
    "west_leaf":cast(point(15.85,-12.08,23.1),point(14.12,-12.08,23.1),"20 Gate west"),
    "link_gap":cast(point(14.655,-9,23.4),point(14.655,5,23.4),None,False),
    "shed_gap":cast(point(19.438,-9,23.4),point(19.438,5,23.4),None,False)}
route = [(18.7,-24.7),(17.45,-14.3),(17.1,-11.17),(17.04,-8.53)]
points = [point(*p) for p in route]
for shift in (-1.18,-.64,0,.64,1.18):
    for y in (.18,.8,1.76,2.26):
        path = [point(u+shift,v)+[0,y,0] for u,v in route]
        for a,b in zip(path,path[1:]):
            cast(a,b,None,False)
report["entry"] = dict(ground_xyz=np.array(points).tolist(),clear_segments_each=60,
    post_clear_m=project(sg["SOLID 18 Front west"]).distance(project(sg["SOLID 19 Front east"])),
    center_to_solid_m=sh.LineString(np.array(points)[:,[0,2]]).distance(sol))
assert report["entry"]["post_clear_m"]>3.4 and report["entry"]["center_to_solid_m"]>1.18
assert sha(src/"placement.json")==pins["placement.json"]


def save(path,data):
    path.write_bytes((json.dumps(data,indent=1,allow_nan=False)+"\n").encode())


save(stage/"parcel.json",parcel)
loaded = read(stage/"parcel.json")
assert "replaces" not in loaded and loaded["front_eye"] == item["front_eye"]
assert loaded["collision"]["materials"][0]["indices"] == 3*348
assert {m["name"] for m in loaded["glb"]["materials"] if m["leaf"]} == leaves
assert not any(m["name"] == "Clay" for m in loaded["glb"]["materials"])
report["parcel_sha256"] = sha(stage/"parcel.json")
save(stage/"findings.json",report)
expected = Path(__file__).resolve().parents[3]/"docs/District19/Q22/findings.json"
if expected.exists() and expected.read_bytes()!=(stage/"findings.json").read_bytes():
    raise ValueError("Inputs or outputs changed. Review stage/findings.json before adoption")
print("OFFLINE CHECKS COMPLETE | CONDITIONAL", key, sha(stage/"findings.json"))
