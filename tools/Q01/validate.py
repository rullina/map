"""Offline checks of the delivered cache, OBJ, materials, intersections and height grid."""
import json, math, struct, sys, io
from pathlib import Path
from collections import defaultdict
from shapely.geometry import Polygon, LineString, Point
from shapely.ops import polygonize, unary_union
from generate import S,O,Q,raw,D,H,roads,buildings,nodes,np,entrance,u,N
from streetscape import ENTRANCE_LABELS, GLYPHS


def check_entrance_labels(triangles, normals):
    # From the street, the displayed Game/Player frame reads along +u after the URP pass.
    along = triangles[:, :, ::2] @ u
    depth = triangles[:, :, ::2] @ N
    lettering = np.all(abs(depth - depth.min()) < .00004, axis=1)
    assert lettering.any() and np.all(normals[lettering, ::2] @ N < 0), 'Entrance text must face the street'
    center = (along.min() + along.max()) * .5
    xy = np.stack((along[lettering] - center, triangles[lettering, :, 1] - H(entrance)), axis=-1)
    ink = unary_union([Polygon(points) for points in xy])
    for label, bottom, width, row_height in ENTRANCE_LABELS:
        glyphs = [bytes.fromhex(GLYPHS[char]) for char in label]
        columns = len(glyphs) * 6 - 1
        for column in range(columns):
            char, stroke = divmod(column, 6)
            x = width * ((column + .5) / columns - .5)
            for row, mask in enumerate(glyphs[char]):
                y = bottom + (6.5 - row) * row_height
                expected = stroke < 5 and bool(mask & (16 >> stroke))
                assert ink.covers(Point(x, y)) == expected, (label, column, row)


cfg=json.loads((S/'quarters/q01_override.json').read_text(encoding='utf-8'))
assert not (S/'chunks').exists() and max(raw.shape)<=20
assert len(list((S/'quarters').glob('q01_*.bytes')))==12
assert len(list(O.glob('*.obj')))==12
ground=[]
assert set(cfg['house_ids'])==set(buildings)
assert cfg['bounds']==D['bounds'] and len(cfg['modules'])==12
hard=('paving_asphalt','sidewalk_grey','sand_road','gravel_road','unpaved_estimate')
floorKeys=hard+('stadium_grass','stadium_track_clay','road_shoulder','terrain_grass','yard_pale','yard_track','yard_olive','yard_edge','yard_green','yard_earth','yard_loam')
solid=lambda s: not s.startswith(('print_', 'bloom_')) and s not in floorKeys and not s.startswith(('foliage_','paint_','bush_','trim_window')) and s not in ('road_worn','glass_s1','court_net')
allFaces=set();triangles=0;collision=len(cfg["walk_triangles"])//3;surface=[];worst=0;count=0;plates={}
labels_checked = False
final="--final" in sys.argv
car_faces=[]
school_faces=[]
for j,spec in enumerate(cfg['modules']):
    f=io.BytesIO((S/'quarters'/spec['cache']).read_bytes())
    assert f.read(4)==b'Q01M'
    rev,n,k=struct.unpack('<iii',f.read(12));assert rev==1 and n==spec['vertices']
    v=np.frombuffer(f.read(24*n),dtype='<f4').reshape(n,6)
    assert np.isfinite(v).all()
    assert np.max(abs(np.linalg.norm(v[:,3:],axis=1)-1))<.00001
    obj=O/spec['file'];pts=[];mats=defaultdict(list);normals=[]
    params={}
    for line in obj.with_suffix('.mtl').read_text(encoding='ascii').splitlines():
        if line.startswith('newmtl '):mat=line.split()[1]
        if line.startswith('Kd '):params[mat]=np.array(line.split()[1:],dtype=float)
    with obj.open(encoding='ascii') as fi:
        for line in fi:
            if line.startswith('usemtl '):mat=line.split()[1]
            if line.startswith('v '):pts.append([float(a) for a in line.split()[1:]])
            if line.startswith('vn '):normals.append([float(a) for a in line.split()[1:]])
            if line.startswith('f '):
                x,y,z=[int(a.split('/')[0])-1 for a in line.split()[1:]]
                mats[mat].append((x,z,y))
    assert np.allclose(np.array(pts)*[-1,1,1],v[:,:3],rtol=0,atol=.00002)
    assert np.allclose(np.array(normals)*[-1,1,1],v[:,3:],rtol=0,atol=.000002)
    assert k==len(mats)
    start=triangles
    walls=[]
    for _ in range(k):
        key=f.read(f.read(1)[0]).decode('ascii')
        rgb=np.array(list(f.read(3)))/255
        assert np.max(abs(rgb-params[key]))<.00001
        size=struct.unpack('<i',f.read(4))[0];assert size>0
        ids=np.frombuffer(f.read(4*size),dtype='<i4').reshape(-1,3)
        assert ids.min()>=0 and ids.max()<n and np.array_equal(ids,mats[key])
        t=v[ids,:3].astype(float)+spec['origin_world']
        triangles+=len(ids)
        if solid(key):collision+=len(ids)
        norms=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
        assert np.all(np.sum(norms*v[ids[:,0],3:],axis=1)>0),key
        if final and spec['cache']=='q01_optional.bytes' and key.startswith('car_'):
            car_faces.extend(t)
        if final and j==0 and key=='wall_s1_white':
            school_faces.extend(t)
        if spec['cache'] == 'q01_optional.bytes' and key == 'print_gold':
            check_entrance_labels(t, norms)
            labels_checked = True
        for tri in t:
            token=tuple(sorted(tuple(row) for row in tri));assert token not in allFaces, (j,key,tri)
            allFaces.add(token)
        assert not key.startswith('shed_')
        if key in floorKeys:
            assert norms[:,1].min()>0
            for tri in t:
                ground.append(Polygon(tri[:,::2]))
                for x,y,z in [*tri,tri.mean(0),*((tri+np.roll(tri,1,axis=0))*.5)]:
                    assert abs(y-H([x,z]))<.0001 and Q.buffer(.0001).covers(Point(x,z))
        if key in hard or key in ('stadium_grass','stadium_track_clay','paint_sport','paint_crossing','paint_yellow','road_shoulder','road_worn'):
            assert norms[:,1].min()>0
            lift={'paint_sport':.023,'paint_crossing':.021,'paint_yellow':.021,'road_worn':.017}.get(key,0.)
            for tri in t:
                for x,y,z in [*tri,tri.mean(0),*((tri+np.roll(tri,1,axis=0))*.5)]:
                    err=abs(y-H([x,z])-lift);worst=max(err,worst);count+=1
                    assert err<.0002 and Q.buffer(.0001).contains(Point(x,z)),(key,x,y,z,err)
                if key in hard:surface.append(Polygon(tri[:,::2]))
        if key.startswith('wall'):
            for tri in t:
                if np.ptp(tri[:,1])>2.75:
                    coords=np.round(tri[:,::2],3)
                    if Polygon(coords).area<1e-5:walls.append(LineString(coords))
        if j==0 and key=='school_door':
            front=t.reshape(-1,3)[:,::2];front=front[front[:,1]>-343]
            doorError=math.dist((front.min(0)+front.max(0))*.5,nodes[1754460608])
            assert doorError<.12
    if walls:
        multi=unary_union(list(polygonize(unary_union(walls))))
        for pp in getattr(multi,'geoms',[multi]):
            i=min(buildings,key=lambda ii:pp.centroid.distance(buildings[ii].centroid))
            assert i not in plates and pp.hausdorff_distance(buildings[i])<.002,i
            plates[i]=pp
    assert not f.read() and triangles-start==spec['triangles']
    print(spec['file'],n,'vertices,',triangles-start,'triangles')
assert len(plates)==40 and triangles==cfg['total_triangles']
assert labels_checked, 'Missing entrance lettering'
if final:
    from check_shells import check_shells
    check_shells(school_faces,car_faces,D)
roadmesh=unary_union(surface)
for i,r in roads.items():assert r.intersection(Q).difference(roadmesh.buffer(.01)).length<.001,i
print('PASS | mesh faces:',triangles,'collision input:',collision,'unique:',len(allFaces))
print('PASS | roads:',len(roads),'building outlines:',len(plates),'door centre error (m):',round(doorError,4))
print('PASS | terrain samples:',count,'max. absolute offset error (m):',round(worst,7))
print('PASS | entrance labels: front-facing glyphs in display order')

foot=unary_union(ground)
assert abs(sum(piece.area for piece in ground)-90000)<0.05
assert Q.symmetric_difference(foot).area<0.05
assert set(m['cache'] for m in cfg['modules'])=={p.name for p in (S/'quarters').glob('q01_*.bytes')}
print('PASS | Q01. Ground area (m2):',round(foot.area,3),'height grid',raw.shape,'plants (trees):',cfg['illustrative_trees'])

walk=np.array(cfg['walk_vertices'])[np.array(cfg['walk_triangles']).reshape(-1,3)]+[-1219,35,-356]
assert len(walk)>0 and np.isfinite(walk).all()
shapes=[Polygon(tri[:,::2]) for tri in walk]
assert abs(sum(x.area for x in shapes)-90000)<.02 and unary_union(shapes).symmetric_difference(Q).area<.02
for tri in walk:
    assert np.cross(tri[1]-tri[0],tri[2]-tri[0])[1]>0
    for x,y,z in [*tri,tri.mean(0)]:
        assert abs(y-H([x,z]))<.0001
print('PASS | continuous floor triangles:',len(walk),'visual union deficit + excess in m2:',round(foot.symmetric_difference(Q).area,6))

rooms=json.loads((O.parent/'rooms.json').read_text())['rooms']
for kind,num,area in [('class',11,532),('practice',4,193),('library',1,55),('gym',1,280)]:
    a=[r for r in rooms if r['kind']==kind]
    assert len(a)==num and abs(sum(r['net_m2'] for r in a)-area)<.01
    print('PASS | assumed layout:',kind,num,area,'m2')
