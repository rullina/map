"""Check the active September strip, separate alternative dates and vehicle clearances."""
import math
import struct
import numpy as np
import shapely as sh
from contacts_xz import footprint
from residual import STRIP, digest, read
from trace_ids import trace


def payload(path, obj):
    mesh = obj['mesh']
    assert not mesh.get('lower') and digest(path)==mesh['sha256']
    raw = path.read_bytes()
    tag,n,ni,nm = struct.unpack_from('<4sIII',raw)
    assert (tag,n,ni,nm) == (b'TVD1',mesh['vertices'],3*mesh['triangles'],len(mesh['materials']))
    xyz = np.ndarray((n,3),'<f4',raw,16,(36,4))
    idx = np.frombuffer(raw,'<u4',offset=16+n*36)
    assert len(idx)==ni and idx.max()<n and np.isfinite(xyz).all()
    a = math.radians(obj['yaw'])
    c,s = math.cos(a),math.sin(a)
    return xyz[np.unique(idx)] @ np.array([[c,0,-s],[0,1,0],[s,0,c]]) + obj['origin']


def run(base, pack, folder, visual, collision):
    from probe import load_part
    result = trace(base,folder)
    q = base/'Assets/StreamingAssets/quarters'
    details = q.parent/'Details'
    hints = read(pack/'suppression.json')
    assert result['plants']=={key:rec['faces'] for key,rec in hints['plants']['candidates'].items()}
    shapes = {k:footprint(t) for k,t in collision.items()}
    yards = {k:footprint(visual[k]) for k in ('G01','G02','Y01','Y02','Y03','Y04')}
    for a in list(shapes.values())+list(yards.values()):
        sh.prepare(a)
    parcel = sh.convex_hull(sh.multipoints(np.vstack(list(visual.values())).reshape(-1,3)[:,[0,2]]))
    bodies = sh.union_all(list(shapes.values()))
    records = {}
    for obj in read(details/'index.json')['objects']:
        if obj['owner'] not in ('T11','T12','T13','T15','V01','V02'):
            continue
        m = obj['mesh']
        xyz = payload(details/m['file'],obj)
        xz = xyz[:,[0,2]]
        hull = sh.convex_hull(sh.multipoints(xz))
        active = obj['mode'] in ('strip','parking')
        report = dict(frame0=active,epoch=obj['epoch'],mode=obj['mode'],solid=obj['solid'],
                      sha256=m['sha256'],visual_hull_gap_m=hull.distance(parcel),
                      body_hull_gap_m=hull.distance(bodies))
        if obj['kind']=='car':
            assert report['visual_hull_gap_m']>0 and obj['solid']
        else:
            assert not obj['solid']
            if hull.intersects(parcel):
                for key,polys in [('over_yard',yards),('over_solid',shapes)]:
                    report[key] = {name:int(num) for name,poly in polys.items()
                                   if hull.intersects(poly) and
                                   (num:=sh.intersects_xy(poly,xz[:,0],xz[:,1]).sum())}
            if active:
                assert report['body_hull_gap_m']>0
        records[obj['key']]=report
    assert len(records)==23 and sum(t['frame0'] for t in records.values())==12
    # Six old school cars are replaced together. Verify every retained face.
    v,groups = load_part(q/'q01_optional.bytes')
    a,remainder = load_part(details/'parking-clear.bytes')
    keep = [(n,r,t) for n,r,t in groups if not n.startswith('car_')]
    for (n,r,t),(k,col,idx) in zip(keep,remainder,strict=True):
        assert (n,r)==(k,col) and np.array_equal(v[t],a[idx])
    cars = np.vstack([v[t,:3] for n,r,t in groups if n.startswith('car_')])+[-1219,35,-356]
    gap = sh.convex_hull(sh.multipoints(cars.reshape(-1,3)[:,[0,2]])).distance(parcel)
    assert len(cars)==2952 and gap>0
    # Frame 0 uses the strip residual, never the school gate or the raw plants.
    v,groups = load_part(q/'q01_vegetation.bytes')
    a,remainder = load_part(details/STRIP)
    import csv
    mask = base/'docs/District15/plant-mask.csv'
    rows = [row for row in csv.DictReader(mask.read_text(encoding='utf-8-sig').splitlines())
            if row['owner'] in ('T11','T12','T13','T15')]
    for (n,r,t),(k,col,idx) in zip(groups,remainder,strict=True):
        keep = np.ones(len(t),bool)
        for row in rows:
            if row['material']==n:
                keep[int(row['first']):int(row['last'])+1] = False
        assert (n,r)==(k,col) and np.array_equal(v[t[keep]],a[idx])
    gap_car = gap
    from rays import hits
    lo,hi = np.asarray(parcel.bounds).reshape(2,2)
    bounds = []
    for obj in read(details/'index.json')['objects']:
        if obj['key'] in records:
            continue
        for mesh in [obj['mesh'],obj['mesh'].get('lower')]:
            if mesh:
                center = np.array(obj['origin'])[[0,2]]
                radius = np.linalg.norm(np.maximum(np.abs(mesh['low']),np.abs(mesh['high']))[[0,2]])
                gap = np.linalg.norm(np.maximum(0,np.maximum(lo-center,center-hi)))-radius
                assert gap>0
                bounds.append((float(gap),obj['key']))
    result['outside_study_bounds'] = dict(near_and_lower=len(bounds),min_gap_and_key=min(bounds))
    for key in ('T12-W2','T12-N1'):
        obj, = [d for d in read(details/'index.json')['objects'] if d['key']==key]
        assert not records[key]['frame0']
        xyz = payload(details/obj['mesh']['file'],obj)
        for point in xyz[sh.intersects_xy(shapes['F05'],xyz[:,0],xyz[:,2])]:
            if all(len(hits(collision['F05'],point,point+[dx,0.,0.]))%2 for dx in (-20.,20.)):
                records[key]['diagnostic_vertex_in_F05'] = point.tolist()
                break
        assert 'diagnostic_vertex_in_F05' in records[key]
    result.update(dated=records,raw_car_faces_removed=len(cars),raw_car_hull_gap_m=gap_car,
                  retained_strip_masks=sorted({int(row['line']) for row in rows}),
                  mask_sha256=digest(mask),optional_sha256=digest(q/'q01_optional.bytes'))
    return result
