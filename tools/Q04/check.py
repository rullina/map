"""Offline assertions on serialized Q04 meshes. Supply the coordination folder for pair checks."""
from generate import *
import sys
sys.path.insert(0,str(base.parent))
import assemble,check_border_profile as gate

def read(path,origin):
    with path.open('rb') as f:
        tag,v,n,k=struct.unpack('<4siii',f.read(16))
        assert tag==b'Q01M' and v==1
        verts=np.frombuffer(f.read(n*24),'<f4').reshape(-1,6).astype(float)
        verts[:,:3]+=origin
        assert np.isfinite(verts).all()
        for _ in range(k):
            m=f.read(f.read(1)[0]).decode()
            color=f.read(3).hex()
            assert color==palette[m]
            size=struct.unpack('<i',f.read(4))[0]
            ix=np.frombuffer(f.read(size*4),'<u4').reshape(-1,3)
            a=verts[ix]
            p=a[:,:,:3]
            normal=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0])
            lengths=np.linalg.norm(normal,axis=1)
            assert min(lengths)>1e-10,(m,min(lengths))
            assert np.min(np.sum(normal*a[:,0,3:],axis=1)/lengths)>.999,(m,'winding')
            yield m,p
        assert not f.read()
def meshcheck():
    mf=assemble.validate(['Q04'])['Q04']['manifest']
    assert set(mf['house_ids'])==set(houses) and len(houses)==62
    assert not set(houses)&set(json.loads((cache/'q01_override.json').read_text(encoding='utf8'))['house_ids'])
    assert mf['terrain']==mf['collider']=='q04_ground.bytes'
    count=0
    road=[]
    land=[]
    err=[]
    for spec in mf['modules']:
        n=0
        for m,tr in read(cache/spec['cache'],spec['origin_world']):
            n+=len(tr)
            if spec['cache']==mf['terrain']:
                assert np.all(np.cross(tr[:,1]-tr[:,0],tr[:,2]-tr[:,0])[:,1]>0)
                polys=[Polygon(t[:,[0,2]]) for t in tr]
                land.extend(polys)
                if m in {r[4] for r in roads.values()}:road.extend(polys)
                for x,y,z in np.vstack([tr.reshape(-1,3),tr.mean(axis=1)]):err.append(abs(y-Y((x,z))))
        assert n==spec['triangles']
        count+=n
    merged=unary_union(land)
    gaps=(W-merged).area
    overlap=sum(t.area for t in land)-merged.area
    print('faces',count,'ground',len(land),'area',merged.area,'gap m2',gaps,'overlap',overlap,'samples',len(err),'max_m',max(err))
    assert max(err)<.0001 and gaps<.001 and overlap<.001
    actual=unary_union(road)
    omitted=sum((line-actual).length for _,line,*_ in roads.values())
    print('lines',len(roads),'length',sum(r[1].length for r in roads.values()),'missing',omitted)
    assert omitted<.001
    assert all(p.is_valid and p.distance(covered)>.5 for p,t in houses.values())
    assert all(not (p&q).area for i,(p,t) in houses.items() for j,(q,_) in houses.items() if i<j)
    assert len([r for r in osm if r['tags'].get('entrance') and refs[128848219].boundary.distance(Point(r['p'][0]))<.001])==3
    pts=s.get_coordinates(list(facets()))
    hv=[height(p) for p in pts]
    print('H extrema',[(f(hv),pts[hv.index(f(hv))].tolist()) for f in (min,max)])
    print('max terrain grade %',max(100*math.hypot(*np.linalg.solve(t[1:]-t[0],np.array([Y(q)-Y(t[0]) for q in t[1:]]))) for f in facets() for t in [np.array(list(f.exterior.coords)[:3])]))
    for i in range(11):
        for j in range(11):
            p=X+30*i,Z+30*j
            assert abs(height(p,'t06')-height(p,'cop'))<1e-8
    assert len(list(exits()))==16
    assert len([1 for i,r in roads.items() if i in names])==7
def compare(folder):
    refs=gate.load_bounds(root/'map/cells.csv')
    def curves(q,file):
        f=doc if q=='Q04' else folder/q
        return gate.reference_curves(f/file,refs[q])
    def other(q):
        with (folder/q/'seams.csv').open(encoding='utf-8-sig') as fp:return list(csv.reader(fp))[1:]
    records=[]
    for q,side,opp in [('Q01','W','E'),('Q03','S','N')]:
        for file,cf in [('border_heights.csv','border_heights.csv'),('copernicus_edges.csv','cop30_border.csv' if q=='Q03' else 'border_heights.csv')]:
            a=curves('Q04',file)[side]
            b=curves(q,cf)[opp]
            n,e=gate.compare_curves(a,b)
            print(q,file,n,'max m',e)
            if file=='border_heights.csv' or q=='Q03':assert e<=.001
            xs=sorted(set([r[0] for r in a+b]))
            diff=[[x,gate.curve_height(a,[p[0] for p in a],x),gate.curve_height(b,[p[0] for p in b],x)] for x in xs]
            csvout(q+'_'+file[:-4]+'_comparison','station,Q04_Y,neighbor_Y,difference_m',[[x,y,z,y-z] for x,y,z in diff])
        b={int(r[2]):r for r in other(q) if r[0]==opp}
        for r in exits():
            if r[0]!=side:continue
            v=b.pop(r[2])
            dx,dz,dy,ds,dw=[r[k]-float(v[k]) for k in (4,5,8,9,11)]
            az=abs((r[10]-float(v[10]))%360-180)
            ok=max(map(abs,(dx,dz,dy,ds,dw)))<=.001 and az<=.1 and r[12]==v[12]
            records.append([q,r[2],dx,dz,dy,ds,dw,az,r[12],v[12],ok])
            if not ok:print('OPEN',records[-1])
            if q=='Q03':assert ok
        assert not b
    csvout('exits_check','neighbor,way,dx,dz,dy,dSurface,dWidth,angle_error_deg,tag,other_tag,pass',records)
def controls():
    rows=[]
    for i,j,u,v in [(46033690,95543832,209,963),(129834803,95543832,312,627),(129834803,46033695,779,762),(129876268,130410552,412,317),(168349910,130410552,423,280),(129876268,46033695,860,450),(168349910,46033695,877,402)]:
        x,z=(roads[i][1]&roads[j][1]).coords[0]
        dx=(65.2554+.0067*(u+.5)/1184-65.274283)*sx-x
        dz=(58.04342-58.0485+.0037*(v+.5)/1235)*sz-z
        rows.append([i,j,x,z,u,v,round(dx,2),round(dz,2),round(math.hypot(dx,dz),2),*[round(height((x,z),k),3) for k in ('preview','cop','ged','skadi')]])
    csvout('junctions','way1,way2,X,Z,col,row,dx,dz,distance,preview,cop,ged,skadi',rows)
def western_materials():
    # Compare finished ground bands, excluding Q01 paint overlays.
    def edge_bands(tile,modules,delta):
        manifest=json.loads((cache/(tile+'_override.json')).read_text(encoding='utf8'))
        bands={}
        for spec in manifest['modules']:
            if spec['cache'] not in modules:continue
            for m,tr in read(cache/spec['cache'],spec['origin_world']):
                if m in ('road_worn','paint_crossing'):continue
                p=unary_union([Polygon(a[:,[0,2]]) for a in tr])
                e=LineString([(X+delta,Z),(X+delta,Z+300)])
                for seg in s.get_parts(p&e):
                    if seg.length>.0001:bands.setdefault(m,[]).append((seg.bounds[1],seg.bounds[3]))
        return bands
    rows=[]
    for tile,modules,offset in [('q01',['q01_roads_seams_nw.bytes'],-.0001),('q04',['q04_ground.bytes'],.0001)]:
        bands=edge_bands(tile,modules,offset)
        for r in exits():
            if r[0]!='W':continue
            m=roads[r[2]][4]
            a,b=next((a,b) for a,b in bands[m] if a<=r[5]<=b)
            n=min((low,hi) for low,hi in bands['road_shoulder'] if abs(hi-a)<.002)
            f=min((low,hi) for low,hi in bands['road_shoulder'] if abs(low-b)<.002)
            rows.append([tile,r[2],m,palette[m],a,b,n[1]-n[0],f[1]-f[0]])
    csvout('west_materials','tile,way,material,sRGB,north_Z,south_Z,north_shoulder_Z,south_shoulder_Z',rows)
    for a,b in zip(rows[:4],rows[4:]):
        assert a[1:4]==b[1:4] and abs(a[6]-b[6])<.001 and abs(a[7]-b[7])<.001

def side_view():
    svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1440" height="940" viewBox="0 0 1440 940"><rect width="100%" height="100%" fill="#fafaf6"/><g font-family="Arial" fill="#173e3d">',
        '<text x="56" y="58" font-size="32" font-weight="bold">Q04   /   Street elevations at equal horizontal and vertical scale</text>',
        '<text x="56" y="98" font-size="19">4 pixels per metre on both axes · One-metre stations · Source datums unadjusted · No surveyed street levels</text>']
    for row,i in enumerate([46033695,129876268,168349910,129834803,46033690,130410552,95543832]):
        line=route(i,roads[i][1])
        ss=list(range(math.ceil(line.length)))+[line.length]
        y=153+row*105
        d='south' if i in (46033695,95543832,130410552) else 'east'
        svg.append(f'<text x="56" y="{y}" font-size="20" font-weight="bold">{names[i]} · {d} · {line.length:.1f} m</text>')
        for j in range(0,int(line.length)+1,50):
            x=56+j*4
            svg.append(f'<path stroke="#b3c4bc" d="M{x},{y+12}v49"/><text x="{x-4}" y="{y+79}" font-size="14">{j}</text>')
        for k,col in [('ged','#c55c28'),('preview','#116657')]:
            path=' '.join(f'{56+4*j:.3f},{y+15+(82-height(line.interpolate(j).coords[0],k))*4:.3f}' for j in ss)
            svg.append(f'<polyline stroke="{col}" stroke-width="2" fill="none" points="{path}"/>')
    svg.append('<text x="56" y="900" font-size="18"><tspan fill="#116657">Green · Q01-compatible preview</tspan><tspan dx="32" fill="#c55c28">Orange · GEDTM30</tspan><tspan dx="32">© OpenStreetMap contributors · ODbL 1.0 · Terrain Tiles / USGS · Ho et al.</tspan></text></g></svg>')
    (doc/'equal_scale.svg').write_text('\n'.join(svg)+'\n',encoding='utf8')

if __name__=='__main__':
    meshcheck()
    controls()
    side_view()
    western_materials()
    if len(sys.argv)>1:compare(Path(sys.argv[1]))
