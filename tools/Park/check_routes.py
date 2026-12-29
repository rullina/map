"""Audit route centre lines by clipping each segment to actual mesh triangles."""
import hashlib
import json
import math
from pathlib import Path
import struct

ROOT = Path(__file__).resolve().parents[2]
TILES = ROOT / "Assets/StreamingAssets/quarters"
SOURCES = []

def read(path):
    data = path.read_bytes()
    SOURCES.append((path.relative_to(ROOT), hashlib.sha256(data).hexdigest()))
    return data

def f32(value):
    return struct.unpack("<f", struct.pack("<f", value))[0]

def walk_mesh():
    data = json.loads(read(TILES/"district.json"))
    vertices = [tuple(f32(v) + o for v,o in zip(p,data["origin_world"]))
                for p in data["walk_vertices"]]
    index = data["walk_triangles"]
    return [(vertices[a],vertices[b],vertices[c]) for a,b,c in zip(index[0::3],index[1::3],index[2::3])]

def render_mesh(tile):
    manifest = json.loads(read(TILES/f"{tile.lower()}_override.json"))
    cache = manifest["terrain"]
    module, = [m for m in manifest["modules"] if m["cache"] == cache]
    data = read(TILES/cache)
    tag,version,count,groups = struct.unpack_from("<4siii",data)
    assert (tag,version,count) == (b"Q01M",1,module["vertices"])
    origin = module["origin_world"]
    vertices = [tuple(v+o for v,o in zip(struct.unpack_from("<3f",data,16+24*i),origin))
                for i in range(count)]
    pos = 16+24*count
    faces = []
    for _ in range(groups):
        pos += data[pos] + 4
        n, = struct.unpack_from("<i",data,pos)
        pos += 4
        for a,b,c in struct.iter_unpack("<3I",data[pos:pos+4*n]):
            faces.append((vertices[a],vertices[b],vertices[c]))
        pos += 4*n
    assert pos == len(data) and len(faces) == module["triangles"]
    return faces

def intervals(mesh, p, q):
    result = []
    for (ax,ay,az),(bx,by,bz),(cx,cy,cz) in mesh:
        if max(p[0],q[0])+1e-9 < min(ax,bx,cx) or min(p[0],q[0])-1e-9 > max(ax,bx,cx):
            continue
        if max(p[1],q[1])+1e-9 < min(az,bz,cz) or min(p[1],q[1])-1e-9 > max(az,bz,cz):
            continue
        ux,uz,vx,vz = bx-ax,bz-az,cx-ax,cz-az
        det = ux*vz-uz*vx
        if abs(det) < 1e-15:
            continue
        def weights(point):
            x,z = point[0]-ax,point[1]-az
            u,v = (x*vz-z*vx)/det,(ux*z-uz*x)/det
            return u,v,1-u-v
        start,end = weights(p),weights(q)
        lo,hi = 0.0,1.0
        for a,b in zip(start,end):
            diff = b-a
            if diff > 1e-13:
                lo = max(lo,-a/diff)
            elif diff < -1e-13:
                hi = min(hi,-a/diff)
            elif a < -1e-10:
                lo,hi = 1.0,0.0
        if lo > hi + 1e-9:
            continue
        h0 = ay + start[0]*(by-ay) + start[1]*(cy-ay)
        dh = (end[0]-start[0])*(by-ay) + (end[1]-start[1])*(cy-ay)
        fx = ((by-ay)*vz-(cy-ay)*uz)/det
        fz = (ux*(cy-ay)-vx*(by-ay))/det
        result.append((max(0,lo),min(1,hi),h0,dh,math.degrees(math.atan(math.hypot(fx,fz)))))
    return result

def hits(spans, t, eps=1e-10):
    return [s for s in spans if s[0]-eps <= t <= s[1]+eps]

def height(span,t):
    return span[2]+t*span[3]

def main():
    survey=json.loads(read(ROOT/"tools/Park/survey.json"))
    plan=json.loads(read(ROOT/"tools/Park/plan.json"))
    ways={w["id"]:w["xz"] for w in plan["Q16"]}
    assert ways[142907021] == next(w["xz"] for w in plan["Q17"] if w["id"]==142907021)
    walk = walk_mesh()
    south,north = render_mesh("Q16"),render_mesh("Q17")
    for path,gate in zip(survey["approaches"],("1583891180","1585601520"),strict=True):
        coords=[]
        for way,first,last in path:
            step=1 if last>first else -1
            leg=[ways[way][i] for i in range(first,last+step,step)]
            assert not coords or coords[-1] == leg[0]
            coords.extend(leg[1:] if coords else leg)
        assert coords[1] == survey["gates"][gate]
        print(f"Gate {gate}: {len(coords)} vertices, endpoint {coords[-1]}")
        length=0
        comparisons=0
        gaps=[]
        deltas=[]
        slopes=[]
        slope_planes=[]
        seams=[]
        altitudes=[]
        overlaps=[]
        for p,q in zip(coords,coords[1:]):
            dist=math.dist(p,q)
            if dist == 0:
                continue
            walk_spans = intervals(walk,p,q)
            s_spans,n_spans = intervals(south,p,q),intervals(north,p,q)
            render = s_spans+n_spans
            knots=sorted({0,1,*(min(1,max(0,t)) for s in walk_spans+render for t in s[:2])})
            for a,b in zip(knots,knots[1:]):
                if (b-a)*dist < 1e-8:
                    continue
                mid=(a+b)/2
                w,r = hits(walk_spans,mid,0),hits(render,mid,0)
                if not w or not r:
                    gaps.append((length+a*dist,(b-a)*dist,not w,not r))
                    continue
                comparisons+=1
                if len(w)>1 or len(r)>1:
                    overlaps.append(((b-a)*dist,len(w),len(r)))
                for floor in w:
                    slopes.append(abs(floor[3])/dist*100)
                    slope_planes.append(floor[4])
                    for t in (a,b):
                        altitudes.append((length+dist*t,height(floor,t)))
                        for surface in r:
                            delta=height(surface,t)-height(floor,t)
                            deltas.append((abs(delta),delta,length+t*dist,
                                           tuple(a0+(b0-a0)*t for a0,b0 in zip(p,q))))
            if (p[1]+806)*(q[1]+806)<0:
                t=(-806-p[1])/(q[1]-p[1])
                x=p[0]+t*(q[0]-p[0])
                ys=[[height(s,t) for s in hits(mesh,t,1e-7)] for mesh in (walk_spans,s_spans,n_spans)]
                assert all(ys)
                seams.append((length+dist*t,x,ys))
            length+=dist
        print(f"  length={length:.6f} m; intervals={comparisons}; gaps={gaps}; overlap spans={overlaps}")
        print(f"  start/end={altitudes[0][1]:.6f}/{altitudes[-1][1]:.6f} m; drop={altitudes[0][1]-altitudes[-1][1]:.6f} m")
        print(f"  max along-route grade={max(slopes):.6f}%; max walk face angle={max(slope_planes):.6f} deg")
        print(f"  render minus floor extrema={min(d[1] for d in deltas):+.9f}, {max(d[1] for d in deltas):+.9f} m")
        print(f"  max abs delta (m), signed delta, route m, (X,Z)={max(deltas)}")
        for d,x,(floor,ys,yn) in seams:
            print(f"  seam at route {d:.6f} m, ({x:.9f},-806): floor={floor}, Q16={ys}, Q17={yn}; max visual jump={max(abs(a-b) for a in ys for b in yn):.9f} m")
        if len(seams) != 1 or gaps or overlaps or not comparisons:
            raise ValueError(f"Review the gate {gate} path")
        if max(deltas)[0] > .001 or max(abs(a-b) for a in seams[0][2][1] for b in seams[0][2][2]) > .001:
            raise ValueError("Route surface exceeds the 1 mm tolerance")
    print("SHA256:")
    for path,digest in SOURCES:
        print(digest,path.as_posix())


if __name__ == '__main__':
    main()
