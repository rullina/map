"""Offline K67 acceptance checks. Pass Base, Model16, Tavda-Q03-draft and a writable scratch directory."""
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
import gzip, json, math, re, sys
import numpy as np
import shapely as sh
from PIL import Image

if not __debug__:
    raise RuntimeError("Run with assertions enabled")
base, model, draft, scratch = [Path(a).resolve() for a in sys.argv[1:5]]
sys.path[:0] = [str(base/'tools/District15'), str(base/'tools/District16')]
from common import sha, read, STREAM as S, QUARTERS as Q
import geometry as g
import check_parcels as parcels
from probe import load_part

k, paired, assets = model/'K67', S/'Paired/Q03', base/'Assets/Q03Pairs'
report = dict(base='308c627be6149702612258d82ec5e3fb83acad2b', sha256={}, bakes={})
def pin(path):
    for root, key in [(base,'Base'),(model,'Model16'),(draft,'Q03-draft')]:
        if path.is_relative_to(root):
            report['sha256'][key+'/'+path.relative_to(root).as_posix()] = sha(path)
            return path
    raise ValueError(path)

def record(path):
    return read(pin(path))

for script in ['TavdaParcels','TavdaStudies','TavdaQuarterMesh','TavdaNeighborhood','TavdaWorldBootstrap']:
    pin(base/f'Assets/Scripts/Tavda/{script}.cs')
for name in ['District15/geometry','District15/probe','District15/common','District16/check_parcels']:
    pin(base/f'tools/{name}.py')
manifest = record(Q/'q03_override.json')
district = record(Q/'district.json')
sites = record(paired/'sites.json')['sites']
idx = record(S/'Details/index.json')
placement = record(k/'placement.json')
item, = placement['objects']
old, = [r for r in sites if r['id']==274846228]
O, E = np.array(item['world_xyz']), np.array(item['front_eye'])
assert placement['cell']=='Q03' and item['feature']=='274846228' and item['replace']==['274846228']
assert item['id']=='K67-274846228' and item['epoch']=='2024-09' and item['status']=='review'
assert item['yaw']==0 and item['world_xyz']==old['position'] and old['yaw']==161.4
assert manifest['house_ids'].count(old['id'])==1 and len(sites)==36
assert not any(r['feature']==old['id'] for r in record(S/'Kirova/sites.json')['sites'])
pin(k/item['blend'])
assert sha(k/'placement.json') in pin(k/'READY.txt').read_text()
front = record(k/'views/poses.json')['front']
height = parcels.eye_height(district,E)
assert abs(height-1.72)<.001
report['candidate'] = dict(item, frame=0, verticalFov=front['vertical_fov'], geometry_only=True,
                           oldSite=old, walkY=E[1]-height, eyeHeight=height, cameraCorrection=None)
osm = {r['id']:r for r in record(base/'tools/Q03/osm.json')['objects']}
center = np.mean(osm[old['id']]['points'][:-1],axis=0)
report['osmCenterDistanceM'] = float(np.linalg.norm(center-O[[0,2]]))
assert report['osmCenterDistanceM'] < .001

def hull(t):
    return sh.MultiPoint(t.reshape(-1,3)[:,[0,2]]).convex_hull

def nodes(path, origin, check=False):
    glb = g.GLB(path)
    obj = {}
    for i in glb.j['scenes'][0]['nodes']:
        node = glb.j['nodes'][i]
        assert 'children' not in node and np.array_equal(g.pose(node),np.eye(4))
        pieces = []
        for p in glb.j['meshes'][node['mesh']]['primitives']:
            a = p['attributes']
            faces = glb.array(p['indices']).reshape(-1,3)
            t = glb.array(a['POSITION'])[faces].astype(float)
            if check:
                cross = np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
                assert ((cross*glb.array(a['NORMAL'])[faces].mean(axis=1)).sum(axis=1)>0).all()
            pieces.append(t)
        t = np.concatenate(pieces)
        if check:
            assert (np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])*t[:,0]).sum()>0
        obj[node['name']] = t+origin
    return obj

def bake(role, count, parts):
    path = pin(k/item[role])
    solid = role=='collision'
    result = g.bake(path,path.stem,'collision' if solid else 'building')
    t = parcels.payload(result,O)
    assert len(t)==count and len(result['materials'])==(1 if solid else 21)
    assert all(-1069<=x< -769 and -206<=z<94 for x,_,z in [t.min((0,1)),t.max((0,1))])
    if not solid:
        desc = record(k/'maps/materials.json')
        for mat in result['materials']:
            name = mat['name'].split(' | ')[1]
            assert not (mat['both'] or mat['leaf'] or mat['cutoff'])
            assert abs(mat['rough']-desc[name]['roughness'])<1e-6
            assert abs(mat['metallic']-desc[name]['metallic'])<1e-6
            for channel, suffix in [('albedo','C'),('normal','N')]:
                with Image.open(k/'maps'/(name+suffix+'.png')) as src, Image.open(g.TARGET/'Textures'/mat[channel]) as dst:
                    assert np.array_equal(src.convert('RGB'),dst.convert('RGB'))
    obj = nodes(path,O,True)
    assert len(obj)==parts and sum(map(len,obj.values()))==count
    report['bakes'][role] = {a:v for a,v in result.items() if a!='materials'}
    report['bakes'][role].update(nodes=parts, batches=len(result['materials']), maps=0 if solid else 42)
    return obj

with TemporaryDirectory(dir=scratch) as tmp:
    g.TARGET = parcels.DETAILS = Path(tmp)
    visual, solid = bake('glb',138580,65), bake('collision',252,17)
v, c = [sh.union_all([hull(t) for t in obj.values()]) for obj in (visual,solid)]
assert c.distance(sh.Point(E[[0,2]]))>.42

# Distinguish plate and window edges from zero-area projections, including vertical faces.
def faces(t):
    return sh.convex_hull(sh.multipoints(t[:,:,[0,2]]))

def module(path, origin):
    xyz, groups = load_part(pin(path))
    return {name:(xyz[:,:3]+origin)[ix] for name,_,ix in groups}

def contact(path,origin,previous=False):
    counts = {}
    for name,t in module(path,origin).items():
        a = faces(t)
        n = [int(sh.intersects(a,r).sum()) for r in (v,c)]
        if any(n):
            ids = np.flatnonzero(sh.intersects(a,v))
            assert len(ids) and ids[-1]-ids[0]+1==len(ids)
            counts[name]=dict(visualStart=int(ids[0]),visualCount=n[0],solidCount=n[1])
    assert bool(counts)==previous, (path,counts)
    report.setdefault('moduleHullContactsVisualSolid',{})[path.relative_to(S).as_posix()]=counts

for row in manifest['modules']:
    name = row['cache']
    if name==manifest['terrain']:
        ground = module(Q/name,row['origin_world'])
    else:
        contact(Q/name,row['origin_world'],name in ('q03_houses.bytes','q03_estimates.bytes'))
for row in record(paired/'parts.json')['parts']:
    contact(paired/row['cache'],row['origin_world'])
median, = [p for p in idx['parts'] if p['target'].startswith('Q03/')]
assert median['solid'] and median['file']=='median.bytes'
contact(S/'Details'/median['file'],median['origin'])
trees = [r for r in idx['objects'] if r['owner']=='Q03']
assert {t['key'] for t in trees}=={f'Q03-KM{i:02}' for i in range(1,11)}
gaps = {}
for tree in trees:
    m = tree['mesh']
    assert not tree['solid'] and tree['yaw']==0 and tree['mode']=='district'
    assert sha(pin(S/'Details'/m['file']))==m['sha256']
    lo,hi = [np.array(m[key])+tree['origin'] for key in ('low','high')]
    gaps[tree['key']] = v.distance(sh.box(lo[0],lo[2],hi[0],hi[2]))
assert min(gaps.values())>0
report['preserveMedian'] = dict(patch=median, boundsGapM=gaps)

# Use actual projected triangles for the shared edge, not the convex envelope.
def region(t):
    a = sh.polygons(t[:,:,[0,2]])
    return sh.union_all(a[sh.area(a)>1e-12])

roads = ['road_shoulder','paving_asphalt','sidewalk_grey','gravel_road','unpaved_estimate']
buffers = [(r['id'],sh.LineString(osm[r['id']]['points']),r['width_m']/2) for r in manifest['road_profiles']]
report['roadAxisMinusHalfWidthM'] = [min((x.distance(line)-w,i) for i,line,w in buffers) for x in (v,c)]
assert min(r[0] for r in report['roadAxisMinusHalfWidthM'])>0
surfaces = {name:region(t) for name,t in ground.items()}
def upper(t):
    return t[g.unit(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]))[:,1]>.9]

patches = {n:region(upper(t)) for n,t in visual.items() if n.startswith('30 ')}
cover = sh.union_all(list(patches.values()))
verge = patches['30 Ground EST | Verge']
drive = faces(ground['paint_q3_drive'])
ids = np.flatnonzero(sh.intersects(drive,verge))
paint = sh.union_all(drive[ids])
report['ground'] = dict(driveFacesZeroBased=ids.tolist(), driveM2=paint.area, uncoveredM2=paint.difference(verge).area,
    coverM2={n:cover.intersection(p).area for n,p in surfaces.items()},
    solidGapM={n:c.distance(surfaces[n]) for n in roads})
assert len(ids)==12 and paint.difference(verge).area<1e-6
assert all(c.disjoint(surfaces[n]) and cover.intersection(surfaces[n]).area<1e-6 for n in roads)
assert all(hull(t).disjoint(surfaces[n]) for key,t in visual.items() if key not in patches for n in roads)

walk = (np.array(district['walk_vertices'])+district['origin_world'])[np.array(district['walk_triangles']).reshape(-1,3)]
def local(t):
    return t[((t.max(axis=1)>=O-45)&(t.min(axis=1)<=O+45)).all(axis=1)]

def levels(t,points):
    a,b,d = local(t).transpose(1,0,2)
    inv = np.linalg.inv(np.stack([b-a,d-a],axis=-1)[:,[0,2]])
    values = []
    for p in points:
        w = (inv@(p-a)[:,[0,2],None]).squeeze(-1)
        ok = (w.min(1)>=-1e-6)&(w.sum(1)<=1.000001)
        assert ok.any(), p
        values.append((a[:,1]+w[:,0]*(b-a)[:,1]+w[:,1]*(d-a)[:,1])[ok].mean())
    return np.array(values)

terrain = np.concatenate(list(ground.values()))
for name in patches:
    t = visual[name]
    tops = upper(t)
    pts = np.unique(tops.reshape(-1,3),axis=0)
    dy = pts[:,1]-levels(terrain,pts)
    delta = pts[:,1]-levels(walk,pts)
    expected = .008 if 'wear' in name else .005
    assert abs(dy-expected).max()<.00005 and abs(delta-expected).max()<.00005
    report.setdefault('patchMinusWalkM',{})[name]=[delta.min(),delta.max()]
for name,t in solid.items():
    if name.endswith(('header','Door','Garage east','Garage west')):
        continue
    foot = np.unique(t[t[:,:,1]<t[:,:,1].min()+1e-5],axis=0)
    dy = foot[:,1]-levels(walk,foot)
    assert dy.max()<0
    report.setdefault('solidBaseMinusWalkM',{})[name]=[dy.min(),dy.max()]

def boxes(data):
    mat = np.array(data['blenderToWorld'])[:3]
    for _,x,y,z,w,d,h,yaw in data['colliderBoxes_localXYZ_widthDepthHeight_angleCCW']:
        angle = math.radians(yaw)
        cs,sn = math.cos(angle),math.sin(angle)
        yield hull(np.array([[x+cs*u-sn*v,y+sn*u+cs*v,z,1]
            for u in (-w/2,w/2) for v in (-d/2,d/2)])@mat.T)

# Audit both branches using the actual prefab, keeping all repeated names.
text = pin(assets/'Resources/Q03/Q03-274846228.prefab').read_text()
assert text.count('MeshRenderer:')==125 and text.count('BoxCollider:')==41
names = re.findall(r'^  m_Name: (.+)$',text,re.M)
report['mask'] = dict(root='Q03/Q03 studied/Q03-274846228',renderers=125,boxes=41,children={})
for phase,folder in [('reference2024','properties'),('garden2024','gardens')]:
    for suffix in [224,228,233,296]:
        stem = f'Q03-274846{suffix}-{phase}'
        data = record(assets/'Models'/f'{stem}.json')
        pin(assets/'Models'/f'{stem}.fbx')
        distances = [box.distance(c) for box in boxes(data)]
        contacts = distances.count(0)
        assert contacts==(13 if suffix==228 and phase=='reference2024' else 0)
        report.setdefault('pairedBoxPlan',{})[stem] = dict(total=len(distances), contacts=contacts,
                                                            nearestM=min(distances,default=None))
        pose = np.array(data['blenderToWorld'])[:3]
        parts = json.loads(gzip.decompress(pin(draft/folder/f'{stem}.gz').read_bytes()))
        parts = [p for p in parts if not p[0].startswith('STAGE')]
        if suffix==228:
            assert stem in names and data['unityPosition']==O.tolist()
            tags = [s[0] for s in data['colliderBoxes_localXYZ_widthDepthHeight_angleCCW']]
            report['mask']['children'][stem]=dict(boxes=dict(Counter(tags)),renderers=len(parts),
                surfaces=[n for n,m,vs,fs in parts if n.startswith('EST surface')])
            continue
        # Refine any component hull contact against individual K67 triangles.
        sep = math.inf
        for n,_,vs,_ in parts:
            h = hull(np.c_[vs,np.ones(len(vs))]@pose.T)
            if h.intersects(v):
                gap = min(sh.distance(h,faces(t)).min() if h.intersects(hull(t)) else h.distance(hull(t)) for t in visual.values())
            else:
                gap = h.distance(v)
            sep = min(sep,gap)
        assert sep>0,stem
        report.setdefault('pairedSourceVisualGapLowerM',{})[stem]=sep
assert Counter(n.removeprefix('Collision ') for n in names if n.startswith('Collision '))==sum(
    (Counter(child['boxes']) for child in report['mask']['children'].values()),Counter())
assert sum(child['renderers'] for child in report['mask']['children'].values())==125

for neighbor in ['K65','Q03']:
    row, = record(model/neighbor/'placement.json')['objects']
    for key,obj in [('glb',visual),('collision',solid)]:
        other = nodes(pin(model/neighbor/row[key]),np.array(row['world_xyz']))
        a,b = [[hull(t) for t in shapes.values()] for shapes in [obj,other]]
        sep = min(x.distance(y) for x in a for y in b)
        assert sep>0
        report.setdefault('neighborHullGapM',{})[row[key]]=sep

# Front-facing world rays against collision triangles, with the original local survey axes.
angle = math.radians(18.6)
s,co = math.sin(angle),math.cos(angle)
axes = np.array([[co,0,s],[s,0,-co],[0,1,0]])
def hit(start,d,skip=''):
    best = (math.inf,'')
    for n,t in solid.items():
        if n=='Solid | '+skip:
            continue
        a,b,c0 = t.transpose(1,0,2)
        p = np.cross(d,c0-a)
        det = ((b-a)*p).sum(1)
        den = np.where(det>1e-9,det,1)
        q = np.cross(start-a,b-a)
        u,w,h = [z.sum(1)/den for z in ((start-a)*p,d*q,(c0-a)*q)]
        good = (det>1e-9)&(u>=0)&(w>=0)&(u+w<=1)&(h>0)
        if good.any():
            best = min(best,(h[good].min(),n))
    return best

for name,pt,d in [('Frame',(-1,-6,1.72),1),('Street',(2,-12,.64),1),('East',(9,-4,.81),-3),
                  ('West',(-7.8,-7,1.1),0),('T1 trunk',(3.49,-8,.94),1),
                  ('Garage west',(-10.61,-12,1.23),1),('Garage east',(-9.5,-12,1.23),1),
                  ('Garage header',(-9.5,-12,2.21),1),('Door',(-7.31,-10,1.24),1),
                  ('Step',(-7.31,-4.51,1.1),-1),('Roof proxy',(.81,.1,10),-1)]:
    start = O+pt@axes
    direction = axes[d] if d>=0 else -axes[d]
    distance,part = hit(start,direction)
    assert part=='Solid | '+('Frame' if name=='Roof proxy' else name), (name,part)
    report.setdefault('worldRays',{})[name]=dict(start=start.tolist(),direction=direction.tolist(),
        distance=distance,hit=(start+direction*distance).tolist(),solid=part)
    if name in ['Garage west','Garage east','Door']:
        assert hit(start,direction,name)[0]>distance+.2
approach = sh.LineString([(O+[-9.45,vv,0]@axes)[[0,2]] for vv in [-16.4,-5.4]])
assert approach.distance(c)>.42
report['approachGapM'] = approach.distance(c)

result = json.dumps(report,sort_keys=True,indent=1,allow_nan=False)+'\n'
if '--record' in sys.argv:
    Path(__file__).with_name('findings.json').write_bytes(result.encode())
else:
    assert result==Path(__file__).with_name('findings.json').read_text(), 'Inputs or findings changed'
print('K67 offline checks passed. Unity, Player and owner review pending.')
