"""Create three swap-in Q01M parts for Q01-274846178 in September frame 0."""
from pathlib import Path
import hashlib
import json
import math
import numpy as np

PIVOT = np.array([-1136.19, 36., -249.92])
A = math.radians(15.8)
R = np.array([[math.cos(A), 0, math.sin(A)], [0, 1, 0], [-math.sin(A), 0, math.cos(A)]])
ROW, FENCE, STRIP = 'q01_g3_ne_row.bytes', 'q01_static_details.bytes', 'plants-strip.bytes'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def solid(name):
    # Relevant subset of TavdaQuarterMesh.Solid, pinned below.
    return not (name.startswith(('trim_window', 'foliage_', 'bush_', 'print_', 'paint_', 'bloom_'))
                or name in ('glass_s1', 'court_net', 'road_worn', 'stadium_grass', 'stadium_track_clay'))


def joint(vertices, origin, x):
    """Clip three panel surfaces. Turn the retained edge into F04, ending inside its post."""
    direction = 1 if x < 0 else -1
    local = (vertices[:, :, :3].astype(float) + origin - PIVOT) @ R.T
    result, seam = [], []

    def face(a, b, c, outward):
        normal = np.cross(b-a, c-a)
        if normal @ outward < 0:
            b, c, normal = c, b, -normal
        normal /= np.linalg.norm(normal)
        assert normal @ outward > .95
        result.extend(np.r_[v @ R + PIVOT - origin, normal @ R] for v in (a, b, c))

    for tri, source in zip(local, vertices):
        d = direction * (tri[:, 0] - x)
        assert min(d) < 0 < max(d)
        poly = []
        for j in range(3):
            a, b = tri[j-1], tri[j]
            if d[j-1] * d[j] < 0:
                point = a + (b-a) * d[j-1] / (d[j-1]-d[j])
                seam.append(point)
                poly.append(point)
            if d[j] < 0:
                poly.append(b)
        for j in range(1, len(poly)-1):
            face(poly[0], poly[j], poly[j+1], source[0, 3:] @ R.T)
    assert len(result) == 27
    # First two triangles are the north surface, then two south and two top.
    sides = np.array(seam[:8]).reshape(2, 4, 3)
    edge = sorted(sides, key=lambda a: direction * a[0, 2])
    (far, near) = [(row[row[:, 1].argmin()], row[row[:, 1].argmax()]) for row in edge]
    assert .043 < abs(far[0][2]-near[0][2]) < .045
    end = -10.87
    assert direction * (end-near[0][2]) > .05
    dx = direction * .044
    # Follow the old panel slope around the bend. No doubled vertical end face.
    low, high = far
    outer = [low, low+[dx,0,0], np.array([x+dx,low[1],end])]
    inner = [near[0], np.array([x,near[0][1],end])]
    top = [high, high+[dx,0,0], np.array([x+dx,high[1],end]),
           np.array([x,near[1][1],end]), near[1]]
    for a,b,c,d,n in [
        (*outer[:2],top[1],top[0],[0,0,-direction]),
        (*outer[1:],top[2],top[1],[direction,0,0]),
        (*inner,top[3],top[4],[-direction,0,0]),
        (outer[2],inner[1],top[3],top[2],[0,0,direction])]:
        face(a,b,c,np.array(n))
        face(a,c,d,np.array(n))
    for i,j,k in [(0,1,4),(1,2,4),(2,3,4)]:
        face(top[i],top[j],top[k],np.array([0,1,0]))
    out = np.asarray(result, '<f4').reshape(-1,3,6)
    n = np.cross(out[:,1,:3]-out[:,0,:3], out[:,2,:3]-out[:,0,:3])
    assert np.all(np.sum(n*out[:,0,3:],axis=1) > 1e-7)
    return out, dict(local_x=x, cut_world=(np.array([low,high,*near]) @ R + PIVOT).tolist(),
                     post_axis_xz=(np.array([x,0,end]) @ R + PIVOT)[[0,2]].tolist(),
                     clipped=9, return_faces=11)


def build(base, pack, folder):
    import probe
    q = base/'Assets/StreamingAssets/quarters'
    details = q.parent/'Details'
    assert digest(base/'Assets/Scripts/Tavda/TavdaQuarterMesh.cs') == 'ba9bb5128ed615e6e5b9454be564ad79d83e38734b4e9e1212552d6e0a182baa'
    assert digest(pack/'suppression.json') == 'c6013fd8f917057ec22af0a2dd0eb1340904adc8e1ddb437859593142d47da7f'
    old = read(pack/'suppression.json')
    for key, pin in old['source_sha256'].items():
        assert digest(q/key) == pin
    assert digest(details/STRIP) == 'dd5eb6fe9a48eb5a7ff3a5e71baab5925e225781687eac1038265a5c3decf4c7'
    origins = {m['cache']:m['origin_world'] for m in read(q/'q01_override.json')['modules']}
    strip, = [s for s in read(details/'index.json')['parts'] if s['file']==STRIP]
    assert strip['solid'] and strip['mode']=='strip' and strip['origin']==origins['q01_vegetation.bytes']
    origins[STRIP] = strip['origin']
    cuts = {ROW:old['proxy']['faces'], FENCE:old['frontage']['candidate_faces'],
            STRIP:{'bark_trunk':[1653,1671], 'foliage_dark':[1734,1835], 'bush_green':[3300,3329]}}
    raw, groups = probe.load_part(q/'q01_vegetation.bytes')
    plants = {k:raw[t] for k,_,t in groups}
    records = {}
    for key, ranges in cuts.items():
        path = (details if key==STRIP else q)/key
        origin = origins[key]
        vertices, groups = probe.load_part(path)
        removed = physical = 0
        extra, remaining, joints = [], [], {}
        for name, rgb, idx in groups:
            if name in ranges:
                a,z = ranges[name]
                assert 0 <= a <= z < len(idx)
                if key==STRIP:
                    line = '345' if name=='bush_green' else '142'
                    i,j = old['plants']['candidates'][line]['faces'][name]
                    assert np.array_equal(vertices[idx[a:z+1]], plants[name][i:j+1])
                removed += z-a+1
                if solid(name):
                    physical += z-a+1
                if key==FENCE and name in ('fence_wood','fence_grey'):
                    x = -19.8 if name=='fence_wood' else 9.29
                    add, joints[name] = joint(vertices[idx[z-5:z+1]], origin, x)
                    first = len(vertices) + len(extra)
                    extra.extend(add.reshape(-1,6))
                    new = np.arange(first, first+add.shape[0]*3).reshape(-1,3)
                else:
                    new = np.empty((0,3),dtype=int)
                idx = np.vstack((idx[:a], idx[z+1:], new))
            if len(idx):
                remaining.append((name,rgb,idx))
        assert (removed,physical)=={ROW:(172,88),FENCE:(170,170),STRIP:(151,19)}[key]
        if extra:
            vertices = np.vstack([vertices, np.asarray(extra,'<f4')])
        used, inverse = np.unique(np.concatenate([i.ravel() for _,_,i in remaining]), return_inverse=True)
        parts = np.split(inverse.reshape(-1,3), np.cumsum([len(i) for _,_,i in remaining])[:-1])
        target = folder/('Q01-274846178-'+key)
        probe.write_part(target,vertices[used],[(k,c,t) for (k,c,_),t in zip(remaining,parts,strict=True)])
        v2,g2 = probe.load_part(target)
        assert len(v2)==len(used) and np.array_equal(v2,vertices[used])
        for (k,r,i),(name,col,t) in zip(remaining,g2,strict=True):
            assert (k,r)==(name,col) and np.array_equal(vertices[i],v2[t])
        records[key] = dict(file=target.name,origin=origin,source_sha256=digest(path),
                            sha256=digest(target),vertices=len(v2),triangles=sum(len(t) for _,_,t in g2),
                            solid=True,remove_inclusive=ranges,removed=removed,removed_solid=physical,
                            added_solid=len(extra)//3,joints=joints)
    return records
