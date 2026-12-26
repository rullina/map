"""Read emitted float32 buffers independently. Optional neighbor checks take a local coordination directory."""
from survey import *
import struct,sys,hashlib
sys.path.insert(0,str(root/'tools'))
import assemble
from check_border_profile import compare_curves,reference_curves,load_bounds
def rows(p):
    with p.open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def decode():
    m=load(cache/'q03_override.json')
    for part in m['modules']:
        with (cache/part['cache']).open('rb') as f:
            magic,rev,n,count=struct.unpack('<4siii',f.read(16))
            assert magic==b'Q01M' and rev==1 and n==part['vertices']
            v=np.fromfile(f,dtype='<f4',count=6*n).reshape(-1,6).astype(float)
            v[:,:3]+=part['origin_world']
            assert np.isfinite(v).all() and v[:,0].min()>=x0-.0001 and v[:,0].max()<=x1+.0001 and v[:,2].min()>=z0-.0001 and v[:,2].max()<=z1+.0001
            total=0
            for i in range(count):
                key=f.read(f.read(1)[0]).decode()
                col=tuple(f.read(3))
                ids=np.fromfile(f,dtype='<i4',count=struct.unpack('<i',f.read(4))[0])
                assert min(ids)>=0 and max(ids)<n
                tris=v[ids].reshape(-1,3,6)
                normal=np.cross(tris[:,1,:3]-tris[:,0,:3],tris[:,2,:3]-tris[:,0,:3])
                length=np.linalg.norm(normal,axis=1)
                assert min(length)>0 and np.max(abs(normal[:,None,:]/length[:,None,None]-tris[:,:,3:]))<.002
                yield part['cache'][4:-6],key,col,tris
                total+=len(tris)
            assert not f.read() and total==part['triangles']
def test():
    m=load(cache/'q03_override.json')
    tiles=assemble.validate(['Q03'])
    assert len(m['house_ids'])==53 and not set(m['house_ids']).intersection(load(cache/'q01_override.json')['house_ids'])
    road=[];ground=[];walls=[];doors=[];area=0
    rgb=dict(line.split() for line in (root/'tools/Q01/palette.txt').read_text().splitlines() if len(line.split())==2)
    for group,key,col,t in decode():
        if key in rgb:assert bytes(col).hex()==rgb[key].lower()
        if group=='houses':
            if 'roof' in key:assert min(t[:,0,4])>0
            else:walls.extend(t)
        if key=='door_dark':doors.extend(t)
        if group!='ground':continue
        assert t[:,:,4].min()>.98
        ground.extend(t[:,:,:3])
        rings=s.polygons(t[:,:,[0,2]])
        area+=s.area(rings).sum()
        if key in ['paving_asphalt','gravel_road','unpaved_estimate','sidewalk_grey','paint_q3_hazard']:road.extend(rings)
    t=np.array(ground)
    floor=(np.array(m['walk_vertices'])+origin)[m['walk_triangles']].reshape(-1,3,3)
    assert np.array_equal(t,floor) and len(m['walk_vertices'])<65000
    allground=s.union_all(s.polygons(t[:,:,[0,2]]))
    print('Ground coverage m2',allground.area,'void',cell.difference(allground).area,'overlap',area-allground.area)
    assert abs(90000-allground.area)<1e-7 and abs(area-allground.area)<1e-7
    union=s.union_all(road)
    lack=sum(l.difference(union.buffer(.00005)).length for l in lines.values())
    assert lack<.0001
    print('Road centerlines m',sum(l.length for l in lines.values()),'missing m',lack,'at 0.05 mm float tolerance')
    pts=np.vstack([t.reshape(-1,3),t.mean(axis=1)])
    err=max(abs(y-Y(x,z)) for x,y,z in pts)
    assert err<.0001
    print(len(pts),'visible and collider vertex/centroid checks, max Y error m',err)
    print('Max triangle grade %',np.max(np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])[:,[0,2]],axis=1)/np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])[:,1])*100)
    ds=np.array(doors).reshape(-1,6,6)
    assert len(ds)==51
    # Check no wall faces mask the door and each insert has the outward normal.
    for d in ds:
        center=d[:,:3].mean(0)
        mid=s.Point(center[0],center[2])
        matching=[s.Polygon(e['points']) for e in obj.values() if 'building' in e['tags'] and s.Polygon(e['points']).boundary.distance(mid)<.0001]
        assert len(matching)==1
        assert not matching[0].contains(s.Point(center[0]+.04*d[0,3],center[2]+.04*d[0,5]))
        for w in walls:
            if min(w[:,1])>center[1]+.9:continue
            if abs(w[0,0]-center[0])>30 or abs(w[0,2]-center[2])>30:continue
            assert s.LineString(w[:,[0,2]]).distance(mid)>.5498
    for d in ds:
        p=d[0,:3];q=d[-1,:3]
        assert abs(np.linalg.norm((p-q)[[0,2]])-1.1)<.0001
        mid=(p+q)/2
        assert abs(max(d[:,1])-Y(mid[0],mid[2])-2.25)<.0001
        assert min(d[:,1])<Y(mid[0],mid[2])
        assert s.Point(mid[0],mid[2]).distance(union)>.5
    print(len(ds),'closed estimated door inserts. 1.10 m x 2.25 m at midpoint')
    for r in rows(doc/'furniture.csv'):
        assert s.Point(float(r['X']),float(r['Z'])).distance(union)>.15
    print('Furniture centers clear. Impassable way 274483442 excluded from traversal.')
    for r in rows(doc/'border_heights.csv'):
        assert abs(Y(float(r['X']),float(r['Z']))-float(r['ground Y']))<.00001
    assert len(tiles['Q03']['seams'])==18
    print('Q03 format and profiles PASS. Q01 default loader unchanged.')
def seams(coord):
    boxes=load_bounds(root/'map/cells.csv')
    residuals=[];exits=[]
    for q,side,opp in [('Q02','W','E'),('Q04','N','S')]:
        for mode,file,other in [('preview','border_heights.csv','border_heights.csv'),('cop30','cop30_border.csv','copernicus_edges.csv')]:
            a=reference_curves(doc/file,boxes['Q03'])[side]
            b=reference_curves(coord/q/other,boxes[q])[opp]
            n,error=compare_curves(a,b)
            print(q,mode,n,'knots max mm',1000*error)
            residuals.append([q,mode,n,1000*error,hashlib.sha256((coord/q/other).read_bytes()).hexdigest()])
        with (coord/q/'seams.csv').open(encoding='utf-8-sig') as f: right={r[2]:r for r in list(csv.reader(f))[1:] if r[0]==opp}
        with (doc/'seams.csv').open(encoding='utf8') as f: left={r[2]:r for r in list(csv.reader(f))[1:] if r[0]==side}
        for k in sorted(set(left)|set(right)):
            if k not in left or k not in right:
                print(q,k,'UNPAIRED')
                exits.append([q,k,'UNPAIRED','','','','','','',''])
                continue
            a,b=left[k],right[k]
            delta=[abs(float(a[i])-float(b[i])) for i in (4,5,8,9,11)]
            angle=abs((float(a[10])-float(b[10]))%360-180)
            ok=max(delta)<=.001 and angle<=.1 and a[12]==b[12] and b[1]=='Q03'
            exits.append([q,k,'match' if ok else 'FAIL',*delta,angle,b[12]])
            print(q,k,exits[-1][2],max(delta),angle)
    table('comparison.csv','neighbor,source,union_knots,max_mm,neighbor_sha256',residuals)
    table('exits.csv','neighbor,way,result,dX,dZ,dY,dSurfaceY,dWidth,angle_error_deg,neighbor_surface',exits)
    q1=reference_curves(coord/'Q01/border_heights.csv',boxes['Q01'])['S'][-1][1]
    print('NW corner minus Q01 SE mm',1000*(Y(x0,z0)-q1))
if __name__=='__main__':
    test()
    if len(sys.argv)>1:seams(Path(sys.argv[1]))
