"""Offline Q01 P31A evidence. Run with -B in a writable scratch directory."""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import struct
import sys
import tempfile

for key in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[key] = '1'
import numpy as np
from PIL import Image
import shapely as sh

ORIGIN = np.array([-1109., 36., -282.18])
angle = np.deg2rad(15.4)
U = np.array([np.cos(angle), 0, np.sin(angle)])
V = np.array([-np.sin(angle), 0, np.cos(angle)])
UP = np.array([0., 1., 0.])
SITE = '274846130'
PINS = {}


def pin(f):
    digest = hashlib.file_digest
    with f.open('rb') as stream:
        value = digest(stream, 'sha256').hexdigest()
    for root, label in [(BASE, 'Base'), (PACK.parent, 'Model16')]:
        if f.is_relative_to(root):
            PINS[label + '/' + f.relative_to(root).as_posix()] = value
            break
    return value


def read(f):
    pin(f)
    return json.loads(f.read_bytes())


def inspect(kind, item):
    file = PACK/item[kind]
    solid = kind == 'collision'
    meta = geometry.bake(file, file.stem, 'collision' if solid else 'building')
    assert not meta['opposed'] and not meta['degenerate']
    raw = (geometry.TARGET/meta['file']).read_bytes()
    magic, nv, ni, nm = struct.unpack_from('<4sIII', raw)
    assert (magic, nv, ni, nm) == (b'TVD1', meta['vertices'], 3*meta['triangles'], len(meta['materials']))
    vert = np.frombuffer(raw, geometry.LAYOUT, nv, 16)
    idx = np.frombuffer(raw, '<u4', offset=16+nv*36).reshape(-1, 3)
    assert idx.size == ni and idx.max() < nv and np.all(vert['color'] == 255)
    model = geometry.GLB(file)
    desc = model.j
    names = [node['name'] for node in desc['nodes']
             for _ in desc['meshes'][node['mesh']]['primitives']]
    assert desc['scenes'][0]['nodes'] == list(range(len(desc['nodes'])))
    parts = {}
    cursor = 0
    batches = {}
    for name, (material, v, i) in zip(names, model.meshes(collision_only=solid), strict=True):
        assert np.array_equal(v, vert[cursor:cursor+len(v)])
        batches.setdefault(material['name'], []).append(i.astype('int64')+cursor)
        cursor += len(v)
        parts.setdefault(name, []).append(v['pos'][i].astype(float)+ORIGIN)
    assert cursor == nv and np.array_equal(idx, np.concatenate([np.concatenate(b) for b in batches.values()]))
    parts = {k: np.concatenate(v) for k,v in parts.items()}
    t = vert['pos'][idx].astype(float)
    cr = np.cross(t[:,1]-t[:,0], t[:,2]-t[:,0])
    length = np.linalg.norm(cr, axis=1)
    dot = np.einsum('ij,ikj->ik', cr/length[:,None], vert['norm'][idx])
    uv = vert['uv'][idx].astype(float)
    det = abs(np.linalg.det(uv[:,1:]-uv[:,:1]))
    assert dot.min() > .999 and det.min() > 1e-13
    volumes = []
    for name, tr in parts.items():
        a,b,c = (tr-ORIGIN).transpose(1,0,2)
        cross = np.cross(b-a,c-a)
        if solid or name.startswith(('H','Y05','F','G03','G04')):
            volumes.append(float(np.sum(a*cross)/6))
        elif not name.startswith('V'):
            assert np.all(cross[:,1] > 0)
    assert min(volumes) > 0
    spec = read(PACK/'materials.json')
    packed = read(PACK/'packed.json')
    images = desc.get('images', [])
    if not solid:
        assert nm == len(spec) == 22 and len(images) == 44
        for mat in meta['materials']:
            name = mat['name'].removeprefix('31A ')
            ref = spec[name]
            assert mat['rough'] == ref['roughness'] and mat['metallic'] == ref['metallic']
            assert mat['both'] == (name in ('Moss','Olive','Lime')) and not mat['cutoff']
            for slot, ext, space in [('albedo','.jpg','sRGB'), ('normal','-n.png','Non-Color')]:
                source = PACK/'maps'/(name+ext)
                data = (geometry.TARGET/'Textures'/mat[slot]).read_bytes()
                assert data == source.read_bytes() and packed['materials'][source.name] == space
                with Image.open(io.BytesIO(data)) as im:
                    assert im.size == (ref['pixels'],)*2
                    im.verify()
    assert (len(parts),len(idx)) == ((9,960) if solid else (42,135671))
    xyz = t.reshape(-1,3)+ORIGIN
    lo, hi = xyz.min(0), xyz.max(0)
    assert lo[0] > -1369 and hi[0] < -1069 and lo[2] > -506 and hi[2] < -206
    return parts, dict(tvd1_sha256=meta['sha256'], vertices=nv, triangles=len(idx),
                       materials=nm, embedded_images=len(images), nodes=len(parts),
                       min_corner_normal_dot=float(dot.min()), min_uv_det=float(det.min()),
                       min_area_m2=float(length.min()/2), positive_volume_groups=len(volumes),
                       min_group_volume_m3=min(volumes), bounds_xyz=[lo.tolist(),hi.tolist()])


def select(parts, prefixes):
    return np.concatenate([v for n,v in parts.items() if n.startswith(prefixes)])


def heights(tris, xz):
    """Barycentric height on actual XZ triangles. Preserve float32 local input."""
    faces = tris[:,:,::2]
    ids = np.where(((faces.max(1)>=xz.min(0)-1e-7)&(faces.min(1)<=xz.max(0)+1e-7)).all(1))[0]
    faces, tris = faces[ids], tris[ids]
    y = np.full(len(xz),np.nan)
    for t, h in zip(faces, tris[:,:,1]):
        ids = np.flatnonzero(((xz >= t.min(0)-1e-7) & (xz <= t.max(0)+1e-7)).all(1))
        if not len(ids):
            continue
        edges = t[1:]-t[0]
        if abs(np.linalg.det(edges)) < 1e-10:
            continue
        w = (xz[ids]-t[0]) @ np.linalg.inv(edges)
        keep = (w.min(1)>=-1e-7) & (w.sum(1)<=1.0000001)
        y[ids[keep]] = h[0]+w[keep]@(h[1:]-h[0])
    assert np.isfinite(y).all(), xz[np.isnan(y)][:3]
    return y


def terrain(visible, solid, item, caches):
    district = read(Q/'district.json')
    walk = (np.array(district['walk_vertices'], '<f4').astype(float)+district['origin_world'])[
        np.array(district['walk_triangles']).reshape(-1,3)]
    near = walk[(walk[:,:,0].max(1)>-1140)&(walk[:,:,0].min(1)<-1070)&
                (walk[:,:,2].max(1)>-335)&(walk[:,:,2].min(1)<-245)]
    patches = select(visible, ('G01','G02','Y01','Y02','Y03','Y04','Y06'))
    samples = np.vstack((patches.mean(1), patches.reshape(-1,3)))
    ground = caches['q01_ground.bytes']['terrain_grass']
    xz = samples[:,::2]
    y = heights(near, xz)
    diff = np.abs(y-heights(ground,xz))
    lift = samples[:,1]-y
    assert diff.max() < .001 and np.max(abs(lift-.015)) < .001
    foundations = {}
    for k in ('H01','Y05','G03','F04'):
        for kind, data in [('visible',visible),('solid',solid)]:
            t = select(data,k).reshape(-1,3)
            feet = t[t[:,1]==t[:,1].min()]
            if k=='F04':
                # Group shafts and separate visual cap primitives by frontage position.
                t = t[np.argsort(t@U)]
                posts = np.split(t, np.where(np.diff(t@U)>.5)[0]+1)
                assert len(posts)==12
                feet = np.concatenate([post[post[:,1]==post[:,1].min()] for post in posts])
            depths = heights(near, feet[:,::2])-feet[:,1]
            assert depths.min()>0, (k,kind,depths)
            foundations[k+'_'+kind] = [float(depths.min()),float(depths.max())]
    cameras = {}
    for name, eye in [('placement',item['front_eye'])]+[(k,v['eye']) for k,v in
            read(PACK/'cameras.json').items() if k in ('front','east','west','rear','zavodskaya')]:
        h = float(heights(walk,np.array([eye[::2]]))[0])
        cameras[name] = dict(original_xyz=eye, walk_y=h, height_m=eye[1]-h,
                             delta_to_1_72_m=h+1.72-eye[1], eye_1_72_xyz=[eye[0],h+1.72,eye[2]])
    assert abs(cameras['placement']['delta_to_1_72_m'])<.001
    return near, dict(samples=len(y), max_ground_walk_delta_m=float(diff.max()),
                      ground_patch_lift_m=[float(lift.min()),float(lift.max())],
                      foundation_corner_burial_m=foundations, cameras=cameras, target_xyz=item['target'])


def ray(tr, start, direction, limit):
    """Front-face triangle intersection on the imported geometry."""
    a,b,c = tr.transpose(1,0,2)
    e, f = b-a, c-a
    p = np.cross(direction,f)
    det = (e*p).sum(1)
    ids = np.flatnonzero(det>1e-10)
    d = start-a[ids]
    q = np.cross(d,e[ids])
    u = (d*p[ids]).sum(1)/det[ids]
    v = (q@direction)/det[ids]
    r = (q*f[ids]).sum(1)/det[ids]
    ok = (u>=-1e-8)&(v>=-1e-8)&(u+v<=1.00000001)&(r>=0)&(r<=limit)
    if ok.any():
        return (start+r[ok].min()*direction).tolist()


def probes(visible, solid, walk):
    results = {}
    for label, visual, physical, x,z,normal in [
        ('street','H02 South','H01',.51,4.71,V), ('east','H02 East','H01',5.29,-.87,U),
        ('rear','H02 North','H01',1.44,-4.71,-V), ('west','H02 West','H01',-5.29,.4,-U),
        ('wing','Y05','Y05',-8.2,4.72,V), ('cover','G03','G03',0,-11.55,V),
        ('left_leaf','F02','F02',-12,0,V), ('right_leaf','F02','F02',-10.13,0,V),
        ('wicket','F03','F03',-6.1,0,V), ('fence','F01','F01',2.62,0,V)]:
        if visual.startswith('F'):
            z = 8.857+.0234*x
        at = ORIGIN+x*U+z*V
        at[1] = heights(walk,at[None,::2])[0] + (1.15 if label!='cover' else .84)
        start = at+.58*normal
        result = dict(start_xyz=start.tolist(), direction=(-normal).tolist(), length_m=1.16)
        for key, data, part in [('visual',visible,visual), ('collision',solid,physical)]:
            hit = ray(select(data,part), start, -normal, 1.16)
            # The original centerline of these two tests falls between boards.
            if key=='visual' and label in ('left_leaf','fence'):
                assert hit is None
                for suffix,delta in [('minus',-.04),('plus',.04)]:
                    side = start+delta*U
                    board = ray(select(data,part),side,-normal,1.16)
                    assert board
                    result[suffix+'_board'] = dict(start_xyz=side.tolist(),hit_xyz=board)
                result['gap'] = 'board spacing with continuous closed collider'
            else:
                assert hit, (label,key,start)
            result[key+'_xyz'] = hit
        if label in ('wicket','left_leaf','right_leaf'):
            retained = np.concatenate([t for n,t in solid.items() if not n.startswith(('F02','F03'))])
            assert not ray(retained,start,-normal,1.16)
        results[label] = result
    return results

def hull(t):
    return sh.convex_hull(sh.multipoints(t[:,:,::2].reshape(-1,2)))


def ranges(record):
    if 'selection' in record:
        return {(file, r['material'],i) for file, rec in record['selection'].items()
                for r in rec['ranges'] for i in range(r['first'],r['stop'])}
    fields = [(record['proxy']['cache'], record['proxy']['faces']),
              (record['frontage']['cache'],record['frontage']['candidate_faces'])]
    fields += [(record['plants']['cache'],p['faces']) for p in record['plants']['candidates'].values()
               if p['action']=='mask']
    return {(file,m,i) for file,r in fields for m,(a,b) in r.items() for i in range(a,b+1)}


def separation(a,b):
    """Convex lower bound, then actual nearby projected triangles if envelopes touch."""
    ah,bh = hull(a), hull(b)
    gap = ah.distance(bh)
    if gap > 0:
        return {'hull_gap_m':gap}
    def strip(t,bounds):
        lo,hi = np.array(bounds).reshape(2,2)
        points = t[:,:,::2]
        near = points[((points.max(1)>=lo-.25)&(points.min(1)<=hi+.25)).all(1)]
        return sh.convex_hull(sh.polygons(near))
    x = strip(a,bh.bounds)
    y = strip(b,ah.bounds)
    gap = float(sh.STRtree(x).query_nearest(y,return_distance=True)[1].min())
    assert 0 < gap < .25, gap
    return {'hull_gap_m':0,'triangle_projection_gap_m':gap}


def spatial(parts, caches, masks, source):
    info = {}
    ours = ranges(masks)
    roads = caches['q01_roads_seams_nw.bytes']
    axes = [(row['id'],sh.LineString(source['roadways'][str(row['id'])]['points']),row['width_m']/2)
            for row in CONFIG['road_profiles']]
    static = caches['q01_static_details.bytes']['metal_fence_dark']
    for kind,data in parts.items():
        all_tr = np.concatenate(list(data.values()))
        envelope = hull(all_tr)
        gap, road = min((envelope.distance(line)-half, i) for i,line,half in axes)
        assert gap>0 and road==46033690
        actual = {m:float(sh.distance(sh.polygons(roads[m][:,:,::2]),envelope).min())
                  for m in ('gravel_road','road_shoulder','road_worn')}
        assert min(actual.values())>0
        posts = {}
        for side,start in [('west',5466),('east',5346)]:
            tr = static[start:start+10]
            fence = select(data,'F01')
            dist = float(sh.distance(sh.convex_hull(sh.polygons(fence[:,:,::2])),hull(tr)).min())
            posts[side] = dict(center_xyz=tr.mean((0,1)).tolist(), nearest_fence_xz_m=dist)
        info[kind] = dict(min_axis_less_half_width_m=gap, way=road,
                          surface_hull_clearance_m=actual, retained_posts=posts)
    for name in ('P31','P33','Q01','Q01P'):
        folder = PACK.parent/name
        item, = read(folder/'placement.json')['objects']
        other = ranges(read(folder/'suppression.json'))
        assert not ours.intersection(other) and item['yaw']==0
        record = info[name] = dict(common_mask_faces=0)
        for kind, data in parts.items():
            path = folder/item[kind]
            pin(path)
            tris = np.concatenate([v['pos'][i].astype(float)+item['world_xyz']
                    for _,v,i in geometry.GLB(path).meshes(collision_only=True)])
            record[kind] = separation(np.concatenate(list(data.values())),tris)
    return info


def surroundings(visible, solid, caches, masks, item):
    """Screen retained Q01 modules, with the original Q01 vegetation variant."""
    keys = ranges(masks)
    vis = np.concatenate(list(visible.values()))
    body = np.concatenate(list(solid.values()))
    bounds = hull(vis)
    blockers = {}
    candidates = {}
    for name, groups in caches.items():
        if name.startswith('q01_floor_'):
            continue
        for mat,t in groups.items():
            keep = np.ones(len(t),bool)
            remove = [i for file,m,i in keys if file==name and m==mat]
            keep[remove] = False
            if not keep.any():
                continue
            tr = t[keep]
            label = name+'/'+mat
            if name not in ('q01_ground.bytes','q01_roads_seams_nw.bytes'):
                # Broad phase projected against the entire lot, including planting and ground patches.
                ids = np.where(sh.intersects(sh.convex_hull(sh.polygons(tr[:,:,::2])),bounds))[0]
                if len(ids):
                    near = tr[ids]
                    nearby = sh.convex_hull(sh.polygons(near[:,:,::2]))
                    tree = sh.STRtree(nearby)
                    cross = {}
                    for group,part in {**visible,**{'solid '+k:v for k,v in solid.items()}}.items():
                        hits = tree.query(sh.convex_hull(sh.polygons(part[:,:,::2])),predicate='intersects')
                        if hits.size:
                            tri = np.unique(hits[1])
                            src = np.where(keep)[0][ids[tri]]
                            owner, line, low, high = {'bush_green':('P31',303,2370,2400),
                                'foliage_green':('P33',247,5814,5916)}[mat]
                            assert src.min()>=low and src.max()<high
                            point = (BASE/'tools/Q01/plants.csv').read_text().splitlines()[line-1]
                            plant = read(PACK.parent/owner/'suppression.json')['plants']['candidates'][str(line)]
                            assert plant['csv']==point and plant['action']=='mask'
                            assert plant['faces'][mat]==[low,high-1]
                            assert group.startswith(('Y06','G01'))
                            cross[group] = dict(faces=len(src), owner=owner, line=line)
                    candidates[label] = dict(hull_faces=int(len(ids)), projected_overlap=cross)
            blockers[label] = tr
    eye = np.array(item['front_eye'])
    station = np.array(read(PACK/'cameras.json')['zavodskaya']['eye'])
    tests = [('placement',eye,np.array(item['target']))]
    for tag, x,z in [('south',.51,4.71),('east1',5.29,-2.25),('east2',5.29,.62),('east3',5.29,2.59)]:
        tests.append((tag,station,ORIGIN+x*U+z*V+UP*1.12))
    views = {}
    for name, start, target in tests:
        aim = (target-start)/np.linalg.norm(target-start)
        hits = []
        for group, tr in {**blockers,**visible}.items():
            hit = ray(tr,start,aim,120)
            if hit is not None:
                hits.append((float(np.linalg.norm(hit-start)),group,hit))
        hits.sort()
        first = next(i for i,r in enumerate(hits) if r[1] in visible)
        views[name] = dict(start_xyz=start.tolist(),target_xyz=target.tolist(),
                           nearest_p31a=hits[first],before_p31a=hits[:first])
    assert views['placement']['nearest_p31a'][1].startswith('H02 South') and not views['placement']['before_p31a']
    assert views['east1']['before_p31a'][0][1].endswith('/glass_s1')
    # Test the two mutually exclusive foreground versions at the recorded station.
    other = PACK.parent/'P33'
    placement, = read(other/'placement.json')['objects']
    selection = read(other/'suppression.json')['proxy']
    assert selection['feature']=='274846134' and placement['yaw']==0
    model = geometry.GLB(other/placement['glb'])
    names = [n['name'] for n in model.j['nodes']
             for _ in model.j['meshes'][n['mesh']]['primitives']]
    assert model.j['scenes'][0]['nodes']==list(range(len(model.j['nodes'])))
    detailed = [(n,v['pos'][ix].astype(float)+placement['world_xyz'])
                for n,(_,v,ix) in zip(names,model.meshes(collision_only=True),strict=True)]
    old = [(m,caches[selection['cache']][m][a:b+1]) for m,(a,b) in selection['faces'].items()]
    for name, start, target in tests:
        aim = (target-start)/np.linalg.norm(target-start)
        for variant, parts in [('proxy_33',old),('model16_33',detailed)]:
            by_type = {}
            for group, tri in parts:
                hit = ray(tri,start,aim,views[name]['nearest_p31a'][0])
                if hit is not None:
                    tag = 'leaves' if 'leaves' in group else 'structure'
                    d = float(np.linalg.norm(hit-start))
                    if tag not in by_type or d<by_type[tag][0]:
                        by_type[tag] = [d,group,hit]
            views[name][variant] = by_type
    assert [n for n,r in views.items() if r['proxy_33']]==['east1']
    assert [n for n,r in views.items() if 'structure' in r['model16_33']]==['east1','east2']
    assert [n for n,r in views.items() if 'leaves' in r['model16_33']]==['east2','east3']
    pin(BASE/'Assets/Scripts/Tavda/TavdaParcels.cs')
    pin(BASE/'tools/District16/parcels.py')
    for preview in ['comparison.jpg','previews/cpu-west.jpg','previews/cpu-rear.jpg',
                    'previews/cpu-zavodskaya.jpg','previews/kirova.png','evidence.md']:
        pin(PACK/preview)
    s3 = next(v for v in read(PACK.parent/'P33/previews/views.json') if v['name']=='panorama-S3')
    pin(PACK.parent/'P33/previews/context-panorama-S3.jpg')
    for name, _, target in tests[1:]:
        start = np.array(s3['eye'])
        aim = (target-start)/np.linalg.norm(target-start)
        stop = np.linalg.norm(target-start)+.1
        assert all(ray(tr,start,aim,stop) is None for _,tr in detailed)
        surface = 'H03 East return | '+name[-1] if name.startswith('east') else 'H02 South'
        hit = ray(select(visible,surface),start,aim,stop)
        assert hit is not None
        views[name]['s3_p33_control'] = dict(start_xyz=start.tolist(),hit_xyz=hit,blocked_by_p33=False)
    pin(BASE/'tools/Q01/plants.csv')
    return dict(retained_hull_candidates=candidates, q01_only_sightlines=views)


def main():
    source = read(BASE/'tools/Q01/source.json')
    placement = read(PACK/'placement.json')
    item, = placement['objects']
    assert placement['cell']=='Q01' and item['feature']==SITE and item['id']=='P31A-'+SITE
    assert item['world_xyz']==ORIGIN.tolist() and item['yaw']==0 and item['replace']==[SITE]
    assert item['epoch']=='2024-09' and item['status']=='review'
    assert pin(PACK/'placement.json') in (PACK/'READY.txt').read_text()
    assert CONFIG['house_ids'].count(int(SITE))==1
    center = np.mean(source['buildings'][SITE]['points'][:-1],0)
    for file,digest in read(PACK/'packed.json')['sha256'].items():
        assert pin(PACK/file)==digest
    for name in ('geometry','common','probe'):
        pin(BASE/'tools/District15'/(name+'.py'))
    for name in ('TavdaQuarterMesh','TavdaStudies','TavdaWorldBootstrap'):
        pin(BASE/'Assets/Scripts/Tavda'/(name+'.cs'))
    masks = read(PACK/'suppression.json')
    caches = {}
    for module in CONFIG['modules']:
        name = module['cache']
        path = Q/name
        sha = pin(path)
        if name in masks['selection']:
            assert sha == masks['selection'][name]['sha256']
        v, groups = probe.load_part(path)
        caches[name] = {m:v[ix,:3].astype(float)+module['origin_world'] for m,_,ix in groups}
    result = dict(base='308c627be6149702612258d82ec5e3fb83acad2b', feature=SITE,
                  world_xyz=item['world_xyz'], yaw=0, plate_center_xz=center.tolist(),
                  epoch=item['epoch'], unity_tested=False, owner_accepted=False)
    with tempfile.TemporaryDirectory(dir=Path.cwd(),prefix='p31a-') as tmp:
        geometry.TARGET = Path(tmp)
        parts = {}
        for key in ('glb','collision'):
            parts[key], result[key] = inspect(key,item)
    walk, result['terrain'] = terrain(parts['glb'],parts['collision'],item,caches)
    result['rays'] = probes(parts['glb'],parts['collision'],walk)
    result['clearance'] = spatial(parts,caches,masks,source)
    result['context'] = surroundings(parts['glb'],parts['collision'],caches,masks,item)
    result['sha256'] = PINS
    return result


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Assertions required')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base',type=Path,required=True)
    parser.add_argument('--pack',type=Path,default=Path('D:/Unity/Projects/Tavda-Map/Model16/P31A'))
    args = parser.parse_args()
    BASE, PACK = args.base.resolve(),args.pack.resolve()
    Q = BASE/'Assets/StreamingAssets/quarters'
    CONFIG = read(Q/'q01_override.json')
    sys.path.insert(0,str(BASE/'tools/District15'))
    import geometry, probe
    print(json.dumps(main(),sort_keys=True,indent=1,allow_nan=False))
