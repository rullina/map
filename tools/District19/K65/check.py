"""K65 static review. Run with -B and one numerical thread. All writes go to scratch."""
import json, math, struct, sys, tempfile, zlib
from pathlib import Path

import numpy as np
import shapely as sh
from PIL import Image

B, models, asset, scratch = [Path(p).resolve() for p in sys.argv[1:]]
K = models/'K65'
S = B/'Assets/StreamingAssets'
Q = S/'quarters'
paired = S/'Paired/Q03'
sys.path.insert(0,str(B/'tools/District15'))
import geometry as g

pins = {}
def pin(file):
    for label,root in [('Base',B),('Model16',models),('asset',asset)]:
        if file.is_relative_to(root):
            key=label+'/'+file.relative_to(root).as_posix()
            pins[key]=g.sha(file)
            return file
    raise ValueError(file)

def read(file):
    return json.loads(pin(file).read_bytes())

for file in ['geometry.py','common.py']:
    pin(B/'tools/District15'/file)
placement=read(asset/'placement.json')
item,=placement['objects']
assert placement==read(K/'placement.json') and placement['cell']=='Q03'
assert (item['id'],item['replace'],item['yaw'],item['epoch'])==('K65-274846224',['274846224'],0,'2024-09')
origin=np.array(item['world_xyz'])
sites=read(paired/'sites.json')['sites']
site,=[s for s in sites if s['id']==274846224]
assert site['position']==origin.tolist() and site['label']=='65' and site['resource']=='Q03/Q03-274846224'
prefabs=B/'Assets/Q03Pairs/Resources'
body=pin(prefabs/(site['resource']+'.prefab')).read_text('utf8')
assert body.count('BoxCollider:')==44
for suffix in ['reference2024','garden2024']:
    assert body.count('m_Name: Q03-274846224-'+suffix)==1
for folder in [asset,K]:
    pin(folder/item['blend'])
spec=read(K/'maps/spec.json')
a=math.radians(180-site['yaw'])
c,s=math.cos(a),math.sin(a)
M=np.array([[c,s,0],[0,0,1],[s,-c,0]])
def world(u,v,h):
    return (np.array([u,v,h])@M.T+origin).tolist()

def inspect(file,solid):
    """Read the real bake back, including the material order and indexed faces."""
    bake=g.bake(pin(file),file.stem,'collision' if solid else 'building')
    assert not (bake['degenerate'] or bake['opposed'])
    buf=(g.TARGET/bake['file']).read_bytes()
    tag,n,ni,nm=struct.unpack_from('<4sIII',buf)
    assert (tag,n,ni,nm)==(b'TVD1',bake['vertices'],3*bake['triangles'],len(bake['materials']))
    assert len(buf)==16+n*36+ni*4 and ni==sum(m['indices'] for m in bake['materials'])
    vert=np.frombuffer(buf,g.LAYOUT,n,16)
    idx=np.frombuffer(buf,'<u4',ni,16+36*n).reshape(-1,3)
    assert idx.max()<n and np.all(vert['color']==255)
    xyz=vert['pos'][idx].astype(float)
    cross=np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0])
    normals=vert['norm'][idx].astype(float)
    signed=(cross[:,None,:]*normals).sum(2)/np.linalg.norm(cross,axis=1)[:,None]
    assert np.isfinite(signed).all() and signed.min()>0
    masks=[]
    if not solid:
        uv=vert['uv'][idx].astype(float)
        uv_area=np.abs(np.linalg.det(uv[:,1:]-uv[:,:1]))
        assert uv_area.min()>1e-12 and nm==len(spec)==19
        for mat in bake['materials']:
            key=mat['name'][3:]
            ref=spec[key]
            assert (mat['both'],mat['cutoff'])==(ref['mask'],.5 if ref['mask'] else 0)
            assert abs(mat['rough']-ref['rough'])<1e-6 and abs(mat['metallic']-ref['metal'])<1e-6
            if ref['mask']: masks.append(mat['name'])
            for field,suffix in [('albedo','C'),('normal','N')]:
                path=g.TARGET/'Textures'/mat[field]
                filemap=next((K/'maps').glob(key+suffix+'.*'))
                assert g.sha(path)==g.sha(pin(filemap))
                with Image.open(path) as im:
                    im.load()
                    assert im.size==(512,512)
                    if field=='albedo' and ref['mask']: assert im.getextrema()[3]==(0,255)
    else:
        assert nm==1 and bake['materials'][0]['name']=='Collision'
    mesh=g.GLB(file)
    assert len(mesh.j['nodes'])==len(mesh.j['scenes'][0]['nodes'])
    groups={}
    for node in mesh.j['nodes']:
        assert np.array_equal(g.pose(node),np.eye(4)) and not node.get('children')
        name=node['name']
        faces=[]
        for prim in mesh.j['meshes'][node['mesh']]['primitives']:
            attrs=prim['attributes']
            faces.append(mesh.array(attrs['POSITION'])[mesh.array(prim['indices']).reshape(-1,3)])
            if not solid:
                assert np.isfinite(mesh.array(attrs['TANGENT'])).all()
        t=groups[name]=np.concatenate(faces).astype(float)
        area=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
        if name.startswith('60 '):
            assert area[:,1].min()>0
        elif not any(mesh.j['materials'][pr['material']].get('doubleSided') for pr in mesh.j['meshes'][node['mesh']]['primitives'] if 'material' in pr):
            assert (area*t[:,0]).sum()>0,name
            points,inv=np.unique(t.reshape(-1,3),axis=0,return_inverse=True)
            u=inv.reshape(-1,3).astype(np.int64)
            v=u[:,[1,2,0]]
            assert np.array_equal(np.sort((u*len(points)+v).ravel()),np.sort((v*len(points)+u).ravel())),name
    assert sum(map(len,groups.values()))==ni//3
    report={k:bake[k] for k in ('vertices','triangles','degenerate','opposed','sha256')}
    report.update(nodes=len(groups),min_corner_cos=float(signed.min()),min_face_mean_cos=float(signed.mean(1).min()),
                  world_bounds=[(origin+bake[k]).tolist() for k in ['low','high']])
    if not solid: report.update(leaf_masks=sorted(masks),matched_maps=2*nm,min_uv_double_area=float(uv_area.min()))
    return groups,report

scratch.mkdir(parents=True,exist_ok=True)
with tempfile.TemporaryDirectory(dir=scratch) as tmp:
    g.TARGET=Path(tmp)
    vis,visual=inspect(K/item['glb'],False)
    old,prior=inspect(K/item['collision'],True)
    sol,collision=inspect(asset/item['collision'],True)
post='90 Fixed gate posts'
assert sol.keys()-old.keys()=={post} and len(sol[post])==36
assert all(np.array_equal(t,sol[k]) for k,t in old.items())
assert (visual['triangles'],prior['triangles'],collision['triangles'])==(90064,768,804)
def rays(arr,u):
    hits=[]
    for name,t in arr.items():
        a,b,c=t.transpose(1,0,2)
        d,e=b-a,c-a
        q=np.array([u,-8,1.18])-a
        det=d[:,0]*e[:,2]-d[:,2]*e[:,0]
        inv=1/np.where(abs(det)>1e-10,det,1)
        s=(q[:,0]*e[:,2]-q[:,2]*e[:,0])*inv
        r=(d[:,0]*q[:,2]-d[:,2]*q[:,0])*inv
        depth=a[:,1]+s*d[:,1]+r*e[:,1]
        ok=(abs(det)>1e-10)&(s>=-1e-9)&(r>=-1e-9)&(r+s<=1+1e-9)&(depth>-8)
        if ok.any(): hits.append((float(depth[ok].min()),name))
    return min(hits,default=(None,'miss'))

def gate():
    v,before,after=[{k:t@M for k,t in arr.items()} for arr in (vis,old,sol)]
    probes=[]
    for i,u in enumerate([-11.56,-7.86,-6.244,-10.5,-8.84,-7.1]):
        hits=[rays(arr,u) for arr in (v,before,after)]
        if i<3:
            assert [h[1] for h in hits]==['31 Posts','90 West bay back',post]
            assert abs(hits[0][0]-hits[2][0])<1e-6
        else:
            assert hits[1]==hits[2] and hits[2][1]=='90 Closed door '+str(i-2)
        opened=rays({k:t for k,t in after.items() if 'Closed door' not in k},u)
        assert opened[1]==(post if i<3 else '90 West bay back')
        probes.append(dict(start=world(u,-8,1.18),visual=world(u,hits[0][0],1.18),
            before=world(u,hits[1][0],1.18),hit=world(u,hits[2][0],1.18),name=hits[2][1]))
    spans=[]
    for u in [-11.56,-7.86,-6.244]:
        x=after[post][:,:,0].ravel()
        x=x[abs(x-u)<.1]
        spans.append([float(x.min()),float(x.max())])
        for edge,sign in zip(spans[-1],(1,-1)):
            assert rays(after,edge+.001*sign)[1]==post and rays(after,edge-.001*sign)[1]!=post
    return dict(probes=probes,ray_direction=M[:,1].tolist(),post_intervals_u=spans,
                clear_if_panels_removed_m=[r[0]-l[1] for l,r in zip(spans,spans[1:])],
                closed_clear_m=0)

def hull(v):
    return sh.MultiPoint(v.reshape(-1,3)[:,[0,2]]).convex_hull
def fbx_points(file):
    """Read only baked FBX 7400 geometry from the two Paired neighbors."""
    buf = file.read_bytes()
    assert struct.unpack_from('<I',buf,23)[0]==7400
    def nodes(at,end):
        while at+13<=end:
            stop,_,length,n=struct.unpack_from('<IIIB',buf,at)
            if not stop: break
            assert at<stop<=end
            start=at+13+n
            yield buf[at+13:start],buf[start:start+length],start+length,stop
            at=stop
    for tag,_,start,stop in nodes(27,len(buf)):
        if tag!=b'Objects': continue
        for kind,props,i,j in nodes(start,stop):
            if kind!=b'Geometry': continue
            assert props[9:10]==b'S'
            label=props[14:].split(b'\0')[0].decode()
            for k,data,_,_ in nodes(i,j):
                if k==b'Vertices':
                    assert data[:1]==b'd'
                    count,enc,size=struct.unpack_from('<III',data,1)
                    raw=data[13:13+size]
                    yield label,np.frombuffer(zlib.decompress(raw) if enc else raw,'<f8',count).reshape(-1,3)
def parts(p):
    mesh=g.GLB(p)
    for n in mesh.j['nodes']:
        assert 'children' not in n
        tr=g.pose(n)
        if 'mesh' in n:
            yield n['name'],np.concatenate([mesh.array(a['attributes']['POSITION'])@tr[:3,:3].T+tr[:3,3] for a in mesh.j['meshes'][n['mesh']]['primitives']])
def adj(id):
    for file in sorted((B/'Assets/Q03Pairs/Models').glob('Q03-'+str(id)+'-*.fbx')):
        pin(file)
        j=read(file.with_suffix('.json'))
        transform=np.array(j['blenderToWorld'])
        def world(v):
            return v@transform[:3,:3].T+transform[:3,3]
        points=list(fbx_points(file))
        xyz=np.concatenate([p for _,p in points])[:,[0,2,1]]
        assert np.allclose([xyz.min(0),xyz.max(0)],j['localBounds'],rtol=0,atol=3e-6)
        for key,p in points:
            yield 'glb',key,world(p[:,[0,2,1]])
        for name,x,y,z,w,d,h,angle in j['colliderBoxes_localXYZ_widthDepthHeight_angleCCW']:
            a=math.radians(angle)
            local=np.array([[u*w/2,v*d/2,k*h/2] for u in [-1,1] for v in [-1,1] for k in [-1,1]])
            yield 'collision',name,world(local@np.array([[math.cos(a),math.sin(a),0],[-math.sin(a),math.cos(a),0],[0,0,1]])+[x,y,z])

def neighbors():
    out={}
    for label,feature in [('K63',274846219),('K67',274846228)]:
        path=models/label
        other,=read(path/'placement.json')['objects']
        assert other['yaw']==0 and other['replace']==[str(feature)]
        prefab=pin(prefabs/f'Q03/Q03-{feature}.prefab').read_text('utf8')
        legacy=list(adj(feature))
        assert sum(kind=='collision' for kind,_,_ in legacy)==prefab.count('BoxCollider:')
        record=out[label]={}
        for mode,own in [('glb',vis),('collision',sol)]:
            local={name:hull(t+origin) for name,t in own.items()}
            new={name:hull(t+other['world_xyz']) for name,t in parts(pin(path/other[mode]))}
            gap=min((v.distance(p),k,n) for k,v in local.items() for n,p in new.items())
            assert gap[0]>0
            old_pairs=[]
            for kind,name,t in legacy:
                if kind!=mode: continue
                other_hull=hull(t)
                for key,h in local.items():
                    old_pairs.append((h.distance(other_hull),key,name,h,other_hull,t))
            old_pairs.sort(key=lambda r:r[:3])
            rec=record[mode]=dict(model16_min=gap,paired_min=old_pairs[0][:3])
            if mode=='glb':
                rec['paired_plan_flags']=sorted({n for d,k,n,*_ in old_pairs if d==0})
                rec['pole_min']=next(r[:3] for r in old_pairs if 'pole' in r[2])
            else:
                contacts=rec['paired_solid_contacts']=[]
                for d,k,n,h,p,t in old_pairs:
                    if d: break
                    cross=h.intersection(p)
                    lo=max(t[:,1].min(),origin[1]+own[k][:,:,1].min())
                    hi=min(t[:,1].max(),origin[1]+own[k][:,:,1].max())
                    assert hi>lo and cross.area>0
                    contacts.append(dict(parts=[k,n],area_m2=cross.area,
                        xyz=[cross.centroid.x,float((lo+hi)/2),cross.centroid.y]))
                assert len(contacts)==(2 if label=='K63' else 0)
    return out
from probe import load_part
def modules():
    pin(B/'tools/District15/probe.py')
    q=read(Q/'q03_override.json')
    assert q['house_ids'].count(274846224)==1
    retained=read(paired/'parts.json')['parts']
    replaced={part['cache'] for part in retained}
    assert replaced=={'q03_houses.bytes','q03_estimates.bytes'}
    zone=hull(np.concatenate(list(vis.values()))+origin)
    out={}
    for root,parts_list in [(Q,q['modules']),(paired,retained),(S/'Details',read(S/'Details/index.json')['parts'])]:
        for part in parts_list:
            if root==S/'Details' and 'Q03/' not in part['target']: continue
            path=root/(part['cache'] if 'cache' in part else part['file'])
            v,groups=load_part(pin(path))
            xyz=v[:,:3]+part.get('origin_world',part.get('origin'))
            if path.name=='q03_ground.bytes': continue
            count=0
            for name,_,idx in groups:
                t=xyz[idx][:,:,[0,2]]
                mask=((t.max(1)>=zone.bounds[:2])&(t.min(1)<=zone.bounds[2:])).all(1)
                count+=sum(zone.intersects(sh.MultiPoint(r).convex_hull) for r in t[mask])
            fallback=root==Q and path.name in replaced
            out[path.relative_to(S).as_posix()]=count
            if not fallback: assert count==0,(path,count)
    return out


def drive():
    tri=next(t for name,t in vis.items() if 'Approach' in name)
    shape=sh.union_all(sh.polygons((tri@M)[:,:,:2]))
    rows=[]
    for v in (-15,-13.22,-9.78,-9.44,-6.72,-4.26):
        cut=shape.intersection(sh.LineString([(-20,v),(0,v)]))
        rows.append([v,cut.bounds[0],cut.bounds[2],cut.length])
    return rows

def levels(t,points):
    a,b,c=t.transpose(1,0,2)
    u,v=b-a,c-a
    det=u[:,0]*v[:,2]-u[:,2]*v[:,0]
    ok=det!=0
    det=np.where(ok,det,1.)
    out=[]
    for p in points:
        d=p-a
        q=(d[:,0]*v[:,2]-d[:,2]*v[:,0])/det
        r=(u[:,0]*d[:,2]-u[:,2]*d[:,0])/det
        y=(a[:,1]+q*u[:,1]+r*v[:,1])[ok&(q>=-1e-7)&(r>=-1e-7)&(q+r<=1.0000001)]
        assert len(y) and np.ptp(y)<.001
        out.append(y.mean())
    return np.array(out)

def terrain():
    district=read(Q/'district.json')
    manifest=read(Q/'q03_override.json')
    ways={o['id']:o for o in read(B/'tools/Q03/osm.json')['objects']}
    owner=ways[274846224]
    assert owner['tags']['addr:housenumber']=='65' and owner['points'][0]==owner['points'][-1]
    center=np.mean(owner['points'][:-1],axis=0)
    assert -1069<=center[0]<-769 and -206<=center[1]<94
    walk=(np.array(district['walk_vertices'])+district['origin_world'])[np.array(district['walk_triangles']).reshape(-1,3)]
    mod,=[m for m in manifest['modules'] if m['cache']==manifest['terrain']]
    v,groups=load_part(Q/mod['cache'])
    tile={k:(v[:,:3]+mod['origin_world'])[idx] for k,_,idx in groups}
    grade=np.concatenate(list(tile.values()))
    drapes=np.concatenate([t for name,t in vis.items() if name.startswith('60 ')])+origin
    drapes=np.unique(np.vstack((drapes.reshape(-1,3),drapes.mean(1))),axis=0)
    points=np.unique(np.concatenate(list(sol.values())).reshape(-1,3)+origin,axis=0)
    eye=np.array(item['front_eye'])
    samples=np.vstack((eye,origin,points,drapes))
    def nearby(t):
        return t[((t.max(1)[:,[0,2]]>=samples.min(0)[[0,2]])&(t.min(1)[:,[0,2]]<=samples.max(0)[[0,2]])).all(1)]
    y=levels(nearby(walk),samples)
    ground_y=levels(nearby(grade),samples)
    diff=abs(ground_y-y).max()
    lift=drapes[:,1]-ground_y[-len(drapes):]
    assert diff<.001 and np.max(abs(lift-.004))<.00002
    depth=points[:,1]-y[2:2+len(points)]
    dy=y[0]+1.72-eye[1]
    assert abs(dy)<.001
    report=dict(owner_xz=center.tolist(),terrain_origin=mod['origin_world'],walk_origin=district['origin_world'],
        eye=eye.tolist(),target=item['target'],walk_y=y[0],eye_above_walk=eye[1]-y[0],exact_eye_y=y[0]+1.72,
        exact_delta_y=dy,proposed_correction=None,origin_above_walk=origin[1]-y[1],
        samples=len(samples),max_ground_walk_delta=diff,drape_lift=[lift.min(),lift.max()],
        min_solid_minus_walk=depth.min(),deepest_xyz=points[depth.argmin()].tolist())
    road=sh.union_all(sh.polygons(np.concatenate([tile[k] for k in
        ('paving_asphalt','sidewalk_grey','gravel_road','unpaved_estimate')])[:,:,[0,2]]))
    shoulder=sh.union_all(sh.polygons(tile['road_shoulder'][:,:,[0,2]]))
    for label,objects in [('visual',vis),('solid',sol)]:
        t=np.concatenate(list(objects.values()))+origin
        plan=hull(t)
        x,z,X,Z=plan.bounds
        margin=min(x+1069,z+206,-769-X,94-Z)
        gap,way,width=min((plan.distance(sh.LineString(ways[p['id']]['points']))-p['width_m']/2,
            p['id'],p['width_m']) for p in manifest['road_profiles'])
        faces=sh.polygons(t[:,:,[0,2]])
        faces=faces[sh.area(faces)>1e-12]
        tree=sh.STRtree(faces)
        near=faces[tree.nearest(road)]
        assert min(margin,gap,near.distance(road))>0
        overlap={}
        for name,tris in objects.items():
            xyz=tris+origin
            if not hull(xyz).intersects(shoulder): continue
            area=sh.union_all(sh.polygons(xyz[:,:,[0,2]])).intersection(shoulder).area
            if area: overlap[name]=area
        assert all(k.startswith('60 ') for k in overlap)
        report[label]=dict(cell_margin=margin,way=way,width=width,axis_gap_after_half_width=gap,
            road_gap=near.distance(road),road_pair_xz=list(sh.shortest_line(near,road).coords),
            shoulder_gap=faces[tree.nearest(shoulder)].distance(shoulder),shoulder_overlap_m2=overlap)
    return report

def pole_boxes():
    result=[]
    for fid in [274846219,274846228]:
        for kind,name,t in adj(fid):
            if kind=='collision' and ('pole' in name or name=='67 concrete'):
                p=hull(t)
                distance,key=min((hull(v+origin).distance(p),k) for k,v in sol.items())
                result.append(dict(id=fid,box=name,center=t.mean(0).tolist(),solid_gap=distance,nearest=key))
    assert len(result)==3
    return result

def previews():
    front=read(K/'views/front.json')
    for name in ['before','front','gate','window','overhead','yard','side','west','east','rear']:
        view=read(K/('views/'+name+'.json'))
        if name=='before':
            assert all(view[k]==front[k] for k in ('eye','target','size','vfov'))
        else: assert view['source_sha256']==g.sha(K/item['glb'])
        with Image.open(pin(K/('views/'+name+'.png'))) as im:
            assert list(im.size)==view['size']
            im.verify()
    return {k:front[k] for k in ('size','heading','pitch','vfov')}


def fence_checks():
    edges={}
    polys={k[3:]:hull(v+origin) for k,v in sol.items()}
    for first,last in [('Front palings','Drive cheek'),('Front palings','East cheek'),
          ('East cheek','Blue return'),('West boards EST','West bay side'),
          ('North limit EST','East limit EST'),('Drive cheek','East jamb')]:
        a,b=polys[first],polys[last]
        edges[first+' / '+last]=dict(gap=a.distance(b),ends_xz=list(sh.shortest_line(a,b).coords))
    probes=[]
    for key,tri in sol.items():
        if key[3:] not in ['Front palings','Drive cheek','East cheek','Blue return','West boards EST',
                           'North limit EST','East limit EST','Main walls']: continue
        # A ray from a point 25 cm outside the largest vertical triangle.
        a,b,c=tri.transpose(1,0,2)
        normal=np.cross(b-a,c-a)
        i=np.argmax(np.linalg.norm(normal[:,[0,2]],axis=1))
        center=tri[i].mean(0)
        n=normal[i]/np.linalg.norm(normal[i])
        assert abs(n[1])<1e-5
        start=center+.25*n
        # Use the same two-sided ray test in an orthogonal local frame.
        frame=np.column_stack((np.cross(-n,[0,1,0]),-n,[0,1,0]))
        test={name:(t-start)@frame+[0,-8,1.18] for name,t in sol.items()}
        v,hit=rays(test,0)
        assert hit==key and abs(v+7.75)<1e-6,(key,hit,v)
        probes.append(dict(name=hit,start=(origin+start).tolist(),hit=(origin+center).tolist()))
    assert len(probes)==8
    return dict(gaps_m=edges,probes=probes)

def shared_poles():
    from probe import components
    part,=[p for p in read(paired/'parts.json')['parts'] if p['cache']=='q03_estimates.bytes']
    v,groups=load_part(paired/part['cache'])
    idx,=[ids for n,_,ids in groups if n=='q3_pole']
    poles=[hull(v[idx[rows].ravel(),:3]+part['origin_world']) for rows in components(v,idx)]
    return {name:min(sh.distance(hull(t+origin),poles).min() for t in objects.values())
            for name,objects in [('visual',vis),('solid',sol)]}


result=dict(id=item['id'],cell='Q03',epoch=item['epoch'],origin=origin.tolist(),yaw=0,scale=1,
    status='conditional',paired_site=site,disable_boxes=44,visual=visual,prior_solid=prior,solid=collision,
    gate=gate(),fences=fence_checks(),shared_pole_min=shared_poles(),drive_v_left_right_width=drive(),neighbors=neighbors(),pole_boxes=pole_boxes(),
    module_plan_hits=modules(),terrain=terrain(),front_preview=previews(),inputs_sha256=pins)
dest=scratch/'checks.json'
dest.write_bytes((json.dumps(result,allow_nan=False,sort_keys=True,indent=1)+'\n').encode())
print('K65 conditional',g.sha(dest),dest)
