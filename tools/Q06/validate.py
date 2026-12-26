"""Audit actual Q01M buffers, including both sides of the seam."""
import sys,struct
import shapely as sh
from terrain import *
sys.path.insert(0,str(root/'tools'))
import assemble,cell
from check_border_profile import compare_curves,curve_height,reference_curves

def read(b):
    with (out/b['cache']).open('rb') as f:
        magic,rev,n,k=struct.unpack('<4siii',f.read(16))
        assert (magic,rev,n)==(b'Q01M',1,b['vertices'])
        v=np.frombuffer(f.read(n*24),'<f4').astype(float).reshape(-1,6)
        assert np.isfinite(v).all()
        pos=v[:,:3]+b['origin_world']
        count=0
        for j in range(k):
            m=f.read(f.read(1)[0]).decode('ascii')
            rgb=list(f.read(3))
            size=struct.unpack('<i',f.read(4))[0]
            idx=np.frombuffer(f.read(4*size),'<u4').reshape(-1,3)
            t=pos[idx];count+=len(t)
            norm=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
            d=np.linalg.norm(norm,axis=1)
            assert d.min()>0 and (np.sum(norm/d[:,None]*v[idx[:,0],3:],axis=1)>.9999).all(),m
            yield m,t,rgb
        assert not f.read() and count==b['triangles']
def mesh(m,patterns):
    for b in m['modules']:
        if any(p in b['cache'] for p in patterns):yield from read(b)
def stats():
    tiles=assemble.validate(['Q01','Q06'])
    q=tiles['Q06'];m=q['manifest']
    print('Unique building ownership and opposite exits OK')
    assert len(houses)==25 and sorted(houses)==m['house_ids']
    assert len(list(csv.DictReader((docs/'entries.csv').open())))==27
    for b in m['modules']:
        list(read(b))
    ground={k:t for k,t,_ in mesh(m,['_ground'])}
    ts=np.concatenate(list(ground.values()))
    walk=np.array(m['walk_vertices'])[np.array(m['walk_triangles']).reshape(-1,3)]+O
    assert np.array_equal(ts,walk)
    normal=np.cross(ts[:,1]-ts[:,0],ts[:,2]-ts[:,0])
    assert normal[:,1].min()>0
    print('All ground faces up. Exact walk triangles',len(ts),'max grade %',np.max(np.linalg.norm(normal[:,[0,2]],axis=1)/normal[:,1])*100)
    samples=np.concatenate([ts.reshape(-1,3),ts.mean(axis=1),((ts+np.roll(ts,1,axis=1))/2).reshape(-1,3)])
    err=max(abs(y-H((x,z))) for x,y,z in samples)
    print('Surface samples',len(samples),'max error m',err)
    assert err<.0001
    polys={k:sh.polygons(v[:,:,[0,2]]) for k,v in ground.items()}
    joined=sh.union_all(np.concatenate(list(polys.values())))
    gap=Q.difference(joined).area
    over=normal[:,1].sum()/2-joined.area
    print('Ground m2',joined.area,'gap',gap,'overlap',over)
    assert gap<.001 and over<.001
    road=sh.union_all([sh.union_all(v) for k,v in polys.items() if k not in ['terrain_grass','road_shoulder']])
    missing=sum(l.intersection(Q).difference(road.buffer(.0001)).length for l in lines.values())
    print('Centerlines m',sum(l.intersection(Q).length for l in lines.values()),'uncovered',missing)
    assert missing<.001
    print('Extrema XYZ',walk.reshape(-1,3)[walk[:,:,1].argmin()],walk.reshape(-1,3)[walk[:,:,1].argmax()])
    for i,l in lines.items():
        for k,b in houses.items():
            if i==151499959 and k==291269847:continue
            assert l.intersection(b).length<.001,(i,k)
    wall=np.concatenate([t for _,t,_ in mesh(m,['_buildings','_details'])])
    passage=lines[151499959].buffer(.6)
    blocked=0
    for tri in wall:
        if tri[:,1].min()>31.2:continue
        if sh.MultiPoint(tri[:,[0,2]]).convex_hull.intersects(passage):blocked+=1
    print('Tunnel intrusions below Y31.2 within 0.6 m',blocked)
    assert blocked==0
    # Locate every material transition from the loaded float32 triangles.
    def bands(parts):
        chunks=[]
        for mat,tri,_ in parts:
            for t in tri:
                x=sorted(t[abs(t[:,2]+506)<.00001,0])
                if len(x)==2 and x[1]-x[0]>.000001:chunks.append((mat,*x))
        return chunks
    s1=bands(mesh(tiles['Q01']['manifest'],['_roads','_ground']))
    s6=bands(mesh(m,['_ground','_details']))
    parts=sorted(set([x for a in s1+s6 for x in a[1:]]))
    diff=0;rows=[]
    for a,b in zip(parts,parts[1:]):
        def at(s):return '+'.join(sorted(set(t for t,x,z in s if x<(a+b)/2<z)))
        left,right=at(s1),at(s6)
        if left!=right:diff+=b-a
        rows.append([a,b,left,right])
    print('Material intervals',len(rows),'mismatch length m',diff)
    write('material_seam.csv','from_X,to_X,Q01,Q06',rows)
    assert diff<.001
    ref=tiles['Q01']['curves']['N']
    # Compare the actual rendered boundary, including all material cut vertices.
    def curve(chunks):
        vals={}
        for k,tri,_ in chunks:
            if k=='road_worn':continue
            for x,y,z in tri.reshape(-1,3):
                if abs(z+506)<1e-6:
                    assert abs(vals.get(x,y)-y)<.0001
                    vals[x]=y
        assert min(vals)==-1369 and max(vals)==-1069
        return [(x+1369,vals[x]) for x in sorted(vals)]
    c1=curve(mesh(tiles['Q01']['manifest'],['_roads','_ground']))
    c6=curve(mesh(m,['_ground']))
    for a,b in [(c1,c6),(c6,q['curves']['S']),(c1,ref)]:
        n,d=compare_curves(a,b)
        print('Loaded edge',n,'knots max m',d)
        assert d<.001
    for side,l in edges.items():
        cuts={}
        for x,y,z in ts.reshape(-1,3):
            if l.distance(Point(x,z))<.000001:cuts[l.project(Point(x,z))]=y
        n,d=compare_curves(sorted(cuts.items()),q['curves'][side])
        print('Float32 boundary',side,n,d)
        assert d<.001
    guids=[next(l for l in p.read_text(encoding='utf-8-sig').splitlines() if l.startswith('guid:')) for p in (root/'Assets').rglob('*.meta')]
    assert len(guids)==len(set(guids))
    for p in out.glob('q06_*'):
        if p.suffix!='.meta':assert Path(str(p)+'.meta').exists()
    print('Unique asset GUIDs',len(guids))
    draft=reference_curves(docs/'cop_border.csv',q['bounds'])['S']
    for label,c in [('preview',q['curves']['S']),('Cop30',draft)]:
        a,b=[x for x,v in ref],[x for x,v in c]
        ds=[curve_height(c,b,x)-curve_height(ref,a,x) for x in sorted(set(a+b))]
        print(label,'knots',len(ds),'residual m min median max',min(ds),np.median(ds),max(ds))
    print('All Q06 checks passed')
if __name__=='__main__':stats()
