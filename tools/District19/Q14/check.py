"""Read-only baseline check. Run with -B and explicit Base and Model16/Q14 paths."""
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import struct
import sys

for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[key]='1'
import numpy as np
import shapely as sh
from PIL import Image

if len(sys.argv) not in (3,4) or not __debug__:
    sys.exit('Use python -B check.py BASE MODEL16/Q14 [OVERLAY] with assertions on')
root,src=map(lambda p:Path(p).resolve(),sys.argv[1:3])
overlay=Path(sys.argv[3]).resolve() if len(sys.argv)==4 else None
sys.path.insert(0,str(root/'tools/District15'))
import geometry as geo
from common import read,sha,QUARTERS,STREAM
from probe import load_part

t14=root/'Studies/T14'
manifest=read(QUARTERS/'q14_override.json')
district=read(QUARTERS/'district.json')
record=read(src/'placement.json')
lot,=record['objects']
trace=read(src/'trace.json')
poses=read(src/'poses.json')
origin=np.array(lot['world_xyz'])
eye=np.array(lot['front_eye'])
target=np.array(lot['target'])
assert record['cell']=='Q14' and lot['id']=='Q14-274846259' and lot['feature']==trace['id']=='274846259'
assert lot['epoch']=='2026-07' and lot['status']=='review' and lot['yaw']==0 and lot['replace']==[]
assert trace['origin']==lot['world_xyz']==[-700.4898429072097,36.999008,-44.27176148844417]
assert np.linalg.norm(np.mean(trace['osm_xz'],0)-origin[[0,2]])<1e-9
assert manifest['house_ids']==[274846255] and district['cells'].count('Q14')==1
assert [p['cache'] for p in manifest['modules']]==['q14_ground.bytes','q14_property.bytes']
assert manifest['terrain']=='q14_ground.bytes'
assert all(lot['feature'] not in p.read_text('utf-8') for p in
           [STREAM/'Details'/name for name in ('index.json','parcels.json','fire59.json')])
assert all(274846259 not in map(int,read(QUARTERS/(q.lower()+'_override.json'))['house_ids'])
           for q in district['cells'])
assert not any(-769<=p['origin'][0]<-469 and -206<=p['origin'][2]<94
               for p in read(STREAM/'Details/index.json')['objects'])
pins={k:sha(src/lot[k]) for k in ('blend','glb','collision')}
pins.update(placement=sha(src/'placement.json'),terrain=sha(QUARTERS/manifest['terrain']),
            geometry_only=True,verticalFov=poses['front']['fov'])
assert pins['placement']=='ecf9ccb75a7f2e980a64c346915615c1835abf5051aa97789422e21066a22ceb'
assert pins['placement'] in (src/'READY.txt').read_text('utf-8-sig')
assert lot['front_eye']==poses['front']['xyz'] and lot['target']==poses['front']['target']
inputs=[root/'tools/District15'/n for n in ('geometry.py','probe.py','common.py')]
inputs += [root/'Assets/Scripts/Tavda'/n for n in ('TavdaQuarterMesh.cs','TavdaParcels.cs','TavdaStudies.cs')]
inputs += [QUARTERS/n for n in ('q14_override.json','q14_property.bytes','district.json')]
inputs += [STREAM/'Details'/n for n in ('parcels.json','index.json','fire59.json')]
inputs += [t14/n for n in ('placement.json','measurements.csv','replacement.csv')]
catalog={n:h for h,n in (line.split('  ',1) for line in (src/'SHA256SUMS').read_text().splitlines())}
for name in ['placement.json','materials.json','trace.json','poses.json','evidence.md',
             lot['glb'],lot['collision'],lot['blend'],*(p+'.jpg' for p in poses)]:
    assert sha(src/name)==catalog[name],name
original={k:pins[k] for k in ('blend','collision')}
if overlay:
    assert (overlay/'placement.json').read_bytes()==(src/'placement.json').read_bytes()
    pins.update({k:sha(overlay/lot[k]) for k in original})
report=dict(original=original,base='308c627be6149702612258d82ec5e3fb83acad2b',id=lot['id'],units='m, Unity XYZ',
            origin=origin,yaw=0,replace=[],previous=manifest['house_ids'],pins={'Q14':pins},
            sha256={p.relative_to(root).as_posix():sha(p) for p in inputs},
            model16_catalog_sha256=sha(src/'SHA256SUMS'))

# Use the parcel baker in memory. Neither source nor checkout receives a cache.
buffers={}
geo.save=lambda path,data:buffers.__setitem__(path.name,data)
geo.sha=lambda p:hashlib.sha256(buffers[p.name]).hexdigest() if p.name in buffers else sha(p)
spec=read(src/'materials.json')
def bake(key,previous=False):
    solid=key=='collision'
    path=(overlay if overlay and solid and not previous else src)/lot[key]
    mesh=geo.bake(path,path.stem,'collision' if solid else 'building')
    assert mesh['source']==(original if previous else pins)[key] and not (mesh['opposed'] or mesh['degenerate'])
    blob=buffers[mesh['file']]
    magic,n,k,m=struct.unpack_from('<4sIII',blob)
    assert (magic,n,k,m)==(b'TVD1',mesh['vertices'],mesh['triangles']*3,len(mesh['materials']))
    v=np.frombuffer(blob,geo.LAYOUT,n,16)
    ids=np.frombuffer(blob,'<u4',offset=16+36*n).reshape(-1,3)
    assert ids.size==k==sum(b['indices'] for b in mesh['materials']) and ids.max()<n
    assert np.isfinite(v['uv']).all() and np.all(v['color']==255)
    gl=geo.GLB(path)
    names=[]
    first=0
    chunks={}
    volumes=[]
    for nodeidx in gl.j['scenes'][gl.j.get('scene',0)]['nodes']:
        node=gl.j['nodes'][nodeidx]
        assert not node.get('children') and np.array_equal(geo.pose(node),np.eye(4))
        vol=0.
        for pr in gl.j['meshes'][node['mesh']]['primitives']:
            ix=gl.array(pr['indices']).reshape(-1,3).astype(int)+first
            first+=len(gl.array(pr['attributes']['POSITION']))
            a,b,c=v['pos'][ix].astype(float).transpose(1,0,2)
            vol+=np.sum(np.cross(a,b)*c)/6
            name='Collision' if solid else gl.j['materials'][pr['material']]['name']
            chunks.setdefault(name,[]).append((node['name'].replace(' \u2022 ',' '),ix))
        volumes.append(float(vol))
    assert min(volumes)>0 and first==n
    cursor=0
    for mat in mesh['materials']:
        name=mat['name']
        assert not mat['both'] and not mat['cutoff'] and not mat['leaf']
        if not solid:
            token=name.removeprefix('81 ')
            assert np.allclose([mat['rough'],mat['metallic']],[spec[token]['roughness'],spec[token]['metallic']])
            for field,suffix in (('albedo',''),('normal','_n')):
                raw=buffers[mat[field]]
                assert hashlib.sha256(raw).hexdigest()==sha(src/'maps'/(token+suffix+'.png'))
                assert Image.open(io.BytesIO(raw)).size==(512,512)
        for label,ix in chunks[name]:
            assert np.array_equal(ids[cursor:cursor+len(ix)],ix)
            names.extend([label]*len(ix))
            cursor+=len(ix)
    assert cursor==len(ids)
    local=v['pos'][ids].astype(float)
    a,b,c=local.transpose(1,0,2)
    cross=np.cross(b-a,c-a)
    normal=cross/np.linalg.norm(cross,axis=1)[:,None]
    cosine=np.einsum('ij,ikj->ik',normal,v['norm'][ids])
    assert cosine.min()>0
    world=local+origin
    low,high=world.min((0,1)),world.max((0,1))
    for i,col in ((0,'x'),(2,'z')):
        assert manifest['bounds']['min_'+col]<=low[i]<high[i]<manifest['bounds']['max_'+col]
    report['old_solid' if previous else key]=dict(triangles=len(ids),vertices=n,nodes=len(volumes),batches=m,tvd1_sha256=mesh['sha256'],
                     bounds=[low,high],minimum_corner_dot=cosine.min(),min_node_signed_m3=min(volumes),
                     opposed=mesh['opposed'],degenerate=mesh['degenerate'],pngs=len(gl.j.get('images',[])))
    return world,np.array(names)

visual,visnames=bake('glb')
if overlay:
    old,oldnames=bake('collision',True)
    assert len(old)==368
solid,solnames=bake('collision')
assert len(visual)==81804 and (len(solid)==644 if overlay else len(solid)==368) and len(spec)==20
assert len([k for k in buffers if k not in (lot['id']+'.bytes',lot['id']+'-solid.bytes')])==40

def module(part):
    v,groups=load_part(QUARTERS/part['cache'])
    xyz=v[:,:3]+part['origin_world']
    return {name:xyz[ix] for name,_,ix in groups}

ground,neighbor=map(module,manifest['modules'])
walk=(np.array(district['walk_vertices'])+district['origin_world'])[np.array(district['walk_triangles']).reshape(-1,3)]
terrain=np.concatenate(list(ground.values()))
def plan(t):
    # Keep lines and points from vertical faces too.
    return sh.convex_hull(sh.multipoints(t[:,:,[0,2]]))

def gap(tree,hull,other):
    # Test the nearest triangles first, then every remaining possible closer pair.
    bound=tree.geometries[0].distance(other[0])
    lower=sh.distance(hull,other)
    seed=other[lower.argmin()]
    bound=min(bound,seed.distance(tree.geometries[tree.nearest(seed)]))
    candidates=other[lower<=bound+1e-8]
    near=tree.geometries[tree.nearest(candidates)]
    d=sh.distance(near,candidates)
    i=d.argmin()
    assert d[i]>0
    return dict(gap=d[i],closest_xz=list(sh.shortest_line(near[i],candidates[i]).coords))

regions={n:plan(ground[n]) for n in ('paving_asphalt','road_shoulder','sidewalk_grey','gravel_road','unpaved_estimate')}
regions['79_ground']=plan(np.concatenate([v for n,v in ground.items() if n.startswith('yard_79_')]))
regions['79_all']=plan(np.concatenate(list(neighbor.values())))
regions['79_solids']=plan(np.concatenate([neighbor['paint_q14_'+n] for n in ('Plinth','Siding','GateFrame','Panel','Paling','Blue')]))
regions['79_stripe']=plan(neighbor['paint_q14_Stripe'])
regions['79_grey']=plan(neighbor['paint_q14_Grey'])
t=read(t14/'placement.json')
assert t['default_enabled']==[] and t['origin_world']==manifest['modules'][1]['origin_world']
rows=list(csv.DictReader((t14/'measurements.csv').read_text('utf-8-sig').splitlines()))
dates={}
for name,part in t['parts'].items():
    if part['role']=='plan only' or part['date']=='2024-09-20':
        points=[(float(a['world_X']),float(a['world_Z'])) for a in rows if a['id']==name]
        assert len(points)==part['vertices']
        shape=sh.Polygon(points)
        assert shape.is_valid
    else:
        lo,hi=np.array([part['min_local'],part['max_local']])+t['origin_world']
        shape=sh.box(lo[0],lo[2],hi[0],hi[2])
    dates.setdefault(part['date'],[]).append(shape)
for date,areas in dates.items():
    regions['T14_'+date]=np.array(areas)

def clearances(tris,regions):
    tree=sh.STRtree(plan(tris))
    hull=sh.convex_hull(sh.multipoints(tris[:,:,[0,2]].reshape(-1,2)))
    return {k:gap(tree,hull,v) for k,v in regions.items()}

for key,tris in [('glb',visual),('collision',solid)]:
    report[key]['clearance']=clearances(tris,regions)
report['aprons']={}
for label in sorted(set(n for n in visnames if n.startswith('Y02'))):
    ts=visual[visnames==label]
    report['aprons'][label]=dict(y_relative=[ts[:,:,1].min()-origin[1],ts[:,:,1].max()-origin[1]],
        **clearances(ts,{k:regions[k] for k in ('road_shoulder','paving_asphalt')}))

def level(ts,p):
    a,b,c=ts.transpose(1,0,2)
    e,f=b-a,c-a
    det=e[:,0]*f[:,2]-e[:,2]*f[:,0]
    d=p-a
    u=(d[:,0]*f[:,2]-d[:,2]*f[:,0])/det
    v=(d[:,2]*e[:,0]-d[:,0]*e[:,2])/det
    y=(a[:,1]+u*e[:,1]+v*f[:,1])[(u>=-1e-8)&(v>=-1e-8)&(u+v<=1+1e-8)]
    assert y.size and np.ptp(y)<.001
    return y.mean()

def range_under_site(ts):
    # Flatness on every triangle touching the complete model envelope bounds every contact.
    site=sh.box(*sh.total_bounds(plan(visual)))
    polys=plan(ts)
    keep=sh.intersects(polys,site)
    assert site.difference(sh.union_all(polys[keep])).area<1e-6
    y=ts[keep,:,1]
    return [float(y.min()),float(y.max())]

report['grade']={k:range_under_site(ts) for k,ts in [('walk',walk),('render',terrain)]}
for values in report['grade'].values():
    assert np.max(np.abs(np.array(values)-origin[1]))<.001
report['camera']=dict(eye=eye,target=target,walk_y=level(walk,eye),terrain_y=level(terrain,eye),
                      above_walk=eye[1]-level(walk,eye),verticalFov=pins['verticalFov'],correction=None)
assert abs(report['camera']['above_walk']-1.72)<.001

def world(u,v,h):
    x,z=trace['anchor']+np.array([u,v])@trace['R']
    return np.array([x,origin[1]+h,z])

def first_hit(ts,names,start,end):
    delta=end-start
    length=np.linalg.norm(delta)
    direction=delta/length
    a,b,c=ts.transpose(1,0,2)
    e,f=b-a,c-a
    h=np.cross(direction,f)
    dot=lambda x,y:np.einsum('ij,ij->i',x,y)
    det=dot(e,h)
    inv=np.divide(1.,det,out=np.zeros_like(det),where=det>1e-12)
    s=start-a
    u=dot(s,h)*inv
    q=np.cross(s,e)
    v=(q@direction)*inv
    d=dot(f,q)*inv
    hits=np.flatnonzero((det>1e-12)&(u>=-1e-9)&(v>=-1e-9)&(u+v<=1+1e-9)&(d>=0)&(d<=length))
    if hits.size:
        i=hits[np.argmin(d[hits])]
        normal=np.cross(e[i],f[i])
        return dict(node=names[i],distance=d[i],xyz=start+direction*d[i],normal=normal/np.linalg.norm(normal))

def cast(start,end):
    return dict(start=start,end=end,visual=first_hit(visual,visnames,start,end),
                solid=first_hit(solid,solnames,start,end))

rays=report['probes']={}
for key,u,end,h in [('pier',2.149,-2,1.01),('fence',3,-2,1.01),('gate',13.04,1,1.01),
                    ('door',10.88,.5,1.01),('wall',9.49,.5,1.01),('west_clear',-6.1,3,1.01),
                    ('transom',10.88,.5,2.55),('gate_header',13.04,1,2.59)]:
    rays[key]=cast(world(u,-11,h),world(u,end,h))
for key,u,v,h in [('pad',10.88,-.44,.44),('threshold',10.88,-.168,.44),('east_apron',10.88,-6,.44),
                  ('west_strip',-5.87,-6,.44),('roof_front',2.2,4.3,10),('roof_back',7.8,11,10),
                  ('dormer',6.69,1.55,10),('west_roof',-3.1,5.9,10),('canopy',14.5,2,10),
                  ('shed',-6.7,14.8,10),('shed2_low',-3.5,10.58,10),('shed2_high',-3.5,16.07,10),('garden',0,30,2)]:
    rays[key]=cast(world(u,v,h),world(u,v,-.3))
rays['meter']=cast(world(8.9,-5,1.72),world(8.9,.5,1.72))
rays['over_door']=cast(world(10.88,-.12,10),world(10.88,-.12,-.1))
rays['roof_origin']=cast(origin+[0,35,0],origin)
rays['camera_axis']=cast(eye,eye+1.2*(target-eye))
for key,ray in rays.items():
    assert bool(ray['visual'])==(key!='west_clear'),key
    assert bool(ray['solid'])==(key not in ('west_clear','east_apron','west_strip','garden')),key
for key,h in [('pad',.063),('threshold',.146)]:
    for mesh in ('visual','solid'):
        assert abs(rays[key][mesh]['xyz'][1]-origin[1]-h)<.001
assert rays['door']['visual']['node'].startswith('D01') and rays['door']['solid']['node']=='C01 closed entrance'
assert abs(rays['door']['solid']['distance']-11.05)<.001
assert rays['roof_front']['solid']['node']=='C01 roof volume'
assert rays['roof_back']['solid']['node']=='C01 roof volume'
assert rays['gate']['solid']['node']=='C04 closed panel'
assert abs(rays['gate']['solid']['distance']-10.991)<.001
assert rays['camera_axis']['solid']['node']=='C01 main residence'
assert np.linalg.norm(rays['camera_axis']['visual']['xyz']-target)<.001
assert report['glb']['clearance']['road_shoulder']['gap']>.020
assert report['glb']['clearance']['79_all']['gap']>3
assert report['glb']['clearance']['T14_2024-09-20']['gap']>2
# Test the entire approach prism, including the lower bound above the two risers.
for ts in (visual,solid):
    uv=(ts[:,:,[0,2]]-trace['anchor'])@np.array(trace['R']).T
    lo,hi=ts[:,:,1].min(1)-origin[1],ts[:,:,1].max(1)-origin[1]
    mask=(lo<=1.72)&(hi>=.23)
    assert not sh.intersects(sh.box(10.59,-10,11.17,-.32),sh.convex_hull(sh.multipoints(uv[mask]))).any()
report['clear_approach']={'opposite_corners':[world(10.59,-10,.23),world(11.17,-.32,1.72)],
                          'inward_axis':world(0,1,0)-world(0,0,0),'width':.58,'length':9.68}
report['contacts_m']={key:{str(n):ts[names==n,:,1].min()-origin[1] for n in sorted(set(names))
                           if key=='solid' or ts[names==n,:,1].min()<=origin[1]+.001}
                      for key,ts,names in [('visual',visual,visnames),('solid',solid,solnames)]}
roof_keys=('roof_front','roof_back','dormer','west_roof','roof_origin','shed','canopy','shed2_low','shed2_high','over_door')
def roof_error(hits):
    return {k:hits[k]['distance']-rays[k]['visual']['distance'] for k in roof_keys}
report['roof_below_visual_m']=roof_error({k:rays[k]['solid'] for k in roof_keys})
if overlay:
    reference={k:first_hit(old,oldnames,r['start'],r['end']) for k,r in rays.items()}
    report['old_solid']['roof_below_visual_m']=roof_error(reference)
    report['old_solid']['roof_hits']={k:reference[k] for k in roof_keys}
    assert report['old_solid']['roof_below_visual_m']['dormer']>2
    assert report['old_solid']['roof_below_visual_m']['west_roof']>1
    assert max(map(abs,report['roof_below_visual_m'].values()))<.03
    for key,prev in reference.items():
        now=rays[key]['solid']
        if key=='meter':
            assert now['node']=='C05 service cabinet' and prev['node']=='C01 main residence'
            assert abs(now['distance']-rays[key]['visual']['distance'])<.001
            report['old_solid']['meter']=prev
            continue
        if key in roof_keys:
            continue

        assert bool(now)==bool(prev) and (not now or (now['node']==prev['node'] and abs(now['distance']-prev['distance'])<1e-6)),key
    # These ten node meshes must survive without a geometry change.
    changed={'C01 roof volume','C03.1 rear shed','C03.2 rear shed'}
    assert set(oldnames)|{'C05 service cabinet'}==set(solnames) and len(set(solnames))==14
    for label in set(oldnames)-changed:
        assert np.array_equal(old[oldnames==label],solid[solnames==label]),label
print(json.dumps(report,default=lambda a:a.tolist(),sort_keys=True,allow_nan=False,separators=(',',':')))
