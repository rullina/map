"""Verify Q32 exported geometry offline. Adapted from the Q33 geometry checks."""
import csv
import io
import json
import math
import os
import struct
import sys
from collections import Counter

import numpy as np
import shapely as s

if __name__=="__main__" and len(sys.argv)>1:
    os.environ["Q32_BASE"] = sys.argv[1]
from ground import (ROOT,DOC,CACHE,EDGES,GRID,CELL,ORIGIN,SOURCE,ORDER,PALETTE,
                    road_parts,height,bands,table,assemble,district_edges)
import check_border_profile as border


def read_rows(path):
    with path.open(encoding="utf-8-sig",newline="") as file:
        return list(csv.reader(file))[1:]


def check_geometry(tile):
    manifest = tile["manifest"]
    spec, = manifest["modules"]
    assert spec["origin_world"]==ORIGIN and manifest["house_ids"]==[]
    assert spec["cache"]==manifest["terrain"]==manifest["collider"]=="q32_ground.bytes"
    assemble.QUARTERS = CACHE
    assert assemble.write_obj({"Q32":tile},io.StringIO(),io.StringIO())==spec["triangles"]
    with (CACHE/spec["cache"]).open("rb") as file:
        _,_,size,_ = struct.unpack("<4siii",file.read(16))
        raw = np.fromfile(file,"<f4",size*6).reshape(size,6)
    assert np.isfinite(raw).all() and np.allclose(np.linalg.norm(raw[:,3:],axis=1),1,atol=1e-6)
    arrays,materials = [],{}
    for (key,rgb),faces in district_edges.ground(tile):
        assert key in ORDER and PALETTE[key]==rgb
        arrays.append(faces)
        materials[key] = s.union_all(s.polygons(faces[:,:,[0,2]]))
    faces = np.concatenate(arrays)
    cross = np.cross(faces[:,1]-faces[:,0],faces[:,2]-faces[:,0])
    assert np.all(cross[:,1]>0)
    unit = cross/np.linalg.norm(cross,axis=1)[:,None]
    assert np.allclose(raw[:,3:],unit.repeat(3,axis=0),atol=1e-6)
    walk = np.asarray(manifest["walk_vertices"])+ORIGIN
    index = np.asarray(manifest["walk_triangles"]).reshape(-1,3)
    assert index.min()>=0 and index.max()<len(walk)
    assert len(walk)<=65000 and np.array_equal(walk[index],faces)
    edges = Counter(tuple(sorted((int(a),int(b)))) for a,b,c in index for a,b in ((a,b),(b,c),(c,a)))
    for (a,b),n in edges.items():
        if n!=2:
            assert n==1 and CELL.boundary.covers(s.LineString(walk[[a,b]][:,[0,2]]))
    assert len(walk)-len(edges)+len(faces)==1
    union = s.union_all(list(materials.values()))
    missing = (CELL-union).area
    extra = (union-CELL).area
    overlap = abs(cross[:,1].sum()/2-union.area)
    assert max(missing,extra,overlap)<1e-6
    deltas = [abs(y-height(x,z)) for x,y,z in np.vstack([faces.mean(axis=1),walk])]
    assert max(deltas)<.00001
    parts = list(road_parts())
    masks = bands(parts)
    paving = s.union_all([materials[k] for k in ORDER[:-2]])
    engineering = s.union_all([masks[k] for k in ORDER[:-2]])
    paved_gap = sum(((line & CELL)-paving).length for *_,line in parts)
    conflict = {k:(s.Polygon(ring)&paving).area for k,ring in SOURCE["building_exclusions"].items()
                if (s.Polygon(ring)&paving).area>1e-6}
    # A float32 wall contact can cross the double-precision reference by micrometres.
    # Keep that residual in the report. Also check the unsnapped engineering bands.
    exclusions=s.union_all([s.Polygon(r) for r in SOURCE["building_exclusions"].values()])
    assert (engineering & exclusions).area<1e-9
    assert (materials["road_shoulder"] & exclusions).area<1e-6
    assert paved_gap < .001
    assert not conflict,conflict
    assert (masks["road_shoulder"] & exclusions).area<1e-9
    full_width_error = paving.hausdorff_distance(engineering)
    assert full_width_error<.001 and (paving^engineering).area<.05
    remaining = CELL
    width_checks = []
    for key in ORDER:
        ideal = remaining & masks[key]
        remaining = remaining - masks[key]
        distance = ideal.hausdorff_distance(materials[key])
        diff = (ideal ^ materials[key]).area
        width_checks.append([key,ideal.area,materials[key].area,distance*1000,diff])
        assert distance<.001 and diff<.05, (key,distance,diff)
    table("width_checks.csv","material,source_m2,mesh_m2,hausdorff_mm,symmetric_difference_m2",width_checks)
    polygons = s.polygons(faces[:,:,[0,2]])
    tree = s.STRtree(polygons)
    def vertical(x,z):
        point = s.Point(x,z)
        hits = tree.query(point,predicate="intersects")
        assert len(hits), (x,z)
        tri = faces[hits[0]]
        return np.linalg.solve(np.c_[tri[:,[0,2]],np.ones(3)],tri[:,1]) @ [x,z,1]

    errors = []
    for *_,line in parts:
        for seg in s.get_parts(line & CELL):
            if seg.length<=0:
                continue
            for station in [*range(math.ceil(seg.length)),seg.length]:
                x,z = seg.interpolate(station).coords[0]
                errors.append(abs(vertical(x,z)-height(x,z)))
    assert max(errors)<.00001
    lengths = np.linalg.norm(faces-np.roll(faces,1,axis=1),axis=2)
    grade = np.linalg.norm(cross[:,[0,2]],axis=1)/cross[:,1]
    print("Smallest face, shortest edge, steepest grade",cross[:,1].min()/2,lengths.min(),
          grade.max())
    surface = [(k,PALETTE[k],p.area) for k,p in materials.items()]
    table("areas.csv","material,rgb,plan_m2",surface)
    return dict(max_grade=grade.max(),smallest_face_m2=cross[:,1].min()/2,shortest_edge_m=lengths.min(),vertices=size,walk_vertices=len(walk),triangles=len(faces),area_m2=union.area,
                missing_m2=missing,outside_m2=extra,overlap_m2=overlap,
                min_normal_y=unit[:,1].min(),min_Y=walk[:,1].min(),max_Y=walk[:,1].max(),
                vertex_centroid_peak_mm=max(deltas)*1000,station_count=len(errors),
                station_peak_mm=max(errors)*1000,axis_gap_m=paved_gap,full_width_peak_mm=full_width_error*1000,
                axis_m=sum((line&CELL).length for *_,line in parts),
                ribbon_symmetric_difference_m2=(paving^engineering).area,building_intrusions_m2=conflict)



def approaches(tile,neighbor):
    """Probe the exported walk meshes. Stop at way ends and measure width outside the pair."""
    from shapely.ops import substring

    faces = []
    for item in (tile,neighbor):
        m = item["manifest"]
        pts = np.asarray(m["walk_vertices"])+m["modules"][0]["origin_world"]
        faces.append(pts[np.asarray(m["walk_triangles"]).reshape(-1,3)])
    faces = np.concatenate(faces).astype(np.float32).astype(float)
    tree = s.STRtree(s.polygons(faces[:,:,[0,2]]))
    normals = np.cross(faces[:,1]-faces[:,0],faces[:,2]-faces[:,0])
    assert np.all(normals[:,1]>0)
    rows = []
    for row in tile["seams"]:
        if row[0]!="N":
            continue
        way = row[2]
        line = s.LineString(SOURCE["roads"][way]["points"])
        station = line.project(s.Point(float(row[4]),94))
        sign = 1 if line.interpolate(station+.01).y>94 else -1
        start,end = np.clip([station-6*sign,station+6*sign],0,line.length)
        path = substring(line,start,end)
        ribbon = path.buffer(float(row[11])/2,cap_style="flat",join_style="mitre")
        spills = [(ribbon & s.box(-769,z,-469,z+300)).area for z in (-206,94)]
        assert abs(sum(spills)-(ribbon-s.box(-469,-206,-169,394)).area)<1e-7
        assert bool(sum(spills))==(way=="46033707")
        samples = []
        for a,b in ((start,station),(station,end)):
            samples.extend(np.linspace(a,b,1+math.ceil(abs(b-a)*10)))
        ys = []
        gap = 0
        for d in samples:
            p = line.interpolate(d)
            ids = tree.query(p,predicate="intersects")
            assert len(ids)>0
            pts,n = faces[ids,0],normals[ids]
            y = pts[:,1]-((p.x-pts[:,0])*n[:,0]+(p.y-pts[:,2])*n[:,2])/n[:,1]
            gap = max(gap,float(np.ptp(y)))
            ys.append(float(np.mean(y)))
        step = float(np.max(np.abs(np.diff(ys))))
        assert gap<=.001 and step<=.02
        rows.append([way,abs(station-start),abs(end-station),len(ys),step,gap*1000,*spills])
    table("approaches.csv","way,Q33_m,Q32_m,probe_count,max_rise_per_0.1m_m,coincident_gap_mm,Q14_spill_m2,Q13_spill_m2",rows)


def sectors():
    parts = list(road_parts())
    rows = []
    for j in range(3):
        for i in range(3):
            x,z = -469+i*100,94+j*100
            patch = s.box(x,z,x+100,z+100)
            ways = [str(w) for w,*_,l in parts if (l & patch).length>0]
            ys = [height(x+dx,z+dz) for dx in (0,50,100) for dz in (0,50,100)]
            rows.append([f"{'ABC'[j]}{i+1}",x,z,min(ys),max(ys),ys[4]+1.72," ".join(ways),"pending","pending"])
    table("sectors.csv","sector,min_X,min_Z,min_9_samples_Y,max_9_samples_Y,center_eye_Y,axis_ids,overhead_review,eye_level_review",rows)


def verify():
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    bounds = border.load_bounds(ROOT/"map/cells.csv")
    tile = dict(manifest=json.loads((CACHE/"q32_override.json").read_bytes()),
                bounds=bounds["Q32"],curves=border.reference_curves(DOC/"border_heights.csv",bounds["Q32"]),
                seams=read_rows(DOC/"seams.csv"))
    neighbor = assemble.validate(["Q33"])["Q33"]
    assemble.check_pair("Q33",neighbor,"Q32",tile)
    assert Counter(r[0] for r in tile["seams"])==dict(N=7,E=10,S=5,W=3)
    for side,(other,edge) in EDGES.items():
        assert border.shared_sides(bounds["Q32"],bounds[other])[0]==side
        for t,y in tile["curves"][side]:
            assert abs(y-height(*edge.interpolate(t).coords[0]))<.00001
    for row in tile["seams"]:
        side,other,wid = row[:3]
        p = s.Point(float(row[4]),float(row[5]))
        road = SOURCE["roads"][wid]
        line = s.LineString(road["points"])
        assert EDGES[side][0]==other and EDGES[side][1].covers(p) and line.distance(p)<1e-7
        assert road["surface"]==row[12] and abs(height(p.x,p.y)-float(row[8]))<1e-7 and row[8]==row[9]
    bake = json.loads((ROOT/"tools/District15/bake.json").read_bytes())
    dx,dz = bake["offset"]
    overlap = 0
    for z,row in enumerate(GRID["codes"],GRID["row0"]-dz):
        for x,value in enumerate(row,GRID["col0"]-dx):
            if 0<=z<len(bake["codes"]) and 0<=x<len(bake["codes"][z]):
                assert bake["codes"][z][x]==value
                overlap += 1
    assert overlap>=34
    approaches(tile,neighbor)
    sectors()
    result = check_geometry(tile)
    result.update(shared_dem_nodes=overlap,profile_samples={k:len(v) for k,v in tile["curves"].items()},
                  exits=Counter(r[0] for r in tile["seams"]))
    print(json.dumps(result,indent=2))
    (DOC/"checks.json").write_bytes((json.dumps(result,indent=2)+"\n").encode())


if __name__=="__main__":
    verify()
