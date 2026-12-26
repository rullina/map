"""Check serialized Unity triangles, coverage, collisions, ownership and both terrain variants."""
from street import *
import sys
sys.path.insert(0,str(ROOT/'tools'))
from check_border_profile import load_bounds, reference_curves, compare_curves
from collections import Counter
def unpack(path,spec):
    with path.open('rb') as f:
        tag,rev,n,k=struct.unpack('<4siii',f.read(16))
        assert (tag,rev,n)==(b'Q01M',1,spec['vertices'])
        data=np.fromfile(f,'<f4',n*6).reshape(n,6).astype(float)
        assert np.isfinite(data).all()
        assert spec['origin_world']==list(O)
        output={}
        for _ in range(k):
            m=f.read(f.read(1)[0]).decode()
            assert f.read(3)==bytes.fromhex(PAL[m])
            ids=np.fromfile(f,'<u4',int.from_bytes(f.read(4),'little')).reshape(-1,3)
            v=data[ids,:3]+O
            ns=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0])
            areas=np.linalg.norm(ns,axis=1)
            assert (areas>1e-8).all()
            assert np.min(np.sum(ns[:,None,:]/areas[:,None,None]*data[ids,3:],axis=-1))>.9999
            output[m]=v
        assert not f.read() and sum(map(len,output.values()))==spec['triangles']
    return output

def verify(dir,review):
    man=json.loads((dir/'q02_override.json').read_text())
    bounds=box(*man['bounds'].values())
    ids=man['house_ids']
    print('Review' if review else 'Tile',len(ids),'building IDs')
    assert set(ids)=={h['id'] for h in DATA['houses'] if review or h['owner']=='Q02'}
    assert len(set(ids))==len(ids)
    if not review:
        assert bounds.equals(TILE)
        assert not set(ids)&set(json.loads((ASSETS/'q01_override.json').read_text(encoding='utf8'))['house_ids'])
    meshes={s['cache']:unpack(dir/s['cache'],s) for s in man['modules']}
    allv=np.vstack([v for part in meshes.values() for v in part.values()])
    mins,maxs=allv.min(axis=(0,1)),allv.max(axis=(0,1))
    print('bounds',mins,maxs)
    assert np.all(mins[[0,2]]>=np.array(bounds.bounds[:2])-.0001) and np.all(maxs[[0,2]]<=np.array(bounds.bounds[2:])+.0001)
    keys=np.sort(allv.reshape(-1,3,3).view('V24').reshape(-1,3),axis=1)
    dup=len(keys)-len(np.unique(keys.view('V72')))
    print('duplicate triangles',dup)
    assert dup==0
    ground=meshes['q02_ground.bytes']
    mv=np.array(man['walk_vertices'],dtype='f4').astype(float)+O
    idx=np.array(man['walk_triangles']).reshape(-1,3)
    floor=mv[idx]
    edges=Counter(tuple(sorted((a,b))) for t in idx for a,b in zip(t,np.roll(t,-1)))
    assert set(edges.values())=={1,2}
    assert all(bounds.boundary.distance(Point(mv[[a,b]][i,[0,2]]))<.00002 for (a,b),n in edges.items() if n==1 for i in (0,1))
    for layer,v in [('walk',floor),('ground',np.vstack(list(ground.values())))]:
        normals=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0])
        assert np.min(normals[:,1])>0
        p=sh.polygons(v[:,:,[0,2]])
        union=sh.union_all(p)
        deficit=bounds.symmetric_difference(union).area
        overlap=sh.area(p).sum()-union.area
        error=max(abs(y-H(x,z)) for x,y,z in np.vstack([v.reshape(-1,3),v.mean(axis=1)]))
        print(layer,len(v),'missing/excess and overlap m2',deficit,overlap,'vertex/centroid max mm',error*1000)
        assert max(deficit,overlap)<.01 and error<.0001
    roads=sh.union_all(sh.polygons(np.vstack([v for m,v in ground.items() if m in ('sidewalk_grey','paving_asphalt','gravel_road','unpaved_estimate')])[:,:,[0,2]]))
    total=gap=0
    for k,w in WAYS.items():
        if review and w['scope'] in ('seam only','east link','district link'):continue
        seg=(line(k) if review else district_line(k)).intersection(bounds)
        missing=seg.difference(roads).length
        gap+=missing
        total+=seg.length
        assert missing<.0001,(k,missing)
    print('all lines incl. walk and junctions',total,'raw gap',gap)
    if review:
        assert 'gravel_road' not in ground
    else:
        # Check actual serialized geometry, including shoulders and floor at the boundary.
        # Both gravel streets continue past the west boundary and own the junction surface.
        primary=sh.union_all([line(k).buffer(3,cap_style='flat') for k in ('Uritskogo','Sverdlova')])
        design=primary.intersection(TILE)
        gravel=sh.union_all(sh.polygons(ground['gravel_road'][:,:,[0,2]]))
        shoulders=sh.union_all(sh.polygons(ground['road_shoulder'][:,:,[0,2]]))
        assert gravel.symmetric_difference(design).area<.01
        for x,lo,hi in [(-1069,0,60),(-1369,-78,-41),(-1369,43,80)]:
            edge=LineString([(x,lo),(x,hi)])
            for geometry,expected in [(gravel,primary),(shoulders,primary.buffer(.65).difference(primary))]:
                cut=geometry.intersection(edge)
                assert cut.length>1 and cut.hausdorff_distance(expected.intersection(edge))<.0001
        rows=list(csv.DictReader((DOC/'seams.csv').open()))
        assert len(rows)==14
        assert {int(r['way']) for r in rows if r['neighbor']=='Q09'}=={132737938,128818929,46033688,46033689}
        assert {int(r['way']) for r in rows if r['neighbor']=='Q11'}=={130410551,128848239,46033688}
        print('Q09 / Q02 / Q03 gravel and shoulder cuts validated')
    for k in ['N1','N2','S1','S2']:
        w=WAYS[k]
        assert DATA['versions'][str(w['id'])][2]['oneway']=='yes'
        assert (w['points'][-1][0]>w['points'][0][0])==(k[0]=='S')
    walls=np.vstack(list(meshes['q02_houses.bytes'].values()))
    for h in DATA['houses']:
        if h['id'] not in ids:continue
        poly=Polygon(h['points'])
        centers=walls.mean(axis=1)
        mask=sh.contains_xy(poly.buffer(.0001),centers[:,0],centers[:,2])
        t=walls[mask]
        normals=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
        roof=normals[:,1]>1e-6
        assert abs(normals[roof,1].sum()/2-poly.area)<.002,h['id']
        side=t[~roof].mean(axis=1)
        normal=normals[~roof]
        outside=side+normal/np.linalg.norm(normal,axis=1)[:,None]*.003
        assert not sh.contains_xy(poly,outside[:,0],outside[:,2]).any(),h['id']
    print('opaque wall orientation and roof plan areas OK')
    if not review:
        grid=load_bounds(ROOT/'map/cells.csv')
        north=reference_curves(ROOT/'docs/Q01/border_heights.csv',grid['Q01'])['S']
        for name in ['border_heights','copernicus_edges']:
            curves=reference_curves(DOC/(name+'.csv'),grid['Q02'])
            count,error=compare_curves(north,curves['N'])
            print(name,'Q01 south union',count,'max mm',error*1000)
            if name=='border_heights':
                assert error<=.001
                for side,curve in curves.items():
                    for s,y in curve:
                        x,z={'N':(-1369+s,-206),'E':(-1069,-206+s),'S':(-1369+s,94),'W':(-1369,-206+s)}[side]
                        assert abs(y-H(x,z))<.00001
            else:assert 1.635<error<1.637
if __name__=='__main__':
    verify(ASSETS,False)
    if len(sys.argv)>1:verify(Path(sys.argv[1]),True)
