"""Replay Q23 against the pinned district. Run with -B in a writable staging directory."""
import contextlib
import json
import math
import os
from pathlib import Path
import sys
import tempfile

for var in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS"):
    os.environ[var] = "1"
import numpy as np
import shapely as sh
from PIL import Image

if not __debug__ or len(sys.argv) != 3:
    raise SystemExit("python -B check.py BASE MODEL16")
base, model = (Path(arg).resolve() for arg in sys.argv[1:])
src = model / "Q23"
sys.path[:0] = [str(base / "tools" / d) for d in ("District15", "District16")]
import geometry
import parcels
import check_parcels as cp
from common import QUARTERS, STREAM, read, sha, save
from probe import load_part

key = "Q23-274254813"
cells = ("Q23", "Q24", "Q08", "Q09")
pins = read(Path(__file__).with_name("sources.json"))["Q23"]
placement, = read(src/"placement.json")["objects"]
assert placement["id"] == key and placement["epoch"] == "2026-07"
origin = np.array(placement["world_xyz"])
obs = read(src/"observations.json")
rot = np.array(obs["rotation"])
assert np.array_equal(origin[[0, 2]], np.mean(obs["osm_xz"], axis=0))
assert np.allclose(rot @ rot.T, np.eye(2)) and np.linalg.det(rot) > 0
district = read(QUARTERS/"district.json")
assert set(cells) <= set(district["cells"])
assert abs(cp.eye_height(district, origin)) < 1e-6
report = dict(id=key, base="308c627be6149702612258d82ec5e3fb83acad2b", epoch=placement["epoch"],
              world_xyz=origin.tolist(), yaw=0, replace=[], inputs={}, geometry={})
for root, files in [(src, ["READY.txt", "placement.json", "views.json", "observations.json",
                          "materials.json", "evidence.md", "checks.json", *[placement[k] for k in ("blend","glb","collision")]]),
                    (base, ["tools/District15/geometry.py", "tools/District16/parcels.py",
                            "tools/District16/check_parcels.py", "Assets/Scripts/Tavda/TavdaParcels.cs",
                            "Assets/Scripts/Tavda/TavdaStudies.cs", "Assets/Resources/FieldSurface.shader"]),
                    (STREAM, ["quarters/district.json", "Details/index.json"])]:
    report["inputs"].update({f:sha(root/f) for f in files})
views = read(src/"views.json")
for view, digest in read(src/"checks.json")["renders"].items():
    assert sha(src/"renders"/(view+".jpg")) == digest
front = views["front"]
assert front["eye"] == placement["front_eye"] and front["target"] == placement["target"]
w, h = front["resolution"]
vfov = math.degrees(2*math.atan(math.tan(math.radians(front["hfov"]/2))*h/w))
eye = np.array(front["eye"])
height = cp.eye_height(district, eye)
assert abs(height-1.72) < .001 and abs(vfov-pins["verticalFov"]) < 1e-9
report["camera"] = dict(front, verticalFov=vfov, eye_above_walk_m=height,
                        exact_172_eye_y=eye[1]+(1.72-height), move_eye=False)

def normals(t):
    return np.cross(t[:,1]-t[:,0], t[:,2]-t[:,0])

def inspect(row, kind):
    """Use TVD1 indices for every probe. Check closed groups before material batching."""
    solid = kind == "collision"
    t = cp.payload(row, origin)
    g = geometry.GLB(src/placement[kind])
    mats = read(src/"materials.json")
    # Check the actual named PNG assignments even when the collider skips textures.
    for i in range(len(g.j["materials"])):
        m, tint = g.material(i)
        name = m["name"].removeprefix("BZ19 ")
        spec = mats[name]
        assert np.all(tint == 1) and m["cutoff"] == 0
        assert m["both"] == (name in {"Dark","Lime","Willow","Reed"})
        assert abs(spec["metallic"]-m["metallic"]) < 1e-6 and abs(spec["roughness"]-m["rough"]) < 1e-6
        for field, suffix in (("albedo",".png"), ("normal","_n.png")):
            image = geometry.TARGET/"Textures"/m[field]
            assert sha(image) == sha(src/"maps"/(name+suffix))
            with Image.open(image) as im:
                assert im.size == (512,512)
                im.verify()
    names, volumes, dots = [], [], []
    chunks = iter(g.meshes())
    for n in g.j["scenes"][g.j.get("scene",0)]["nodes"]:
        node = g.j["nodes"][n]
        assert "children" not in node
        faces = []
        for _ in g.j["meshes"][node["mesh"]]["primitives"]:
            mat, v, idx = next(chunks)
            p = v["pos"][idx].astype(float)
            dots.append(np.einsum("ij,ikj->ik",geometry.unit(normals(p)),v["norm"][idx]).min())
            if not mat["both"]:
                faces.append(p)
            names.extend([node["name"]]*len(v))
        if faces:
            f = np.concatenate(faces)
            volumes.append(np.einsum("ij,ij->", f[:,0],normals(f))/6)
    assert min(dots) > 0 and min(volumes) > 0 and len(names) == row["vertices"]
    data = (geometry.TARGET/row["file"]).read_bytes()
    ids = np.frombuffer(data, "<u4", offset=16+36*len(names)).reshape(-1,3)
    labels = np.asarray(names)[ids[:,0]]
    assert row["triangles"] == (624 if solid else 144250)
    report["geometry"][kind] = dict(sha256=row["sha256"], triangles=len(t), vertices=len(names),
            materials=len(row["materials"]), embedded_maps=len(g.j["images"]),
            opposed=row["opposed"], degenerate=row["degenerate"], min_corner_dot=min(dots),
            min_closed_group_m3=min(volumes), low=t.min((0,1)).tolist(), high=t.max((0,1)).tolist())
    return t, labels

with tempfile.TemporaryDirectory(dir=Path.cwd()) as tmp:
    # Isolate both writes made by parcels.build and the importer texture cache.
    parcels.ROOT = parcels.STREAM = Path(tmp)
    cp.DETAILS = geometry.TARGET = Path(tmp)/"Details"
    save(Path(tmp)/"docs/District16/sources.json", {"Q23": pins})
    with contextlib.redirect_stdout(sys.stderr):
        parcels.build(model)
    obj, = read(cp.DETAILS/"parcels.json")["objects"]
    assert obj["id"] == key and obj["verticalFov"] == vfov and "replaces" not in obj
    vis, vn = inspect(obj["glb"], "glb")
    col, cn = inspect(obj["collision"], "collision")
    images = {m[k] for m in obj["glb"]["materials"] for k in ("albedo","normal")}
    assert images == {p.name for p in (geometry.TARGET/"Textures").glob("*.bytes")}
    assert len(images) == 43 and sha(src/"maps/Lace_n.png") == sha(src/"maps/Shade_n.png")
    report["unique_textures"] = len(images)

def projected(t):
    # Keep vertical walls as segments.
    return sh.convex_hull(sh.polygons(t[:,:,[0,2]]))

def gap(other, tree):
    # Convex hull distances give lower bounds. Only contenders need an exact query.
    lower = sh.distance(hulls[tree], other)
    order = np.argsort(lower)
    best = math.inf
    for i in order:
        if lower[i] >= best:
            break
        best = min(best, other[i].distance(tree.geometries[tree.nearest(other[i])]))
    return best

trees = [sh.STRtree(projected(t)) for t in (vis,col)]
hulls = {tree: sh.convex_hull(sh.multipoints(t.reshape(-1,3)[:,[0,2]]))
         for tree,t in zip(trees,(vis,col))}
gaps = report["clearances_xz_m_visual_solid"] = {}
surfaces = {}
tiles = {}
def previous(name,t):
    gaps[name] = [gap(projected(t), tree) for tree in trees]
    assert min(gaps[name]) > 0, name

for cell in cells:
    path = QUARTERS/(cell.lower()+"_override.json")
    manifest = read(path)
    report["inputs"][path.name] = sha(path)
    assert 274254813 not in list(map(int,manifest["house_ids"]))
    if cell == "Q23":
        assert manifest["house_ids"] == [274254811]
    b = manifest["bounds"]
    tiles[cell] = sh.box(b["min_x"], b["min_z"], b["max_x"], b["max_z"])
    for part in manifest["modules"]:
        name = part["cache"]
        v, groups = load_part(QUARTERS/name)
        xyz = v[:,:3]+part["origin_world"]
        report["inputs"][name] = sha(QUARTERS/name)
        if name == manifest["terrain"]:
            assert report["inputs"][name] == read(src/"checks.json")["heights"][str(int(cell[1:]))]
            for material, _, ids in groups:
                if material != "terrain_grass":
                    surfaces.setdefault(material, []).append(xyz[ids])
        else:
            previous(name,xyz[np.concatenate([ids for _,_,ids in groups])])
assert tiles["Q23"].contains(sh.Point(origin[[0,2]]))
union = sh.union_all(list(tiles.values()))
for t in (vis,col):
    hull = sh.MultiPoint(np.unique(t.reshape(-1,3)[:,[0,2]],axis=0)).convex_hull
    assert union.covers(hull)
    assert all(sh.contains_xy(tile,t[:,:,0],t[:,:,2]).any() for tile in tiles.values())
for item in read(STREAM/"Details/index.json")["objects"]:
    if item["owner"] == "Q23":
        assert item["yaw"] == 0 and item["mode"] == "district" and not item["solid"]
        for mesh in (item["mesh"], item["mesh"]["lower"]):
            path = STREAM/"Details"/mesh["file"]
            assert sha(path) == mesh["sha256"]
            report["inputs"][path.name] = mesh["sha256"]
            raw = path.read_bytes()
            n = mesh["vertices"]
            xyz = np.ndarray((n,3),"<f4",raw,16,(36,4))+item["origin"]
            previous(path.name,xyz[np.frombuffer(raw,"<u4",offset=16+36*n).reshape(-1,3)])
assert {"Q23-T01.bytes","Q23-T02.bytes","Q23-T01-LOD1.bytes","Q23-T02-LOD1.bytes",
        "q23_house.bytes","q23_trees.bytes","q23_yard.bytes","q23_soil.bytes"} <= gaps.keys()
for name, groups in surfaces.items():
    shape = projected(np.concatenate(groups))
    gaps[name] = [gap(shape, tree) for tree in trees]
    assert gaps[name][1] > 0 and (name == "sidewalk_grey" or gaps[name][0] > 0), name

walk = (np.array(district["walk_vertices"])+district["origin_world"])[
    np.array(district["walk_triangles"]).reshape(-1,3)]
floor = sh.STRtree(projected(walk))

def levels(t,xz):
    n = normals(t)
    return t[:,0,1] + ((t[:,0,[0,2]]-xz)*n[:,[0,2]]).sum(1)/n[:,1]

def offsets(t):
    # Include terrain breaks inside each base face, not just its corners.
    polys = projected(t)
    a,b = floor.query(polys,predicate="intersects")
    points,k = sh.get_coordinates(sh.intersection(polys[a],floor.geometries[b]),return_index=True)
    assert len(np.unique(a[k])) == len(t)
    y = levels(t[a[k]],points)
    return y-levels(walk[b[k]],points), np.column_stack((points[:,0],y,points[:,1]))

def bottoms(t):
    n = normals(t)
    return n[:,1] < -.5*np.linalg.norm(n,axis=1)

contacts = report["base_minus_walk_m"] = {}
for t, labels in ((col,cn),(vis,vn)):
    mask = bottoms(t)
    for name in sorted(set(labels)):
        if t is vis and not name.endswith(("footing","bearing","posts","Concrete","bole")):
            continue
        d, points = offsets(t[mask & (labels==name)])
        contacts[name] = [float(d.min()),float(d.max())]
        if name in ("COL return posts","H Shadow posts"):
            assert .349 < d.min() <= d.max() < .451
        else:
            assert d.max() < 0, (name,contacts[name])
        if name.startswith("COL F3"):
            report["F3_shallowest_xyz"] = points[d.argmax()].tolist()

sidewalk = sh.union_all(projected(np.concatenate(surfaces["sidewalk_grey"])))
idx = trees[0].query(sidewalk,predicate="intersects")
assert all(s.startswith("V2 ") for s in set(vn[idx]))
overhang = sh.intersection(trees[0].geometries[idx],sidewalk)
xz,k = sh.get_coordinates(overhang,return_index=True)
assert abs(normals(vis[idx])[:,1]).min() > 0
y = levels(vis[idx[k]],xz)
a,b = floor.query(overhang,predicate="intersects")
assert np.max(np.abs(walk[b,:,1]-origin[1])) < 1e-8
i = y.argmin()
report["V2_over_path"] = dict(area_m2=sh.union_all(overhang).area,
        min_xyz=[xz[i,0],y[i],xz[i,1]], height_m=y[i]-origin[1])
assert y[i]-origin[1] > 3.24

def site(u,v,h):
    x,z = origin[[0,2]]+np.array([u,v])@rot
    return np.array([x,origin[1]+h,z])

def cast(t, labels, start, direction, limit):
    """Nearest front face along a metric ray, including triangle edges."""
    a,b,c = t.transpose(1,0,2)
    p = np.cross(direction,c-a)
    dot = lambda x,y: np.einsum("ij,ij->i",x,y)
    det = dot(b-a,p)
    q = np.cross(start-a,b-a)
    u,v = dot(start-a,p), q@direction
    along = dot(c-a,q)
    k = np.flatnonzero((det>1e-12) & (u>=-1e-11) & (v>=-1e-11) & (u+v<=det+1e-11)
                       & (along>=0) & (along<=limit*det))
    if not len(k):
        return None
    i = k[np.argmin(along[k]/det[k])]
    return [str(labels[i]),float(along[i]/det[i])]

forward = np.array([rot[0,0],0.,rot[0,1]])
down = np.array([0.,-1.,0.])
rays = report["probes"] = {}
for label, u, v, h, expected in [
    ("F1",-8,-5,1,"COL F1"), ("F2",-8,6,1,"COL F2"),
    ("north",-8,-10,1,"COL A1"), ("return",-5.8,2.2,1.51,"COL H Shaded"),
    ("post1",-5.8,1.44,1.51,"COL return posts"), ("post2",-5.8,3.1,1.51,"COL return posts"),
    ("W1",-5.8,-4.08,2,"COL front"), ("W2",-5.8,-1.06,2,"COL front"),
    ("pole",-13.3,12.27,1.51,"COL U1"), ("bole",-6.02,9.87,1.51,"COL V2"),
    ("roof",0,-2.4,10,"COL H Main"), ("deck",-4.35,2.2,2,"COL return deck")]:
    start = site(u,v,h)
    direction = down if label in ("roof","deck") else forward
    solid = cast(col,cn,start,direction,12)
    visual = cast(vis,vn,start,direction,12)
    assert solid and solid[0].startswith(expected) and visual, (label,visual,solid)
    rays[label] = dict(start=start.tolist(),dir=direction.tolist(),visual=visual,solid=solid)
for k in ("W1","W2"):
    assert rays[k]["visual"][0] == k+" pale blind"
assert rays["return"]["solid"][1] > max(rays[p]["solid"][1] for p in ("post1","post2"))+.8
sheet = [cast(col,cn,site(-8,v,h),forward,3) for v in np.linspace(-8.31,10.91,193) for h in (.22,1.,1.59)]
north = [cast(col,cn,site(-8,v,1),forward,3) for v in np.linspace(-12.7,-8.6,23)]
assert all(hit and hit[0].startswith(("COL F1","COL F2")) for hit in sheet)
assert all(hit and hit[0]=="COL A1 Near" and 2.1 < hit[1] < 3 for hit in north)
report["sweeps"] = dict(sheet_hits=len(sheet),north_clear_2_1m=len(north),
                         north_A1_min_m=min(hit[1] for hit in north))
print(json.dumps(report,indent=1,allow_nan=False))
