"""Offline K53 candidate. Run with -B from a staging directory. Never writes to the checkout."""
import argparse
import hashlib
import io
import json
import math
from pathlib import Path
import struct
import sys
import tempfile

import numpy as np
from PIL import Image
import shapely as sh

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("base", type=Path)
parser.add_argument("source", type=Path, help="Sealed Model16/K53")
parser.add_argument("overlay", type=Path, help="Revised K53 asset directory")
parser.add_argument("--stage", type=Path, help="Write TVD1 and one parcel record into a NEW directory")
args = parser.parse_args()
base, src, fix = args.base.resolve(), args.source.resolve(), args.overlay.resolve()
assert __debug__, "Run without -O"
sys.path.insert(0, str(base/"tools/District15"))
import geometry
from common import sha, read
from probe import load_part, lots

sa = base/"Assets/StreamingAssets"
q, k = sa/"quarters", sa/"Kirova"
fid, key = 274846187, "K53-274846187"
report = {"base":"308c627be6149702612258d82ec5e3fb83acad2b", "inputs_sha256":{}}
pins = report["inputs_sha256"]


def pin(p):
    for root, prefix in [(src,"source/"), (fix,"overlay/"), (base,"")]:
        if p.is_relative_to(root):
            digest = pins[prefix+p.relative_to(root).as_posix()] = sha(p)
            return digest
    raise ValueError(p)


for p in ("geometry.py","probe.py","common.py"):
    pin(base/"tools/District15"/p)
for p in (q/"district.json", q/"q02_override.json", q/"q01_override.json", k/"sites.json",
          k/"row.bytes", sa/"Details/index.json", base/"tools/Q02/strip.json",
          src/"checks.json", src/"READY.txt", src/"poses.json", src/"finishes.json", src/"evidence.md"):
    pin(p)
seal = read(src/"checks.json")
for f, digest in seal["hashes"].items():
    assert pin((q if f.startswith("q02_") else src)/f) == digest, f
for name, digest in seal["previews"].items():
    assert pin(src/(name+".png")) == digest
assert pin(fix/"placement.json") == sha(src/"placement.json") in (src/"READY.txt").read_text()
place = read(fix/"placement.json")
obj, = place["objects"]
assert (place["cell"],obj["id"],obj["feature"],obj["replace"],obj["yaw"],obj["epoch"],obj["status"]) == (
    "Q02",key,str(fid),[str(fid)],0,"2019-06","review")
origin = np.array(obj["world_xyz"])
assert origin.tolist() == [-1202.7945718,35.4453795,-191.1216507]
pin(fix/obj["blend"])
pin(fix/obj["collision"])
strip = read(base/"tools/Q02/strip.json")
house, = [h for h in strip["houses"] if h["id"] == fid]
corners = np.array(house["points"])
assert house["owner"] == "Q02" and house["num"] == "53"
assert max(abs(corners.mean(0)-origin[::2])) < 1e-7
u = corners[1]-corners[0]
c,s = u/np.linalg.norm(u)
right, back = np.array([c,0,s]), np.array([s,0,-c])


def world(x,y,h=0):
    return origin+x*right+y*back+[0,h,0]


def near(t):
    return t[(t[:,:,0].max(1)>-1240)&(t[:,:,0].min(1)<-1170)&
             (t[:,:,2].max(1)>-215)&(t[:,:,2].min(1)<-155)]


def level(t,p):
    a,b,d = t.transpose(1,0,2)
    e,f = b-a,d-a
    det = e[:,0]*f[:,2]-e[:,2]*f[:,0]
    dx,_,dz = (p-a).T
    i = (dx*f[:,2]-dz*f[:,0])/det
    j = (dz*e[:,0]-dx*e[:,2])/det
    ys = (a[:,1]+i*e[:,1]+j*f[:,1])[(i>=-1e-7)&(j>=-1e-7)&(i+j<=1.0000001)]
    assert len(ys) and np.ptp(ys)<.001
    return float(ys.mean())


district = read(q/"district.json")
walk = near((np.array(district["walk_vertices"])+district["origin_world"])[
    np.array(district["walk_triangles"]).reshape(-1,3)])
assert abs(level(walk,origin)-origin[1]) < 1e-6
poses = read(src/"poses.json")
eye = obj["front_eye"]
assert poses["front"]["eye"] == eye and poses["front"]["target"] == obj["target"]
heights = {n:p["eye"][1]-level(walk,p["eye"]) for n,p in poses.items() if n in ("front","side","east","joinery")}
assert all(abs(heights[n]-1.72)<.001 for n in ("front","side","east"))
report["camera"] = dict(eye=eye,target=obj["target"],height_m=heights,front_correction=None,
                        verticalFov=math.degrees(2*math.atan(18*620/(26*1104))))
report["origin_m"] = origin.tolist()
report["origin_walk_y_m"] = level(walk,origin)

def hull(points):
    return sh.convex_hull(sh.multipoints(points.reshape(-1,3)[:,::2]))


def bake(path, solid, filename):
    meta = geometry.bake(path,filename,"collision" if solid else "building")
    buf = (geometry.TARGET/meta["file"]).read_bytes()
    tag,n,ni,m = struct.unpack_from("<4sIII",buf)
    assert tag == b"TVD1" and ni == 3*meta["triangles"] and m == (1 if solid else 14)
    assert not meta["opposed"] and not meta["degenerate"] and len(buf)==16+36*n+4*ni
    verts = np.frombuffer(buf,geometry.LAYOUT,n,16)
    idx = np.frombuffer(buf,"<u4",ni,16+36*n).reshape(-1,3)
    pts = verts["pos"].astype(float)[idx]
    cross = geometry.unit(np.cross(pts[:,1]-pts[:,0],pts[:,2]-pts[:,0]))
    dot = float((cross[:,None]*verts["norm"][idx]).sum(2).min())
    assert dot > .999 and np.all(verts["color"]==255)
    assert np.isfinite(verts["uv"]).all() and sum(x["indices"] for x in meta["materials"])==ni
    if not solid:
        finishes = read(src/"finishes.json")
        for mat in meta["materials"]:
            name = mat["name"].removeprefix("K53 ")
            assert mat["both"] == (name in ("Blade","Shoot")) and not mat["cutoff"]
            assert abs(mat["rough"]-finishes[name]["rough"])<1e-6
            assert abs(mat["metallic"]-finishes[name]["metal"])<1e-6
            for channel, suffix in [("albedo","color"),("normal","normal")]:
                data = geometry.TARGET/"Textures"/mat[channel]
                assert sha(data)[:24]+".bytes"==mat[channel] and sha(data)==sha(src/"maps"/f"{name}_{suffix}.png")
                with Image.open(data) as image:
                    image.verify()
    else:
        assert not mat_textures(meta) and len(idx)==252
    report[filename] = dict(triangles=len(idx),materials=m,sha256=meta["sha256"],min_signed_dot=dot,
                            bounds_m=[(pts.min((0,1))+origin).tolist(),(pts.max((0,1))+origin).tolist()])
    return meta,pts+origin


def mat_textures(record):
    return {m[k] for m in record["materials"] for k in ("albedo","normal") if m[k]}


def primitives(path):
    doc = geometry.GLB(path)
    groups = {}
    for node in doc.j["nodes"]:
        assert np.array_equal(geometry.pose(node),np.eye(4))
        for pr in doc.j["meshes"][node["mesh"]]["primitives"]:
            xyz = doc.array(pr["attributes"]["POSITION"]).astype(float)
            ids = doc.array(pr["indices"]).reshape(-1,3)
            tri = xyz[ids]
            if path.name.endswith("-solid.glb"):
                assert np.sum(np.cross(tri[:,1],tri[:,2])*tri[:,0])>0
                _,inv = np.unique(xyz,axis=0,return_inverse=True)
                v = inv.reshape(-1)[ids].astype("i8")
                w = np.roll(v,-1,1)
                assert np.array_equal(np.sort((v*len(xyz)+w).ravel()),np.sort((w*len(xyz)+v).ravel()))
            groups.setdefault(node["name"],[]).append(tri+origin)
    return {name:np.concatenate(parts) for name,parts in groups.items()}


def check_pair():
    record = {x:obj[x] for x in ("id","address","epoch","world_xyz","front_eye","target")}
    record.update(cell="Q02",replaces=fid,frame=1,verticalFov=report["camera"]["verticalFov"])
    record["glb"],visual = bake(src/obj["glb"],False,key)
    record["collision"],solid = bake(fix/obj["collision"],True,key+"-solid")
    target = geometry.TARGET
    with tempfile.TemporaryDirectory(dir=Path.cwd()) as tmp:
        geometry.TARGET = Path(tmp)
        _,original = bake(src/obj["collision"],True,"before")
    geometry.TARGET = target
    assert len(mat_textures(record["glb"]))==28 and len(visual)==37250
    assert np.array_equal(solid,np.concatenate(list(primitives(fix/obj["collision"]).values())))
    delta = solid-original
    moved = delta[np.linalg.norm(delta,axis=2)>0]
    assert len(np.unique(original[np.linalg.norm(delta,axis=2)>0],axis=0))==4
    assert np.max(abs(moved+.010*back))<2e-6
    return record,visual,solid,original


# The importer writes textures. Redirect before any material or bake call.
if args.stage:
    stage = args.stage.resolve()
    assert not any(stage.is_relative_to(p) for p in (base,src,fix))
    stage.mkdir(parents=True,exist_ok=False)
    geometry.TARGET = stage
    record,visual,solid,original = check_pair()
else:
    with tempfile.TemporaryDirectory(dir=Path.cwd()) as tmp:
        geometry.TARGET = Path(tmp)
        record,visual,solid,original = check_pair()

nodes = primitives(src/obj["glb"])
colliders = primitives(fix/obj["collision"])
assert len(nodes)==57 and len(colliders)==5
assert max(min(np.linalg.norm(colliders["House"].reshape(-1,3)[:,::2]-p,axis=1)) for p in corners)<.01
plans = [sh.union_all([hull(t) for t in g.values()]) for g in (nodes,colliders)]
assert all(sh.contains(sh.box(-1369,-206,-1069,94),p) for p in plans)
report["gap_m_visual_solid"] = gaps = {}


def clearance(label, shape):
    gaps[label] = [float(p.distance(shape)) for p in plans]
    assert min(gaps[label])>0, (label,gaps[label])


def module(folder,part):
    path = folder/part["cache"]
    pin(path)
    v,groups = load_part(path)
    xyz = v[:,:3]+part["origin_world"]
    return {name:xyz[ix] for name,_,ix in groups}


def surface(t):
    return sh.union_all(sh.polygons(t[:,:,[0,2]]))


manifest = read(q/"q02_override.json")
assert list(map(int,manifest["house_ids"])).count(fid)==1
ground = module(q,next(p for p in manifest["modules"] if p["cache"]==manifest["terrain"]))
terrain = near(np.concatenate(list(ground.values())))
apron = surface(nodes["Apron"])
assert apron.difference(surface(ground["terrain_grass"])).area<1e-7
for m,t in ground.items():
    if m!="terrain_grass":
        area = surface(t)
        clearance(m,area)
        if m in ("paving_asphalt","road_shoulder"):
            report.setdefault("apron_gap_m",{})[m] = apron.distance(area)
skins = np.unique(np.concatenate([nodes[n] for n in ("Pale rear ground","Worn path","Side cover","Apron")]).reshape(-1,3),axis=0)
for label,t in [("terrain",terrain),("walk",walk)]:
    diff = [p[1]-level(t,p) for p in skins]
    report[label+"_skin_offset_m"] = [min(diff),max(diff)]
    assert max(abs(np.array(diff)-.013)) < 1e-5
for n in ("Embedded concrete","West line estimated","East line estimated","Gate posts","F01","F02"):
    assert min(p[1]-level(walk,p) for p in np.unique(nodes[n].reshape(-1,3),axis=0)) < 0, n

sites = read(k/"sites.json")
prior, = [p for p in sites["sites"] if p["feature"]==fid]
assert prior["label"]=="53"
assert not any(x["feature"]==fid for x in read(sa/"Details/index.json")["selectors"])
for part in sites["modules"]:
    t = np.concatenate(list(module(k,part).values()))
    clearance("Kirova/"+part["cache"],surface(t))
for part in read(q/"q01_override.json")["modules"]:
    if part["cache"] in ("q01_vegetation.bytes","q01_static_details.bytes"):
        t = near(np.concatenate(list(module(q,part).values())))
        clearance("Q01/"+part["cache"],surface(t))
clearance("point55",sh.Point(strip["point55"]))

# Decode the same indices and yaw as ReadLot. Retain every neighbouring root.
others,old,old_count = {},{},0
for feature,group,part,mat,is_solid,n,xyz,raw in lots(sa):
    if feature!=fid:
        others.setdefault(feature,[]).append(hull(xyz))
    else:
        old_count += n
        if is_solid:
            ix = np.frombuffer(raw,"<i4",3*n,len(raw)-12*n).reshape(-1,3)
            old[part] = xyz[ix]
assert old_count==prior["triangles"]==76312 and len(old)==9 and len(others)==17
for feature,pieces in others.items():
    shape = sh.union_all(pieces)
    if feature in (274846179,274846200,274846201):
        clearance(str(feature),shape)
    else:
        assert all(p.disjoint(shape) for p in plans)
prior_solid = np.concatenate(list(old.values()))
report["switch"] = dict(parent="Q02/Kirova mixed dates",remove_root="Q02 274846187",add_root=key,
                        replaces=fid,frame=1,epoch="2019-06",prior_shapes=list(old),prior_triangles=old_count,
                        new_colliders=1,keep_modules=[p["cache"] for p in sites["modules"]])


def hit(t,p,d,limit):
    # One-sided ray matching exterior queries with backface hits disabled.
    a,b,c = t.transpose(1,0,2)
    e,f = b-a,c-a
    h = np.cross(d,f)
    det = (e*h).sum(1)
    good = det>1e-12
    det[~good] = 1
    r = p-a
    k = np.cross(r,e)
    u,v,w = (r*h).sum(1)/det,(k*d).sum(1)/det,(k*f).sum(1)/det
    hits = w[good&(u>=-1e-8)&(v>=-1e-8)&(u+v<=1.00000001)&(w>0)&(w<=limit)]
    return float(hits.min()) if len(hits) else None


def probe(name,p,d,length,want,see=None):
    new,previous = [hit(t,p,d,length) for t in (solid,prior_solid)]
    r = dict(origin=p.tolist(),direction=d.tolist(),length=length,old_m=previous,new_m=new)
    if see is not None:
        r["visual_m"] = hit(visual,p,d,length)
        assert (r["visual_m"] is not None)==see, (name,r)
    assert (new is not None)==want,(name,r)
    report.setdefault("rays",{})[name] = r
    return r


for name,x in [("west_post",5.546),("west_leaf",6.4),("latch",7.656),("east_leaf",8.91),
               ("east_post",9.766),("red_return",12.1),("wall",-1)]:
    r = probe(name,world(x,-12,1.22),back,8,True,True)
    assert 6.3<r["new_m"]<6.7
for x in np.linspace(5.487,9.825,39):
    assert abs(hit(solid,world(x,-12,1.22),back,8)-6.3394)<1e-5
for x in (4.86,5.13,5.36,5.481):
    assert hit(solid,world(x,-12,1.22),back,20) is None
probe("post_gap",world(5.13,-12,1.22),back,20,False,False)
probe("approach",world(7.656,-17,1.22),back,11,False,False)
probe("inner_lane",world(7.656,-4.83,1.22),back,16,False,False)
for side,x,d in [("west",-9,right),("east",16,-right)]:
    r = probe(side,world(x,4,1.22),d,3,True,True)
    assert r["old_m"] is None
pole = old["Concrete service pole"].reshape(-1,3)
station = (pole.min(0)+pole.max(0))/2
station[1] = 37
assert probe("old_pole",station-[1,0,0],np.array([1,0,0]),2,False,False)["old_m"] is not None
for name,y in [("corner_front",-5.55),("corner_slit",-5.5281),("corner_side",-5.50)]:
    p = world(14.35,y,1.22)
    r = probe(name,p,-right,.45,True,True)
    r["source_solid_m"] = hit(original,p,-right,.45)
    assert (r["source_solid_m"] is None)==(name=="corner_slit")
    assert abs(r["new_m"]-r["visual_m"])<.002 if name=="corner_slit" else True
report["gate"] = dict(closed_samples=39,gap_clear_samples=4,lateral_gap_m=.7115,
                      axis_xz=world(7.656,-5.5756)[::2].tolist())
report["boundary_xz"] = {name:[world(*p)[::2].tolist() for p in pts] for name,pts in {
    "east":[(14.12,-5.5256),(14.12,12.93)],"west":[(-6.42,-2.157),(-6.865,12.314)]}.items()}
if args.stage:
    (stage/"parcel.json").write_text(json.dumps(record,indent=2)+"\n",encoding="utf8")
print(json.dumps(report,indent=2,allow_nan=False))
