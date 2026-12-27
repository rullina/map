"""Read-only Q22 road contact and negative controls. Run with -B BASE STAGE."""
import json
import os
from pathlib import Path
import sys

for name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[name] = "1"
if not __debug__:
    raise RuntimeError("Run without -O")
import numpy as np
import shapely as sh

base, stage = map(Path, sys.argv[1:])
sys.path.insert(0, str(base / "tools/District15"))
from common import read, sha, QUARTERS
from probe import load_part
from geometry import LAYOUT

assert sha(stage/"findings.json") == "083e0ee341363287372932c7f44a3b87bf1928126324529ef4239a51cd12bd7e"
ref = read(stage/"findings.json")
for name, digest in ref["base_sha256"].items():
    assert sha(base/name) == digest, name
assert sha(stage/"parcel.json") == ref["parcel_sha256"]
row = read(stage/"parcel.json")
assert "replaces" not in row and row["world_xyz"] == ref["origin_m"]
tile = read(QUARTERS/"q22_override.json")
part, = tile["modules"]
ground, batches = load_part(QUARTERS/part["cache"])


def payload(field):
    mesh = row[field]
    file = stage/"Details"/mesh["file"]
    assert sha(file) == ref[field]["tvd1_sha256"]
    data = file.read_bytes()
    n = mesh["vertices"]
    verts = np.frombuffer(data, LAYOUT, n, 16)["pos"]
    indices = np.frombuffer(data, "<u4", offset=16+36*n)
    start = 0
    groups = {}
    for mat in mesh["materials"]:
        stop = start+mat["indices"]
        groups[mat["name"]] = indices[start:stop].reshape(-1,3)
        start = stop
    assert start == len(indices)
    return verts, groups


def outline(t):
    p = sh.polygons(t[:,:,[0,2]])
    return sh.union_all(p[sh.area(p)>1e-11])


v, visual = payload("glb")
s, collision = payload("collision")
assert len(visual["Ruts"]) == 106 and set(collision) == {"Collision"}


def measure(dtype, dz=0.0):
    # Change only the candidate's world Z in memory for a negative control.
    offset = np.array(row["world_xyz"],dtype=dtype)
    offset[2] += dz
    ground_xyz = (ground[:,:3]+np.array(part["origin_world"],dtype=dtype)).astype(float)
    layers = {k:outline(ground_xyz[idx]) for k,_,idx in batches if k != "terrain_grass"}
    shoulder = layers.pop("road_shoulder")
    core = sh.union_all(list(layers.values()))
    xyz = (v+offset).astype(float)
    apron = outline(xyz[visual["Ruts"]])
    solid = outline((s+offset).astype(float)[collision["Collision"]])
    extra = []
    for name, idx in visual.items():
        if name=="Ruts":
            continue
        pts = xyz[idx.ravel()][:,[0,2]]
        hull = sh.MultiPoint(pts).convex_hull
        if hull.intersects(shoulder) or hull.intersects(core):
            shape = outline(xyz[idx])
            if shape.intersects(shoulder) or shape.intersects(core):
                extra.append(name)
    contact = apron.intersection(shoulder)
    pts = sh.points(sh.get_coordinates(contact))
    return dict(shoulder_m2=contact.area,
                max_vertex_depth_m=float(sh.distance(pts,shoulder.boundary).max(initial=0)),
                reaches_1um=bool(apron.intersects(shoulder.buffer(-1e-6))),
                reaches_100um=bool(apron.intersects(shoulder.buffer(-1e-4))),
                core_gap_m=apron.distance(core), extra_contacts=extra,
                solid_gap_m=solid.distance(core.union(shoulder)))


actual = measure(np.float64)
rounded = measure(np.float32)
drift = measure(np.float64,-.001)

# Preserve the original area diagnostic separately. The two precision modes
# have different expected residuals. Never use the rounded limit for source data.
def acceptable(m, rounded_world=False):
    return (not m["extra_contacts"]
            and m["solid_gap_m"] >= 5.778
            and m["core_gap_m"] >= .6499
            and m["shoulder_m2"] <= (8.77e-5 if rounded_world else 1.484e-6)
            and not m["reaches_100um" if rounded_world else "reaches_1um"])


def path_check():
    line = sh.LineString(np.array(ref["entry"]["ground_xyz"])[:,[0,2]])
    corridor = line.buffer(.32+.03)
    d = read(QUARTERS/"district.json")
    xyz = np.array(d["walk_vertices"])+d["origin_world"]
    tri = xyz[np.array(d["walk_triangles"]).reshape(-1,3)]
    polygons = sh.polygons(tri[:,:,[0,2]])
    touch = sh.intersects(polygons,corridor)
    missing = corridor.difference(sh.union_all(polygons[touch])).area
    a,b,c = tri[touch].transpose(1,0,2)
    normals = np.cross(b-a,c-a)
    slope = np.degrees(np.arctan2(np.hypot(normals[:,0],normals[:,2]),abs(normals[:,1]))).max()
    solids = outline((s+np.array(row["world_xyz"],float))[collision["Collision"]])
    gap = line.distance(solids)-.35
    assert missing == 0 and slope < 45 and gap > 1.412
    return dict(uncovered_m2=missing, max_slope_deg=float(slope), clearance_m=gap,
                radius_m=.32, skin_m=.03, triangles=int(touch.sum()))


assert acceptable(actual) and acceptable(rounded,True)
assert not acceptable(drift) and drift["reaches_100um"] and drift["core_gap_m"] > 0
assert not acceptable(dict(actual,extra_contacts=["unexpected"]))
assert not acceptable(dict(actual,solid_gap_m=0))
assert not acceptable(dict(actual,core_gap_m=0))
expected = ref["footprint"]["visual_road_intersection_m2"]
assert abs(sum(expected.values())-actual["shoulder_m2"]) < 1e-12
assert ref["footprint"]["shoulder_contact_area_below_1e_6"] is False
print(json.dumps(dict(base=ref["base"],source=actual,float32_world_estimate=rounded,
                      negative_control_z_minus_1mm=drift,entry=path_check(),
                      diagnostic_1e_minus_6_m2_pass=False,inspection_blocked_by_shoulder=False),
                 indent=1,allow_nan=False))
