"""Rebuild the Q32 north reference and audit the open District 18 perimeter."""
import argparse
import csv
import hashlib
import io
import json
import math
import sys
from pathlib import Path

import shapely as s

HERE = Path(__file__).resolve().parent
DOC = HERE.parents[2] / "docs/District19/Edge"
OSM = "1f82a56aa9bee119fa727336e2fdd6d7d67e092daeb80cd7d2cc8d2cee32aed0"
INPUT = "1974c695e3c5902042baeffca446432b8700daadc5a30760298c98cd1021111f"
ORDER = ["paving_asphalt", "gravel_road", "unpaved_estimate", "sidewalk_grey",
         "road_shoulder", "terrain_grass"]
DIRECTIONS = {"N": (0,-1), "E": (1,0), "S": (0,1), "W": (-1,0),
              "NW": (-1,-1), "NE": (1,-1), "SW": (-1,1), "SE": (1,1)}
EXIT = "edge,neighbor,way,name,x,z,lat,lon,ground Y,surface Y,outward azimuth degrees,estimated width m,surface OSM"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read(path):
    return json.loads(path.read_bytes())


def table(header, rows):
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(header.split(","))
    writer.writerows(rows)
    return stream.getvalue()


def extract(path):
    """Freeze only ways whose buffers reach an open Q33 side, without user metadata."""
    require(hashlib.sha256(path.read_bytes()).hexdigest() == INPUT, "Unexpected Q33 source")
    data = read(path)
    require(data["osm_sha256"] == OSM, "OSM pin")
    border = s.LineString([(-469,94),(-169,94),(-169,-206)])
    # 10 m also retains near misses and bends on the 6 m approach.
    return dict(credit="© OpenStreetMap contributors, ODbL 1.0, retrieved 2026-12-26",
                osm_sha256=OSM, input_sha256=INPUT,
                roads={k: {f: r[f] for f in ("version","edited","highway","surface","points")}
                       for k,r in data["roads"].items()
                       if s.LineString(r["points"]).distance(border) <= 10},
                exclusions={k: p for k,p in data["building_exclusions"].items()
                            if s.Polygon(p).distance(border) <= 10})


def grid_profile(grid, bake):
    """Intersect the U16 triangles with Z=94, including native diagonals."""
    dx, dz = grid["dx"], grid["dz"]
    x0 = grid["min_x"] + bake["offset"][0]*dx
    z0 = grid["min_z"] + bake["offset"][1]*dz
    j, v = divmod((94-z0)/dz, 1)
    rows = bake["codes"][int(j):int(j)+2]
    require(len(rows) == 2 and x0 <= -469 < -169 < x0+(len(rows[0])-1)*dx, "Grid extent")

    def height(x):
        i, u = divmod((x-x0)/dx, 1)
        a,b,c,d = [r[k] for r in rows for k in (int(i),int(i)+1)]
        return (a+u*(b-a)+v*(c-a)+max(0,u+v-1)*(a+d-b-c))*grid["span_m"]/65535

    xs = set(range(-469,-168))
    xs.update(x for i in range(len(rows[0])) for x in (x0+i*dx,x0+(i+1-v)*dx)
              if -469 < x < -169)
    return height, [("N",x+469,x,94,height(x)) for x in sorted(xs)]


def span(shape, line, axis):
    for part in s.get_parts(shape.intersection(line)):
        if part.is_empty:
            continue
        require(part.geom_type in ("Point","LineString"), "Unexpected intersection")
        values = [p[axis] for p in part.coords]
        yield min(values),max(values)


def source_edges(source, tile, height, palette):
    """Use complete source lines. Clip only after buffering, including off-axis hits."""
    specs = {str(r["id"]): r for r in tile["manifest"]["road_profiles"]}
    labels = {r[2]:r[3] for r in tile["seams"]}
    walls = s.union_all([s.Polygon(p) for p in source["exclusions"].values()])
    ribbons, vehicles, bands, exits = [], [], [], []
    edges = {"S": s.LineString([(-469,94),(-169,94)]),
             "E": s.LineString([(-169,-206),(-169,94)])}
    for way, road in source["roads"].items():
        spec = specs[way]
        width = spec["width_m"]
        surface = road["surface"]
        require(spec["surface"] == surface, way)
        foot = road["highway"] in ("footway","steps")
        key = "sidewalk_grey" if foot else {"asphalt":ORDER[0],"unpaved":ORDER[1]}.get(surface,ORDER[2])
        axis = s.LineString(road["points"])
        core = axis.buffer(width/2, cap_style="flat", join_style="mitre")
        ribbons.append((key,core))
        outer = core
        if not foot:
            vehicles.append(core)
            outer = core.buffer(.65, join_style="mitre")
        for side,edge in edges.items():
            for kind,shape in [("axis",axis),(key,core),("envelope",outer)]:
                if kind == "envelope" and foot:
                    continue
                for lo,hi in span(shape,edge,int(side=="E")):
                    bands.append((side,way,labels.get(way,""),width,kind,lo,hi,hi-lo))
            if side != "S":
                continue
            # Take the tangent inside the future tile, using the real way beyond the cut.
            for segment in s.get_parts(axis & s.box(-469,94,-169,394)):
                for x,end in span(segment,edge,0):
                    require(x == end and segment.length > .001, f"Ambiguous exit {way}")
                    start = segment.project(s.Point(x,94)) < .0001
                    inside = segment.interpolate(.001 if start else segment.length-.001)
                    bearing = math.degrees(math.atan2(x-inside.x,inside.y-94)) % 360
                    y = height(x)
                    exits.append(["N","Q33",way,labels[way],x,94,58.04342-94/111319.490793,
                                  65.274283+x/58918.784086,y,y,bearing,width,surface])
    ribbons.append(("road_shoulder",s.union_all(vehicles).buffer(.65, join_style="mitre")-walls))
    result = {}
    for side,line in edges.items():
        idx = int(side=="E")
        intervals = [(lo,hi,k) for k,g in ribbons for lo,hi in span(g,line,idx)]
        points = sorted({p[idx] for p in line.coords} | {v for a,b,_ in intervals for v in (a,b)})
        runs = []
        for a,b in zip(points,points[1:]):
            key = min([k for l,h,k in intervals if l < (a+b)/2 < h]+[ORDER[-1]],key=ORDER.index)
            runs.append((a,b,(key,palette[key])))
        result[side] = merge(runs)
    return result, sorted(exits,key=lambda r:r[4]), sorted(bands)


def merge(rows):
    runs = []
    for a,b,key in rows:
        if runs and runs[-1][2] == key and runs[-1][1] == a:
            runs[-1] = (runs[-1][0],b,key)
        else:
            runs.append((a,b,key))
    return runs


def compare_width(first, second, lo, hi):
    """Compare cumulative material/RGB disagreement. Any gap or overlap fails."""
    for rows in (first,second):
        cursor = lo
        for a,b,_ in rows:
            require(a == cursor and b > a, f"Gap, overlap or invalid interval at {cursor}")
            cursor = b
        require(cursor == hi, f"Missing endpoint {hi}")
    knots = sorted({x for rows in (first,second) for a,b,_ in rows for x in (a,b)})
    def key(rows, x):
        return next(k for a,b,k in rows if a <= x < b)
    delta = sum(b-a for a,b in zip(knots,knots[1:]) if key(first,a) != key(second,a))
    require(delta <= .001, f"Material/RGB mismatch {delta:.9f} m")
    return delta

def cut(tile, side):
    bounds = tile["bounds"]
    x_axis = side in "NS"
    lo = bounds.xmin if x_axis else bounds.zmin
    value = dict(N=bounds.zmin,S=bounds.zmax,E=bounds.xmax,W=bounds.xmin)[side]
    segments = sorted(mesh.cut(tile,2 if x_axis else 0,value))
    runs = merge([(float(a),float(b),k) for a,b,_,_,k in segments])
    compare_width(runs,runs,lo,lo+300)
    curve = tile["curves"][side]
    offsets = [p[0] for p in curve]
    error = 0
    for a,b,y,z,_ in segments:
        require(math.isfinite(y) and math.isfinite(z) and a < b, "Invalid mesh section")
        for x in [a,b]+[lo+u for u in offsets if a < lo+u < b]:
            actual = y+(z-y)*(x-a)/(b-a)
            expected = border.curve_height(curve,offsets,x-lo)
            error = max(error,abs(actual-expected))
    require(not border.height_mismatches(error), f"Mesh to profile error {error} m")
    return runs,segments


def property_metrics(root):
    folder = root/"docs/District17/Q33"
    placement = read(folder/"placement.json")["objects"][0]
    checks = read(folder/"checks.json")
    live = read(root/"Assets/StreamingAssets/Details/parcels.json")["objects"]
    obj, = [o for o in live if o["id"] == "Q33-128818913"]
    require(all(placement[k] == obj[k] for k in ("id","epoch","world_xyz","front_eye","target")),
            "Different runtime placement")
    require(checks["ground"] == hashlib.sha256((assemble.QUARTERS/"q33_ground.bytes").read_bytes()).hexdigest(),
            "Property ground changed")
    result = dict(id=obj["id"],epoch=obj["epoch"],front_eye=obj["front_eye"],target=obj["target"],
                  vertical_fov=obj["verticalFov"],center=obj["world_xyz"])
    result["south_clearance_m"] = {
        "center":94-obj["world_xyz"][2], "front_eye":94-obj["front_eye"][2],
        "visual":94-checks["visual"]["max_XZ"][1], "collision":94-checks["collision"]["max_XZ"][1],
        "studies":{k:94-pose[0][2] for k,pose in read(folder/"views.json").items()}}
    return result


def perimeter(tiles, boxes, eye):
    by_start = {(b.xmin,b.zmin): k for k,b in boxes.items()}
    require(len(by_start) == len(boxes), "Duplicate grid coordinate")
    def neighbors(q):
        b = boxes[q]
        return {side:by_start[b.xmin+dx*300,b.zmin+dz*300]
                for side,(dx,dz) in DIRECTIONS.items()}
    summary, surfaces, exits, corners, measured = [], [], [], set(), {}
    for q,tile in sorted(tiles.items()):
        for side,n in neighbors(q).items():
            if n in tiles:
                continue
            if len(side) == 2:
                corners.add(n)
                continue
            require(border.shared_sides(boxes[q],boxes[n])[0] == side, "Wrong side")
            runs,_ = cut(tile,side)
            measured[q,side] = runs
            rows = [r for r in tile["seams"] if r[0] == side]
            require(all(r[1] == n for r in rows), f"{q} {side} neighbor")
            exits.extend([[q,*r] for r in rows])
            b = boxes[n]
            distance = math.hypot(max(0,eye[0]-b.xmax,b.xmin-eye[0]),
                                  max(0,eye[2]-b.zmax,b.zmin-eye[2]))
            occupied = sum(h-l for l,h,(k,_) in runs if k != "terrain_grass")
            summary.append([q,side,n,b.xmin,b.zmin,b.xmax,b.zmax,len(rows),occupied,distance])
            for l,h,(k,rgb) in runs:
                surfaces.append([q,side,n,"X" if side in "NS" else "Z",l,h,h-l,k,rgb])
    summary.sort(key=lambda r:(r[-1],-r[7],r[2]))
    ids = {row[2] for row in summary}
    require(len(ids) == len(summary) == 20 and len(exits) == 67 and summary[0][2] == "Q32",
            "Review changed district outline or exit count")
    files = {
        "perimeter.csv": table("tile,edge,neighbor,xmin,zmin,xmax,zmax,exits,non_grass_m,eye_distance_m",summary),
        "surfaces.csv": table("tile,edge,neighbor,axis,from_m,to_m,span_m,material,rgb",surfaces),
        "exits.csv": table("tile,"+EXIT,exits)}
    return files,measured,dict(corner_only=sorted(corners-ids),Q33=neighbors("Q33"),Q32=neighbors("Q32"))


def corner(source, runs):
    line = s.LineString(source["roads"]["46033707"]["points"])
    west = s.LineString([(-475,94),(-469,94)])
    road = line.buffer(2.5,cap_style="flat",join_style="mitre")
    outer = road.buffer(.65,join_style="mitre")
    core, = span(road,west,0)
    full, = span(outer,west,0)
    shoulder,gravel = runs[-2:]
    require(shoulder[2] == ("road_shoulder","998565") and gravel[2] == ("gravel_road","b69c79")
            and abs(shoulder[0]-full[0])+abs(gravel[0]-core[0]) <= .001, "Q14 corner spill")
    hit = line & s.LineString([(-469,94),(-169,94)])
    station = line.project(hit)
    step = 1 if line.interpolate(station+1).y > 94 else -1
    end = line.interpolate(station+step*6)
    require(end.y > 94 and -469 < end.x < -169, "Check 6 m corner route")
    return dict(way=46033707,west_road_m=core[1]-core[0],west_with_shoulder_m=full[1]-full[0],
                six_m_axis_xz=[end.x,end.y],extra_tile="Q13")


def compare_mesh(tile, profile, expected):
    runs,_ = cut(tile,"N")
    delta = compare_width(expected,runs,-469,-169)
    _,peak = border.compare_curves(profile,tile["curves"]["N"])
    require(not border.height_mismatches(peak), "Candidate differs from native profile")
    return delta


def build(root, source, candidate=False):
    bake = read(root/"tools/District15/bake.json")
    tiles = assemble.validate(bake["cells"])
    boxes = border.load_bounds(root/"map/cells.csv")
    site = property_metrics(root)
    files,measured,site["neighbors"] = perimeter(tiles,boxes,site["front_eye"])
    site["corner"] = corner(source,measured["Q14","S"])
    height,rows = grid_profile(read(root/"tools/Q01/grid.json"),bake)
    palette = dict(line.split() for line in (root/"tools/Q01/palette.txt").read_text().splitlines() if line.strip())
    expected,exits,bands = source_edges(source,tiles["Q33"],height,palette)
    profile = [(r[1],r[4]) for r in rows]
    ref = dict(bounds=boxes["Q32"],curves={"N":profile},seams=exits)
    assemble.check_pair("Q33",tiles["Q33"],"Q32",ref)
    count,peak = border.compare_curves(tiles["Q33"]["curves"]["S"],profile)
    print(f"Q32 north reference: {len(profile)} samples, {count} union knots, {peak*1000:.6f} mm peak, {len(exits)} reciprocal exits")
    for side,lo,hi in [("S",-469,-169),("E",-206,94)]:
        err = compare_width(expected[side],measured["Q33",side],lo,hi)
        print(f"Q33 {side}: {len(expected[side])} resolved runs, {err*1000:.6f} mm material/RGB mismatch")
    files["site.json"] = json.dumps(site,indent=2)+"\n"
    files["border_heights.csv"] = table(",".join(border.HEADER),rows)
    files["seams.csv"] = table(EXIT,exits)
    files["bands.csv"] = table("edge,way,name,width_m,layer,from_m,to_m,span_m",bands)
    files["widths.csv"] = table("side,x0,x1,span_m,material,rgb",
        [("N",a,b,b-a,k,c) for a,b,(k,c) in expected["S"]])
    if candidate:
        pair = assemble.validate(["Q33","Q32"])
        compare_mesh(pair["Q32"],profile,expected["S"])
        mesh.check(pair)
        print("Q32 independent cache, profiles and exits passed the shared edge only.")
    else:
        print("Reference only. No Q32 cache tested.")
    return files


def setup(root):
    global assemble, border, mesh
    sys.path.insert(0,str(root/"tools"))
    import assemble
    import check_border_profile as border
    import district_edges as mesh


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=Path,default=HERE.parents[2])
    parser.add_argument("--inputs",type=Path,help="Check against pinned Q33 inputs.json")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--write",action="store_true",help="Regenerate reference files in docs only")
    mode.add_argument("--candidate",action="store_true",help="Require actual Q32 in the specified checkout")
    args = parser.parse_args()
    root = args.root.resolve()
    setup(root)
    frozen = HERE/"ways.json"
    source = extract(args.inputs) if args.inputs else read(frozen)
    if args.write and args.inputs:
        frozen.write_text(json.dumps(source,ensure_ascii=True,separators=(",",":"))+"\n",encoding="utf8",newline="\n")
    require(source == read(frozen), "OSM extract changed")
    for name,text in build(root,source,args.candidate).items():
        path = DOC/name
        if args.write:
            path.write_text(text,encoding="utf8",newline="\n")
        else:
            require(path.read_text(encoding="utf8") == text, f"Changed reference {name}")
    print("Verified 20 open sides and 67 outgoing axes.")


if __name__ == "__main__":
    main()
