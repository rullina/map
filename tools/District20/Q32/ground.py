"""Build Q32 from a full OSM extract and native DEM. Adapted from the Q33 ground and check scripts."""
import hashlib
import os
import sys
import uuid
from itertools import pairwise
import csv
import json
import math
import struct
from collections import defaultdict
from pathlib import Path

import numpy as np
import shapely as s

HERE = Path(__file__).resolve().parent

ROOT = Path(sys.argv[1]).resolve() if __name__=="__main__" and len(sys.argv)>1 else Path(os.environ.get("Q32_BASE",HERE.parents[2])).resolve()
OUT = HERE.parents[2]
DOC = OUT/"docs/Q32"
CACHE = OUT/"Assets/StreamingAssets/quarters"
sys.path.insert(0,str(ROOT/"tools"))
import assemble
import district_edges

raw = (HERE/"inputs.json").read_bytes().replace(b"\r\n",b"\n")
if hashlib.sha256(raw).hexdigest()!="50e91f801d512cdac3d98716571ac83014141993ef3008081530fcf04363a60a":
    raise ValueError("Unexpected Q32 source")
SOURCE = json.loads(raw)
GRID = SOURCE["grid"]
HEIGHTS = np.array(GRID["codes"], dtype=float)*70/65535
DX, DZ = GRID["dx"], GRID["dz"]
X0 = GRID["min_x"] + GRID["col0"]*DX
Z0 = GRID["min_z"] + GRID["row0"]*DZ

ORIGIN = [-319,38,244]
CELL = s.box(-469,94,-169,394)
EDGES = {
    "N": ("Q33",s.LineString([(-469,94),(-169,94)])),
    "E": ("Q59",s.LineString([(-169,94),(-169,394)])),
    "S": ("Q31",s.LineString([(-469,394),(-169,394)])),
    "W": ("Q13",s.LineString([(-469,94),(-469,394)]))
}
PALETTE = dict(line.split() for line in (ROOT/"tools/Q01/palette.txt").read_text().splitlines() if line.strip())
ORDER = ["paving_asphalt","gravel_road","unpaved_estimate","sidewalk_grey",
         "road_shoulder","terrain_grass"]

LABELS = {
    46033688:"Sverdlova", 46033689:"Uritskogo", 46033707:"Srednyaya south",
    46033709:"Sennaya", 46033710:"9 Maya", 128818929:"Median walk",
    129103867:"Kirova frontage path", 129211911:"Kirova W", 132733476:"Kirova E",
    134737386:"Service through", 231168080:"Sverdlova", 231168081:"Sverdlova"
}
WIDTHS = dict(primary=7.5,tertiary=6,residential=5,service=3.5,footway=1.7)


def table(name, fields, rows):
    with (DOC/name).open("w", encoding="utf8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(fields.split(","))
        writer.writerows(rows)


def height(x,z):
    u,v = (x-X0)/DX, (z-Z0)/DZ
    i,j = math.floor(u), math.floor(v)
    u,v = u-i,v-j
    a,b,c,d = HEIGHTS[j:j+2,i:i+2].flat
    return float(a+u*(b-a)+v*(c-a)+max(0,u+v-1)*(a+d-b-c))


def native_faces():
    for j in range(HEIGHTS.shape[0]-1):
        for i in range(HEIGHTS.shape[1]-1):
            a,b,c,d = [(X0+(i+u)*DX,Z0+(j+v)*DZ) for u,v in [(0,0),(1,0),(0,1),(1,1)]]
            yield s.Polygon([a,b,c])
            yield s.Polygon([b,d,c])



def road_parts():
    for wid,record in SOURCE["roads"].items():
        way = int(wid)
        kind = record["highway"]
        width = 2.4 if way==128818929 else WIDTHS[kind]
        basis = "median walk estimate" if way==128818929 else kind+" estimate"
        surface = record["surface"]
        material = {"asphalt":"paving_asphalt","unpaved":"gravel_road"}.get(surface,"unpaved_estimate")
        if kind=="footway":
            material = "sidewalk_grey"
        yield way,LABELS.get(way,kind.capitalize()),width,basis,surface,material,s.LineString(record["points"])


def bands(parts):
    ribbons = defaultdict(list)
    exclusions = s.union_all([s.Polygon(p) for p in SOURCE["building_exclusions"].values()])
    for way,_,width,_,_,material,line in parts:
        ribbon = line.buffer(width/2,cap_style="flat",join_style="mitre")
        ribbons[material].append(ribbon)
    vehicle = s.union_all([shape for key,shapes in ribbons.items() if key!="sidewalk_grey" for shape in shapes])
    ribbons["road_shoulder"].append(vehicle.buffer(.65,join_style="mitre")-exclusions)
    ribbons["terrain_grass"].append(CELL)
    return {k:s.union_all(ribbons[k]) & CELL for k in ORDER}


def triangulate(masks):
    # Node the entire overlay together so adjacent triangles share float32 edge vertices.
    lines = [CELL.boundary] + [f.boundary for f in native_faces()]
    for mask in masks.values():
        lines.extend(p.boundary for p in s.get_parts(mask) if p.geom_type=="Polygon")
    network = s.union_all(lines, grid_size=1e-7)
    groups = defaultdict(list)
    for patch in s.get_parts(s.polygonize(s.get_parts(network))):
        point = patch.representative_point()
        if not CELL.contains(point):
            continue
        key = next(k for k in ORDER if masks[k].covers(point))
        for tri in s.get_parts(s.constrained_delaunay_triangles(patch)):
            ring = s.orient_polygons(tri,exterior_cw=True).exterior.coords
            groups[key].append([[x,height(x,z),z] for x,z in ring[:3]])
    return groups


def save_cache(groups):
    records,blocks = [],[]
    start = 0
    for key,faces in sorted(groups.items()):
        local = (np.asarray(faces)-ORIGIN).astype("<f4").astype(float)
        normals = np.cross(local[:,1]-local[:,0],local[:,2]-local[:,0])
        assert normals[:,1].min()>0, (key,normals[:,1].min())
        normals /= np.linalg.norm(normals,axis=1)[:,None]
        records.append(np.column_stack([local.reshape(-1,3),normals.repeat(3,axis=0)]))
        size = len(local)*3
        blocks.append(bytes([len(key)]) + key.encode("ascii") + bytes.fromhex(PALETTE[key])
                      + struct.pack("<i",size) + np.arange(start,start+size,dtype="<u4").tobytes())
        start += size
    vertices = np.concatenate(records).astype("<f4")
    cache = CACHE/"q32_ground.bytes"
    cache.write_bytes(struct.pack("<4siii",b"Q01M",1,len(vertices),len(blocks))
                      + vertices.tobytes() + b"".join(blocks))
    walk,indices = np.unique(vertices[:,:3],axis=0,return_inverse=True)
    module = dict(file="q32_ground.obj",cache=cache.name,origin_world=ORIGIN,
                  static=True,triangles=len(vertices)//3,vertices=len(vertices))

    profiles = []
    for way,_,width,_,surface,_,line in road_parts():
        profiles.append(dict(id=way,width_m=width,surface=surface,oneway=SOURCE["roads"][str(way)]["oneway"]=="yes"))
    manifest = dict(quarter_id="Q32",name="Q32 Kirova and Sennaya ground",mesh_version=1,
                    bounds=dict(min_x=-469,min_z=94,max_x=-169,max_z=394),
                    terrain=cache.name,collider=cache.name,house_ids=[],modules=[module],
                    road_profiles=profiles,seam_owner_edges=["north","west"],seed=0,
                    strictly_static=True,unity_obj_x_negated=True,preview_only=True,
                    total_triangles=module["triangles"],walk_vertices=walk.tolist(),
                    walk_triangles=indices.flatten().tolist(),
                    credits="OpenStreetMap contributors, ODbL 1.0. Terrain Tiles. See docs/Q32/README.md and docs/Q32/TERRAIN_ATTRIBUTION.md.")

    path = CACHE/"q32_override.json"
    path.write_bytes((json.dumps(manifest,separators=(",",":"))+"\n").encode())
    for file in (cache,path):
        meta = file.with_suffix(file.suffix+".meta")
        if not meta.exists():
            uid = uuid.uuid5(uuid.NAMESPACE_URL,"tavda/"+file.relative_to(OUT).as_posix()).hex
            meta.write_bytes(f"fileFormatVersion: 2\nguid: {uid}\nDefaultImporter:\n  externalObjects: {{}}\n".encode())
    print(module,len(walk),"welded vertices")
    return dict(manifest=manifest,cache=CACHE)


def survey(parts):
    exits,measurements = [],[]
    for way,label,width,basis,surface,key,line in parts:
        clipped = line & CELL
        ribbon = line.buffer(width/2,cap_style="flat",join_style="mitre")
        measurements.append([way,label,basis,width,surface,key,clipped.length,
                             (ribbon & CELL).area,line.distance(CELL),
                             (ribbon.buffer(.65,join_style="mitre") & CELL).area if key!="sidewalk_grey" else ""])
        for seg in s.get_parts(clipped):
            if seg.length==0:
                continue
            for side,(neighbor,edge) in EDGES.items():
                for p in s.get_parts(seg & edge):
                    if p.is_empty:
                        continue
                    x,z = p.coords[0]
                    y = height(x,z)
                    inward = seg.interpolate(.001 if seg.project(p)<.0001 else seg.length-.001)
                    bearing = math.degrees(math.atan2(x-inward.x,inward.y-z))%360
                    exits.append([side,neighbor,way,label,x,z,58.04342-z/111319.490793,
                                  65.274283+x/58918.784086,y,y,bearing,width,surface])
    table("seams.csv","edge,neighbor,way,name,x,z,lat,lon,ground Y,surface Y,outward azimuth degrees,estimated width m,surface OSM",sorted(exits))
    table("roads.csv","way,name,width_basis,width_m,osm_surface,material,axis_m,ribbon_m2,axis_distance_m,with_shoulder_m2_before_overlap",measurements)

def sections(tile,side):
    assemble.QUARTERS = tile["cache"]
    edge = EDGES[side][1]
    axis = 0 if side in "WE" else 2
    fixed = edge.coords[0][axis//2]
    start = edge.coords[0][1-axis//2]
    rows = sorted(district_edges.cut(tile,axis,fixed))
    assert rows[0][0]==start and rows[-1][1]==start+300
    return [(a-start,b-start,y0,y1,material) for a,b,y0,y1,material in rows]


def extract_profiles(tile):
    samples,intervals = [],[]
    for side,(other,edge) in EDGES.items():
        rows = sections(tile,side)
        for a,b,y0,y1,material in rows:
            intervals.append([side,other,a,b,y0,y1,*material])
        for left,right in pairwise(rows):
            assert left[1]==right[0] and left[3]==right[2]
        knots = set(range(301)) | {k for row in rows for k in row[:2]}
        for t in sorted(knots):
            a,b,y0,y1,_ = next(row for row in rows if row[0]<=t<=row[1])
            value = y0+(y1-y0)*(t-a)/(b-a)
            x,z = edge.interpolate(t).coords[0]
            assert abs(value-height(x,z))<.00001
            samples.append([side,t,x,z,value])
    table("edge_materials.csv","edge,neighbor,start_m,end_m,Y0,Y1,material,rgb",intervals)
    table("border_heights.csv","side,m from west or north edge,X,Z,ground Y",samples)



def build():
    DOC.mkdir(parents=True,exist_ok=True)
    CACHE.mkdir(parents=True,exist_ok=True)
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    parts = list(road_parts())
    survey(parts)
    tile = save_cache(triangulate(bands(parts)))
    extract_profiles(tile)


if __name__=="__main__":
    build()
