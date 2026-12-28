"""Q01-274846178, frame 0. Rebuild from immutable inputs into a new directory."""
import argparse, json, sys, tempfile
from collections import Counter
from pathlib import Path
import numpy as np
import shapely as sh

def setup(first, base):
    sys.path[:0] = [str(first/'tools/District19/Q01'),str(base/'tools/District15')]
    global r,probe,assets,hits,footprint
    import residual as r, probe
    from ground import assets
    from rays import hits
    from contacts_xz import footprint

def local(t):
    return (t-r.PIVOT)@r.R.T

def world(t):
    return np.asarray(t)@r.R+r.PIVOT

def batch(path):
    v,groups=probe.load_part(path)
    return {k:(rgb,v[i]) for k,rgb,i in groups}

def save(path,groups):
    # Compact by complete position/normal records. Preserve every triangle and material order.
    vertices=np.concatenate([t for _,t in groups.values()]).reshape(-1,6)
    unique,inv=np.unique(vertices,axis=0,return_inverse=True)
    indices=np.split(inv.reshape(-1,3),np.cumsum([len(t) for _,t in groups.values()])[:-1])
    probe.write_part(path,unique,[(k,c,i) for (k,(c,_)),i in zip(groups.items(),indices,strict=True)])
    verify=batch(path)
    assert groups.keys()==verify.keys()
    for k,(rgb,t) in groups.items():
        assert rgb==verify[k][0] and np.array_equal(t,verify[k][1])
    return len(unique)

def shell(t):
    """Require positive signed volume and two opposite uses of each edge."""
    edges=Counter((tuple(a),tuple(b)) for tri in t for a,b in zip(tri,tri[[1,2,0]]))
    assert all(n==1 and edges[b,a]==1 for (a,b),n in edges.items())
    a,b,c=(t-t[0,0]).transpose(1,0,2)
    v=float(np.einsum('ij,ij',a,np.cross(b,c))/6)
    assert v>0
    return v

def prune(t,origin,plane):
    xyz=local(t[:,:,:3].astype(float)+origin)
    pieces, cuts = [], []
    for tri,old in zip(xyz,t):
        if tri[:,0].max()<=plane:
            pieces.append(old)
            continue
        if tri[:,0].min()>=plane:
            continue
        poly,edge=[],[]
        for j in range(3):
            a,b=tri[j-1],tri[j]
            if (a[0]<plane)!=(b[0]<plane):
                p=a+(b-a)*((plane-a[0])/(b[0]-a[0]))
                edge.append(p)
                poly.append(p)
            if b[0]<plane:
                poly.append(b)
        cuts.append(edge)
        for i in range(2,len(poly)):
            pts=world([poly[0],poly[i-1],poly[i]])-origin
            pieces.append(np.c_[pts,old[:,3:]])
    if cuts:
        # The two crown lobes have distinct cut planes to avoid coplanar caps.
        center=np.mean(np.vstack(cuts),axis=0)
        for a,b in cuts:
            if np.cross(a-center,b-center)[0]<0:
                a,b=b,a
            pieces.append(np.c_[world([center,a,b])-origin,np.tile(r.R[0],(3,1))])
    out=np.array(pieces,dtype='<f4')
    pts=local(out[:,:,:3].astype(float)+origin)
    cross=np.cross(pts[:,1]-pts[:,0],pts[:,2]-pts[:,0])
    assert np.min((cross*(out[:,0,3:]@r.R.T)).sum(1))>1e-8
    return out,dict(source=len(t),kept_whole=int((xyz[:,:,0].max(1)<=plane).sum()),
                    fully_cut=int((xyz[:,:,0].min(1)>=plane).sum()),cap=len(cuts),output=len(out),
                    x_plane=plane if cuts else None,volumes_m3=[shell(xyz),shell(pts)])

def change(stage,folder,base,rec):
    q=base/'Assets/StreamingAssets/quarters'
    meta={}
    for key,row in rec.items():
        old=stage/row['file']
        origin=np.array(row['origin'])
        src=batch(old)
        target=folder/row['file']
        changes={}
        if key==r.FENCE:
            original=batch(q/key)
            for mat in ('fence_wood','fence_grey'):
                rgb,t=src[mat]
                new=t[-20:].copy()
                if mat=='fence_wood':
                    v=local(new[:,:,:3].astype(float)+origin)
                    mask=np.isclose(v[:,:,2],-10.87,atol=.00002,rtol=0)
                    assert mask.any() and not mask[:9].any()
                    v[:,:,2][mask]=-10.966
                    new[:,:,:3][mask]=world(v[mask])-origin
                else:
                    piece=original[mat][1][222:228]
                    new,_=r.joint(piece,origin,9.427)
                assert len(new)==20
                t[-20:]=new
                changes[mat]=dict(start=len(t)-20,count=20)
        if key==r.STRIP:
            rgb,t=src['foliage_olive']
            chunks=[t[:5508]]
            for a,b,plane in [(5508,5550,-19.59),(5550,5580,-19.59),(5580,5610,-19.60)]:
                new,rowinfo=prune(t[a:b],origin,plane)
                chunks.append(new)
                changes[str(a)]=rowinfo
            chunks.append(t[5610:])
            src['foliage_olive']=(rgb,np.concatenate(chunks))
        if key==r.ROW:
            # The house remainder already passed. Keep its original byte order.
            target.write_bytes(old.read_bytes())
            count=row['vertices']
        else:
            count=save(target,src)
        meta[key]=dict(file=target.name,origin=row['origin'],vertices=count,
                       triangles=sum(len(t) for _,t in src.values()),sha256=r.digest(target),
                       original_sha256=row['source_sha256'],stage1_sha256=r.digest(old),
                       revisions=changes,solid=True)
    return meta

def interaction(crown,body):
    # Count crown triangles pierced by either set of edges in 3D.
    crossed=set()
    witness=None
    for i,tri in enumerate(crown):
        sub=body[((body.max(1)>=tri.min(0)) & (body.min(1)<=tri.max(0))).all(1)]
        if not len(sub):
            continue
        for a,b in zip(tri,tri[[1,2,0]]):
            h=hits(sub,a,b)
            if len(h):
                crossed.add(i)
                if witness is None:
                    witness=(a+h[0]*(b-a)).tolist()
        if i not in crossed:
            for a,b in np.unique(np.stack([sub,sub[:,[1,2,0]]],axis=2).reshape(-1,2,3),axis=0):
                if len(hits(tri[None],a,b)):
                    crossed.add(i)
                    break
    inside=[]
    for p in np.unique(crown.reshape(-1,3),axis=0):
        a,b,c=(body-p).transpose(1,0,2)
        unit=lambda t:t/np.linalg.norm(t,axis=1)[:,None]
        a,b,c=map(unit,(a,b,c))
        dot=lambda u,v:(u*v).sum(1)
        winding=np.arctan2(dot(a,np.cross(b,c)),1+dot(a,b)+dot(b,c)+dot(c,a)).sum()/(2*np.pi)
        if abs(winding)>.5:
            inside.append(p.tolist())
    x,z=footprint(crown),footprint(body)
    return dict(overlap_xz_m2=x.intersection(z).area,gap_xz_m=x.distance(z),
                crossed_faces=len(crossed),inside_vertices=len(inside),first_hit=witness)

def check_delta(stage,folder,meta,vis,coll):
    audit={}
    for key,rec in meta.items():
        before=batch(stage/rec['file'])
        after=batch(folder/rec['file'])
        assert before.keys()==after.keys()
        origin=np.array(rec['origin'])
        for mat,(color,t) in after.items():
            old=before[mat][1]
            assert color==before[mat][0]
            if key==r.FENCE and mat in ('fence_grey','fence_wood'):
                assert len(t)==len(old) and np.array_equal(t[:-20],old[:-20])
                if mat=='fence_wood':
                    assert np.array_equal(t[:-11],old[:-11])
                new=t[-20:,:,:3]+origin
                prev=old[-20:,:,:3]+origin
                norm=np.cross(new[:,1]-new[:,0],new[:,2]-new[:,0])
                assert ((norm*t[-20:,0,3:]).sum(1)/np.linalg.norm(norm,axis=1)>.999).all()
                for kind,obj in [('visual',vis),('solid',coll)]:
                    for group in ('F04','F05'):
                        if mat=='fence_wood' and group=='F05':
                            continue
                        post=footprint(obj[group])
                        old_area=footprint(prev).intersection(post).area
                        gap=footprint(new).distance(post)
                        assert old_area>0 and gap>.0039,(kind,mat,group,old_area,gap)
                        for part,ix in [('edge',slice(0,9)),('return',slice(9,20))]:
                            overlap=footprint(prev[ix]).intersection(post).area
                            new_gap=footprint(new[ix]).distance(post)
                            assert new_gap>.0039
                            if overlap:
                                audit[f'{mat}/{kind}/{group}/{part}']=dict(previous_m2=overlap,gap_m=new_gap,area_m2=0.)
                        assert footprint(new).disjoint(post)
            elif key==r.STRIP and mat=='foliage_olive':
                assert np.array_equal(t[:5508],old[:5508]) and np.array_equal(t[5650:],old[5610:])
                assert np.array_equal(t[5572:5602],old[5550:5580])
                for kind,obj in [('visual',vis),('solid',coll)]:
                    before_crown=interaction(old[5508:5610,:,:3]+origin,obj['Y05'])
                    new_crown=interaction(t[5508:5650,:,:3]+origin,obj['Y05'])
                    assert before_crown['crossed_faces']==21 and before_crown['inside_vertices']==4
                    assert new_crown['gap_xz_m']>.0119 and new_crown['crossed_faces']==new_crown['inside_vertices']==0
                    audit['241/'+kind]=dict(before=before_crown,after=new_crown)
            else:
                assert np.array_equal(t,old),mat
    assert len([k for k in audit if '/solid/' in k])==4
    return audit

def verify_clear(meta,folder,coll):
    area=sh.union_all([footprint(t) for t in coll.values()])
    gaps={}
    for key,rec in meta.items():
        groups=batch(folder/rec['file'])
        pts=np.vstack([t[:,:,:3] for name,(_,t) in groups.items() if r.solid(name)])+rec['origin']
        shape=footprint(pts)
        gap=area.distance(shape)
        assert gap>0 and area.disjoint(shape)
        gaps[key]=gap
    return gaps

def samples(folder,meta,collision):
    rec=meta[r.FENCE]
    groups=batch(folder/rec['file'])
    ends=np.vstack([t[-20:,:,:3] for k,(_,t) in groups.items() if k in ('fence_grey','fence_wood')])+rec['origin']
    posts=np.vstack([collision['F04'],collision['F05']])
    out={}
    for k,a,b,expect in [
        ('west_return',[-20,.5,-11.28],[-19.6,.5,-11.28],(True,False)),
        ('west_gap',[-20,.5,-10.949],[-19.6,.5,-10.949],(False,False)),
        ('west_post',[-20,.5,-10.87],[-19.6,.5,-10.87],(False,True)),
        ('east_return',[9.405,.5,-11.04],[9.405,.5,-10.63],(True,False)),
        ('east_gap',[9.365,.5,-11.04],[9.365,.5,-10.63],(False,False)),
        ('east_post',[9.29,.5,-11.04],[9.29,.5,-10.63],(False,True))]:
        a,b=world(a),world(b)
        h=[hits(t,a,b) for t in [ends,posts]]
        assert tuple(bool(len(x)) for x in h)==expect,k
        out[k]=[a.tolist(),b.tolist(),*[(a+(b-a)*x[0]).tolist() if len(x) else None for x in h]]
    return out


def replay_rays(base,folder,meta,collision):
    # Stage 1 required all crown crossings bit-identical. Clipping splits source
    # triangles. Compare untouched faces exactly and measure the split-face rays.
    q=base/'Assets/StreamingAssets/quarters'
    state=[]
    for original in (True,False):
        solid=[]
        for key,rec in meta.items():
            path=(q.parent/'Details'/key if key==r.STRIP else q/key) if original else folder/rec['file']
            for name,(_,t) in batch(path).items():
                if r.solid(name):
                    solid.append(t[:,:,:3]+rec['origin'])
        state.append(np.vstack(solid))
    old,new=state
    gates=np.vstack([collision['F02'],collision['F03']])
    opened=np.vstack([t for k,t in collision.items() if k not in ('F02','F03')])
    reports={}
    for name,x,z in [('50',-1142.075,-251.19),('31',-1138.015,-288.6275),('hip',-1136.19,-249.92)]:
        a,d=np.array([x,50,z]),np.array([x,35,z])
        h,i,j=[hits(t,a,d) for t in (old,new,opened)]
        if name=='31':
            assert len(h)==5 and np.array_equal(h,i) and not len(j)
        else:
            assert bool(len(h))==(name=='50') and not len(i) and len(j)
        reports[name]=[a.tolist(),d.tolist(),*[float(50.-15.*u[0]) if len(u) else None for u in (h,i,j)]]
    # Restrict the broad phase to the original gate test segment envelope.
    def select(t):
        xyz=local(t)
        return t[((xyz.max(1)>=[-12,.25,-13.51]) & (xyz.min(1)<=[-6.8,1.25,-8.49])).all(1)]
    remains=select(np.vstack((new,opened)))
    old=select(old)
    count=0
    for label,low,high in [('left',-11.81,-10.04),('right',-9.92,-8.15),('wicket',-7.89,-6.85)]:
        for x in np.linspace(low,high,19):
            for y in (.26,.93,1.24):
                a,d=world([x,y,-13.5]),world([x,y,-8.5])
                closed=hits(gates,a,d)
                assert not len(hits(remains,a,d)) and len(closed)
                count+=1
                if y==.93 and label not in reports:
                    h=hits(old,a,d)
                    assert len(h)
                    reports[label]=[a.tolist(),d.tolist(),(a+(d-a)*h[0]).tolist(),(a+(d-a)*closed[0]).tolist()]
    reports['closed_hit_open_clear']=count
    raw=batch(q.parent/'Details'/r.STRIP)
    changed=batch(folder/meta[r.STRIP]['file'])
    for line,x,z,k in [(142,-1141.795,-259.308,'bark_trunk'),(142,-1141.795,-259.308,'foliage_dark'),
                       (345,-1151.618,-259.641,'bush_green'),(241,-1155.203,-257.532,'bark_trunk'),
                       (241,-1155.203,-257.532,'foliage_olive'),(287,-1151.045,-268.730,'bush_green')]:
        a,d=([x-3,36.999,z],[x+3,36.999,z]) if k=='bark_trunk' else ([x+.03,43.999,z],[x+.03,35.999,z])
        h,i=[hits(t[k][1][:,:,:3]+meta[r.STRIP]['origin'],a,d) for t in (raw,changed)]
        assert len(h)
        if line in (142,345):
            assert not len(i)
        elif k=='foliage_olive':
            assert len(h)==len(i)==6
            reports['split_face_ray_delta_m']=float(np.max(np.abs(h-i))*8)
            assert reports['split_face_ray_delta_m']<1.e-7
        else:
            assert np.array_equal(h,i)
        reports[f'{line}/{k}']=[a,d,len(h),len(i)]
    return reports

def main(base,pack,first,folder):
    if not __debug__:
        raise RuntimeError('Run without -O')
    setup(first,base)
    receipt=first/'docs/District19/Q01/findings.json'
    assert r.digest(receipt)=='8dc9024e3fa67a1d84a6b58f5f87a30f3c0d58d0ae867d0c128f7cecd86d5848'
    pins=r.read(receipt)
    item,=r.read(pack/'placement.json')['objects']
    for f in [pack/'placement.json',pack/item['glb'],pack/item['collision'],
              base/'tools/District15/geometry.py',base/'tools/District15/probe.py']:
        assert r.digest(f)==pins['sha256'][f.name]
    vis,coll=assets(pack,item)
    folder.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        stage=Path(tmp)
        rec=r.build(base,pack,stage)
        assert rec==pins['parts']
        meta=change(stage,folder,base,rec)
        audit=check_delta(stage,folder,meta,vis,coll)
    gaps=verify_clear(meta,folder,coll)
    rays=replay_rays(base,folder,meta,coll)
    join=samples(folder,meta,coll)
    # Check each transition against the immutable baseline and the three outputs.
    q=base/'Assets/StreamingAssets/quarters'
    orig={k:(q.parent/'Details'/k if k==r.STRIP else q/k) for k in meta}
    changed={k:folder/row['file'] for k,row in meta.items()}
    active=orig.copy()
    for _ in range(2):
        backup=active.copy()
        active.update(changed)
        assert all(r.digest(active[k])==rec['sha256'] for k,rec in meta.items())
        active.update(backup)
        assert all(r.digest(active[k])==rec['original_sha256'] for k,rec in meta.items())
    data=dict(id=item['id'],epoch=item['epoch'],frame=0,placement=item['world_xyz'],
              baseline=pins['base'],source_findings=r.digest(receipt),parts=meta,checks=audit,
              min_solid_gaps_m=gaps,post_ray_start_end_return_post=join,other_rays=rays,
              offline_reference_cycles=2)
    out=folder/'check.json'
    out.write_bytes((json.dumps(data,separators=(',',':'),sort_keys=True,allow_nan=False)+'\n').encode())
    print('PASS',r.digest(out))

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ('base','pack','first','out'):
        parser.add_argument(key,type=Path)
    a=parser.parse_args()
    main(a.base,a.pack,a.first,a.out)
