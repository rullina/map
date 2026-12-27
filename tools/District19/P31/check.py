"""Offline P31 preflight. Both TVD1 bakes and all textures stay in memory."""
from pathlib import Path
import hashlib, io, json, struct, sys
from unittest.mock import patch

import numpy as np
from PIL import Image
import shapely as sh

if not __debug__:
    raise SystemExit("Checks require Python without -O")
root, pack = (Path(x).resolve() for x in sys.argv[1:3])
sys.path.insert(0, str(root/'tools/District15'))
import geometry
from common import QUARTERS, STREAM, sha, read
from probe import load_part

ID = '274846129'
q = read(QUARTERS/'q01_override.json')
parts = {m['cache']:m for m in q['modules']}
district = read(QUARTERS/'district.json')
placement = read(pack/'placement.json')
obj, = placement['objects']
origin = np.array(obj['world_xyz'])
assert (placement['cell'],obj['id'],obj['feature'],obj['replace'],obj['yaw'],obj['epoch']) == (
    'Q01','P31-'+ID,ID,[ID],0,'2024-09')
assert origin.tolist() == [-1138.,36.,-288.63] and q['house_ids'].count(int(ID)) == 1
assert sha(pack/'files.sha256') == 'ba30d1e8472bd2acdb4a4092cff95f5f6454580f511d42e4a98186af2738ffc0'
pins = {n:h for h,n in (s.split('  ',1) for s in (pack/'files.sha256').read_text().splitlines())}
previews = ['front.png','proxy-front.jpg']+['cpu-'+x+'.jpg' for x in ['west','east','rear','court','gate','side','overhead']]
files = [obj[k] for k in ('glb','collision','blend')]+['placement.json','materials.json','packed.json','cameras.json',
         'evidence.md','suppression.json']+['previews/'+n for n in previews]
for f in files:
    assert sha(pack/f) == pins[f],f
assert all(sha(pack/f) in (pack/'READY.txt').read_text() for f in ['placement.json','files.sha256'])
source = read(root/'tools/Q01/source.json')
center = np.mean(source['buildings'][ID]['points'][:-1], axis=0)
ground, street = q['terrain'], 'q01_roads_seams_nw.bytes'
inputs = [QUARTERS/f for f in [ground,street,'district.json','q01_override.json']]+[
    root/'tools/Q01/source.json',root/'tools/District15/geometry.py',root/'tools/District15/common.py',
    root/'tools/District15/probe.py',root/'Assets/Scripts/Tavda/TavdaStudies.cs']
report = dict(feature=ID,epoch=obj['epoch'],origin_xyz_m=origin.tolist(),ownership_xz_m=center.tolist(),
              yaw=0,model16={f:pins[f] for f in files},manifest_sha256=sha(pack/'files.sha256'),
              base_sha256={f.relative_to(root).as_posix():sha(f) for f in inputs})
materials = read(pack/'materials.json')
history = read(pack/'packed.json')

def load(kind,folder):
    solid = kind=='collision'
    f = folder/obj[kind]
    glb = geometry.GLB(f)
    j = glb.j
    assert j['scenes'][j['scene']]['nodes'] == list(range(len(j['nodes'])))
    labels = []
    for n in j['nodes']:
        assert set(n)=={'name','mesh'}
        labels.extend([n['name'][:3]]*len(j['meshes'][n['mesh']]['primitives']))
    for im in j.get('images',[]):
        raw = bytes(glb.view(im['bufferView'])[0])
        name = im['name']
        assert raw == (pack/'maps'/name).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == pins['maps/'+name]
        assert history['materials'][name] == ('sRGB' if name.endswith('.jpg') else 'Non-Color')
        with Image.open(io.BytesIO(raw)) as img:
            size = materials[name.split('.')[0].removesuffix('-n')]['pixels']
            assert img.size==(size,size)
            img.load()
    data, groups = {}, {}
    min_dot = min_uv = 1.
    def digest(path):
        return sha(path) if path==f else hashlib.sha256(data[path.name]).hexdigest()
    with patch.object(geometry,'save',lambda path,buf:data.__setitem__(path.name,buf)), patch.object(geometry,'sha',digest):
        baked = geometry.bake(f,f.stem,'collision' if solid else 'building')
        for name,(mat,v,i) in zip(labels,glb.meshes(collision_only=solid),strict=True):
            t = v['pos'][i].astype(float)
            cr = np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
            dot = np.einsum('ik,ijk->ij',geometry.unit(cr),v['norm'][i])
            min_dot = min(min_dot,float(dot.min()))
            uv = v['uv'][i].astype(float)
            min_uv = min(min_uv,float(abs(np.linalg.det(uv[:,1:]-uv[:,:1])).min()))
            if not solid:
                m = mat['name'].removeprefix('P31 ')
                assert [mat['metallic'],mat['rough']]==[materials[m]['metallic'],materials[m]['roughness']]
                assert mat['both']==(m in ('Lime','Moss','Olive')) and not mat['cutoff']
                for key,suffix in [('albedo','.jpg'),('normal','-n.png')]:
                    assert data[mat[key]] == (pack/'maps'/(m+suffix)).read_bytes()
                assert (v['color']==255).all()
            if name.startswith('Y') or name=='G01':
                assert (cr[:,1]>0).all()
            groups.setdefault(name,[]).append(t)
    tris = {k:np.concatenate(ts) for k,ts in groups.items()}
    raw = data.pop(baked['file'])
    magic,n,count,batches = struct.unpack_from('<4sIII',raw)
    assert (magic,n,count,batches)==(b'TVD1',baked['vertices'],3*baked['triangles'],len(baked['materials']))
    assert len(raw)==16+36*n+4*count and sha(f)==baked['source']
    assert hashlib.sha256(raw).hexdigest()==baked['sha256']
    assert not baked['degenerate'] and not baked['opposed'] and min_dot>.999 and min_uv>1e-13
    assert (count//3,batches,len(data),len(tris)) == ((1916,1,0,11) if solid else (78494,26,52,19))
    vol = {}
    for k,t in tris.items():
        if k.startswith(('H','F')) or k=='G03':
            vol[k] = float(np.einsum('ij,ij->',t[:,0],np.cross(t[:,1],t[:,2]))/6)
            assert vol[k]>0
    xyz = np.concatenate(list(tris.values())).reshape(-1,3)+origin
    assert (xyz[:,[0,2]]>=[-1369,-506]).all() and (xyz[:,[0,2]]<[-1069,-206]).all()
    report[kind] = dict(sha256=sha(f),tvd1_sha256=baked['sha256'],triangles=count//3,materials=batches,maps=len(data),
                        min_normal_dot=min_dot,min_abs_uv_det=min_uv,node_signed_m3=vol,
                        world_bounds=[xyz.min(0).tolist(),xyz.max(0).tolist()],opposed=0,degenerate=0)
    return {k:t+origin for k,t in tris.items()}

def surfaces(cache):
    v,g = load_part(QUARTERS/cache)
    return {m:v[i,:3]+parts[cache]['origin_world'] for m,_,i in g}

def project(t):
    p = sh.polygons(t[:,:,[0,2]])
    return sh.union_all(p[sh.area(p)>1e-10])

def heights(tris,points):
    # Work in double precision at the serialized positions. Never snap to a nearest vertex.
    xz = tris[:,:,[0,2]]
    lo,hi = xz.min(1),xz.max(1)
    chosen = np.all((hi>=points.min(0)-1e-6)&(lo<=points.max(0)+1e-6),axis=1)
    result = np.full(len(points),np.nan)
    for t,p,l,h in zip(tris[chosen],xz[chosen],lo[chosen],hi[chosen]):
        ids = np.where(np.all((points>=l-1e-7)&(points<=h+1e-7),axis=1))[0]
        if not len(ids): continue
        mat = p[1:]-p[0]
        if abs(np.linalg.det(mat))<1e-12: continue
        uv = (points[ids]-p[0]) @ np.linalg.inv(mat)
        inside = (uv.min(1)>=-1e-7)&(uv.sum(1)<=1.0000001)
        z = t[0,1]+uv[inside]@(t[1:,1]-t[0,1])
        old = result[ids[inside]]
        assert np.all(np.isnan(old)|(abs(old-z)<.001))
        result[ids[inside]] = z
    assert np.isfinite(result).all(),points[~np.isfinite(result)][:3]
    return result

def assess(vis,col):
    walk = (np.array(district['walk_vertices'])+district['origin_world'])[np.array(district['walk_triangles']).reshape(-1,3)]
    roads = surfaces(street)
    lane = project(np.concatenate([roads[k] for k in ['gravel_road','sand_road','unpaved_estimate','paving_asphalt','sidewalk_grey']]))
    shoulder = project(roads['road_shoulder'])
    terrain = np.concatenate(list(surfaces(ground).values()))
    for k,d in [('glb',vis),('collision',col)]:
        t = np.concatenate(list(d.values()))
        # A disjoint convex hull proves clearance for every triangle, including vertical panels.
        area = sh.MultiPoint(t[:,:,[0,2]].reshape(-1,2)).convex_hull
        for name,s in [('road_path',lane),('shoulder',shoulder)]:
            if area.intersects(s):
                area = project(t)
            report[k][name+'_gap_m'] = area.distance(s)
            report[k][name+'_overlap_m2'] = area.intersection(s).area
            assert area.disjoint(s), (name,k)
    pts = np.unique(np.concatenate(list(vis.values())+list(col.values())).reshape(-1,3)[:,[0,2]],axis=0)
    diff = abs(heights(terrain,pts)-heights(walk,pts))
    assert diff.max()<.001
    report['walk'] = dict(xz_count=len(pts),max_ground_delta_m=float(diff.max()),worst_xz=pts[diff.argmax()].tolist())
    report['contact'] = {}
    for name in ('H01','H04','H05','H06','F01','F04','G03'):
        pts = np.unique(col[name].reshape(-1,3),axis=0)
        gap = pts[:,1]-heights(walk,pts[:,[0,2]])
        assert (gap<-.02).sum()>=4
        report['contact'][name] = dict(deepest_xyz=pts[gap.argmin()].tolist(),gap_m=float(gap.min()),
                                       below_20mm=int((gap<-.02).sum()))
    patch_pts = np.unique(np.concatenate([t for k,t in vis.items() if k[0]=='Y' or k=='G01']).reshape(-1,3),axis=0)
    delta = patch_pts[:,1]-heights(walk,patch_pts[:,[0,2]])
    assert abs(delta-.015).max()<.0001
    report['overlay_bias_m'] = [float(delta.min()),float(delta.max())]
    report['camera'] = {}
    views = read(pack/'cameras.json')
    for k,eye in [('placement',obj['front_eye'])]+[(k,views[k]['eye']) for k in ('front','west','east','rear','side','gate')]:
        x,y,z = eye
        h = float(heights(walk,np.array([[x,z]]))[0])
        report['camera'][k] = dict(source_xyz=eye,walk_y=h,eye_m=y-h,delta_y_m=h+1.72-y,
                                   grounded_xyz=[x,h+1.72,z])
    report['camera']['placement']['target'] = obj['target']
    report['camera']['front'].update({k:views['front'][k] for k in ('target','resolution','vfov')})

def probe(mesh):
    # Rays from Pushkina along negative site y. Sites are rotated 15.5 degrees in the GLBs.
    a = np.radians(15.5)
    basis = np.array([[np.cos(a),np.sin(a)],[-np.sin(a),np.cos(a)]])
    local = {}
    for k,t in mesh.items():
        uv = (t[:,:,[0,2]]-origin[[0,2]]) @ basis.T
        r = np.stack((uv[:,:,0],t[:,:,1]-origin[1]),axis=2)
        det = np.linalg.det(r[:,1:]-r[:,:1])
        ok = abs(det)>1e-9
        local[k] = (r[ok,0],np.linalg.inv((r[:,1:]-r[:,:1])[ok]),uv[ok,:,1])
    def hits(x,h,lo,hi):
        found = {}
        for k,(start,inv,t) in local.items():
            w = np.einsum('ni,nij->nj',[x,h]-start,inv)
            y = t[:,0]+(w*(t[:,1:]-t[:,:1])).sum(1)
            sel = (w.min(1)>=-1e-6)&(w.sum(1)<=1.000001)&(y>=lo)&(y<=hi)
            if sel.any():
                X,Z = [x,y[sel].max()]@basis+origin[[0,2]]
                found[k] = [float(X),float(h+origin[1]),float(Z)]
        return found
    samples = {}
    for x,h,y,node in [(-2,.32,2.98,'H01'),(8,.12,2.92,'H04'),(12,.25,2.89,'H06'),
                       (8,-.12,-11.38,'H05'),(-1,.06,8.38,'F01'),(3.21,.19,2.96,'H04')]:
        samples[node+'@'+str(x)] = hits(x,h,y-.11,y+.11)[node]
    n=0
    for x in np.r_[np.linspace(3.21,4.97,25),np.linspace(5.05,6.79,25)]:
        node = 'F02' if x<5 else 'F03'
        for h in (-.49,.19,1.42):
            found = hits(x,h,3.16,3.37)
            assert set(found)=={node}
            samples.setdefault(node,found[node])
            n+=1
    for x in np.linspace(3.79,6.3,13):
        for h in (-.38,.19,1.09):
            assert set(hits(x,h,-10,12))<= {'F02','F03'}
    return dict(closed_then_clear_at_gate=n,no_other_solid_on_central_rays=39,world_xyz=samples)

def run(folder):
    vis,col = load('glb',folder),load('collision',folder)
    assess(vis,col)
    assert all(abs(c['delta_y_m'])<.001 for c in report['camera'].values())
    report['rays'] = {'glb':probe(vis),'collision':probe(col)}
    return vis,col

def gap(mesh,post):
    # Include vertical faces. The thin yard skin legitimately meets the legacy foot.
    xyz = np.concatenate([t for k,t in mesh.items() if k!='Y04'])
    footprints = sh.convex_hull(sh.multipoints(xyz[:,:,[0,2]]))
    return float(sh.distance(footprints,post).min())

baseline = run(pack)
if len(sys.argv)>3:
    dst = Path(sys.argv[3])
    assert sha(dst/'placement.json')==pins['placement.json']
    post = surfaces('q01_static_details.bytes')['metal_fence_dark'][5546:5556]
    footprint = sh.MultiPoint(post[:,:,[0,2]].reshape(-1,2)).convex_hull
    before = {k:report[k] for k in ('glb','collision')}
    revised = run(dst)
    after = {k:report[k] for k in before}
    for k,old,new in zip(before,baseline,revised):
        assert gap(old,footprint)==0
        assert old.keys()==new.keys()
        for n,t in old.items():
            changed = np.any(new[n]!=t,axis=2)
            if n!='F01':
                assert not changed.any()
            else:
                pts = np.unique(t[changed],axis=0)
                assert len(pts)==(8 if k=='glb' else 4)
                assert np.all(t[:,:,1]==new[n][:,:,1])
                assert np.linalg.norm(new[n]-t,axis=2).max()<.018
                distances = np.sort(sh.distance(sh.points(pts[:,[0,2]]),footprint))
                ref = [0.,0.,.01137275,.01137275]
                if k=='glb':
                    ref=[0.,0.]+ref+[.02166681,.02166681]
                np.testing.assert_allclose(distances,ref,atol=1e-8,rtol=0)
        for dt in (float,np.float32):
            port = {n:t.astype(dt) for n,t in new.items()}
            dist = gap(port,footprint)
            assert .0002<dist<.0006,dist
            after[k]['post_gap_m_'+np.dtype(dt).name]=dist
    assert after['glb']['sha256']=='b668b4059be266c2623b6a4f2fe5fad0785caac448878a7179d9ecf159bc66d7'
    assert after['collision']['sha256']=='1df3a247abd6023d404d94344909240b6857bbb064461c8fdd7f479fff174735'
    report['original_tvd1_sha256'] = {k:v['tvd1_sha256'] for k,v in before.items()}
    report['post_source_sha256'] = sha(QUARTERS/'q01_static_details.bytes')
    report['fit']='F01 west post and cap only. Both legacy posts retained. Y04 intersects the foot intentionally.'
    if (dst/'packed.json').exists():
        packed=read(dst/'packed.json')
        assert len(packed['images'])==52 and packed['triangles']==[78494,1916]
        for k in ('blend','glb','collision'):
            assert sha(dst/obj[k])==packed['sha256'][obj[k]]
        report['blend_sha256']=sha(dst/obj['blend'])
print(json.dumps(report,sort_keys=True,allow_nan=False,indent=1))
