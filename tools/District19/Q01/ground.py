"""Replay against a read-only checkout. Run with -B and one numerical thread."""
import numpy as np
from shapely import MultiPoint, LineString, Polygon, polygons, union_all
from residual import digest, read, PIVOT, R


def surface(tri, points):
    """Return the highest projected Y and source triangle index at each XZ."""
    xz = points[:,[0,2]]
    height, index = np.full(len(xz), -np.inf), np.full(len(xz), -1)
    for i, t in enumerate(tri):
        a = t[:,[0,2]]
        if np.any(a.max(0)<xz.min(0)-1e-7) or np.any(a.min(0)>xz.max(0)+1e-7):
            continue
        uv = a[1:]-a[0]
        if abs(np.linalg.det(uv)) < 1e-10:
            continue
        w = (xz-a[0]) @ np.linalg.inv(uv)
        y = t[0,1]+w @ (t[1:,1]-t[0,1])
        ok = (w.min(1)>=-1e-8) & (w.sum(1)<=1+1e-8) & (y>height)
        height[ok], index[ok] = y[ok], i
    assert (index>=0).all()
    return height, index


def nearby(tri):
    lo,hi = [-1161, -300],[-1114,-210]
    return tri[((tri[:,:,[0,2]].max(1)>=lo) & (tri[:,:,[0,2]].min(1)<=hi)).all(1)]


def assets(pack, item):
    import geometry
    previous = geometry.save
    geometry.save = lambda *args: None
    try:
        for kind in ('glb','collision'):
            g = geometry.GLB(pack/item[kind])
            labels = [g.j['nodes'][i]['name'][:3] for i in g.j['scenes'][0]['nodes']
                      for _ in g.j['meshes'][g.j['nodes'][i]['mesh']]['primitives']]
            parts = list(g.meshes(collision_only=kind=='collision'))
            yield {key:np.vstack([v['pos'][idx].astype(float) + PIVOT
                                  for name,(_,v,idx) in zip(labels,parts,strict=True) if name==key])
                   for key in sorted(set(labels))}
    finally:
        geometry.save = previous


def terrain(base, pack, item, visual, collision):
    from probe import load_part
    q = base/'Assets/StreamingAssets/quarters'
    cfg, d = read(q/'q01_override.json'), read(q/'district.json')
    origin = {m['cache']:m['origin_world'] for m in cfg['modules']}
    assert cfg['house_ids'].count(274846178)==1 and d['cells'].count('Q01')==1
    assert d['origin_world']==origin['q01_ground.bytes']==[-1219.,35.,-356.]
    src = read(base/'tools/Q01/source.json')
    centers = {}
    for key, number in [('274846178','50'),('274846129','31')]:
        obj = src['buildings'][key]
        assert obj['module']==2 and obj['address'].endswith(' '+number)
        centers[key] = np.mean(obj['points'][:-1],axis=0).tolist()
    road = LineString(src['roadways']['46033690']['points'])
    assert road.crosses(LineString(list(centers.values())))
    assert next(p for p in cfg['road_profiles'] if p['id']==46033690)['width_m']==6.
    v = np.asarray(d['walk_vertices'],'<f4').astype(float) + d['origin_world']
    t = v[np.asarray(d['walk_triangles']).reshape(-1,3)]
    valid = ((t[:,:,[0,2]].max(1)>=[-1161,-278]) & (t[:,:,[0,2]].min(1)<=[-1114,-210])).all(1)
    walk = t[valid]
    layers = {}
    for key in ['q01_ground.bytes','q01_roads_seams_nw.bytes']:
        v,g = load_part(q/key)
        for name,_,idx in g:
            if name.startswith('paint_') or name=='road_worn':
                continue
            tr = nearby(v[idx,:3].astype(float) + origin[key])
            if len(tr):
                layers[name]=tr
    render = np.vstack(list(layers.values()))
    roads = {k:union_all(polygons(tr[:,:,[0,2]])) for k,tr in layers.items() if k in ('gravel_road','road_shoulder')}
    results = dict(centers_xz=centers, pivot_minus_50_xz=(PIVOT[[0,2]]-centers['274846178']).tolist())
    for kind, groups in [('visual',visual),('solid',collision)]:
        pts = np.vstack(list(groups.values())).reshape(-1,3)
        lo,hi = pts.min(0),pts.max(0)
        assert lo[0]>=-1369 and hi[0]<-1069 and lo[2]>=-506 and hi[2]<-206
        hull = MultiPoint(pts[:,[0,2]]).convex_hull
        distance = {key:hull.distance(val) for key,val in roads.items()}
        assert distance['road_shoulder']>.18 and distance['gravel_road']>.83
        results[kind] = dict(bounds_xyz=[lo.tolist(),hi.tolist()], hull_clearance_m=distance,
                             axis_m=hull.distance(road),opposite_plate_m=hull.distance(Polygon(src['buildings']['274846129']['points'])))
    cams, records, poses = read(pack/'cameras.json'), read(pack/'views.json'), read(pack/'poses.json')
    points, labels = [item['front_eye']], ['placement']
    for name, cam in cams.items():
        rec = records[name]
        assert rec['image']==digest(pack/'previews'/(name+'.png')) and rec['pose']==poses[name]
        assert rec['glb']==digest(pack/item['glb']) and rec['terrain']==digest(pack/'context.json')
        assert rec['renderer']==digest(pack/'raster.py')
        for k,j in [('eye',0),('target',1)]:
            assert np.max(abs((np.array(poses[name][j])[[0,2,1]] @ R + PIVOT)-cam[k]))<1e-6
        if name not in ('garden','overhead'):
            labels.append(name)
            points.append(cam['eye'])
    xyz = np.array(points)
    h,ids = surface(walk,xyz)
    delta = xyz[:,1]-h-1.72
    assert max(abs(delta))<.0001
    results['camera'] = {name:dict(eye=point.tolist(),walk_y=float(y),district_triangle=int(np.flatnonzero(valid)[i]),
                                    exact_eye_y=float(y+1.72),height_error_m=float(err))
                         for name,point,y,i,err in zip(labels,xyz,h,ids,delta)}
    results['front_replay'] = dict(target=cams['front']['target'],verticalFov=cams['front']['vfov'],
                                   resolution=cams['front']['resolution'],compass=cams['front']['compass_deg'],
                                   pitch_up=cams['front']['pitch_deg'],height_change_required=False)
    patches = np.vstack([visual[k] for k in ('G01','G02','Y01','Y02','Y03','Y04')])
    pts = np.unique(np.vstack([patches.reshape(-1,3), patches.mean(1)]),axis=0)
    wh,_ = surface(walk,pts)
    offset = pts[:,1]-wh
    assert np.max(abs(offset-.015)) < .0001
    combined = np.vstack([pts,xyz])
    wh,_ = surface(walk,combined)
    rh,_ = surface(render,combined)
    assert np.max(abs(rh-wh)) < .0001
    results['yard'] = dict(samples=len(pts),offset_m=[float(offset.min()),float(offset.max())],
                           max_walk_render_delta_m=float(np.max(abs(rh-wh))))
    results['low_points'] = {}
    for key in ['H01','H04','G03','Y05','F01','F02','F03','F04','F05']:
        pts = np.unique(collision[key].reshape(-1,3),axis=0)
        y,_ = surface(walk,pts)
        i = np.argmin(pts[:,1]-y)
        results['low_points'][key] = dict(xyz=pts[i].tolist(),walk_y=float(y[i]),offset_m=float(pts[i,1]-y[i]))
        assert (0 < pts[i,1]-y[i] < .095) if key in ('F01','F02','F03') else (pts[i,1]-y[i]<.001)
    return results
