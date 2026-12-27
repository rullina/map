"""Check and optionally stage only 60A against a read-only District 18 checkout."""
from pathlib import Path
from collections import Counter
import argparse, csv, hashlib, json, re, struct, sys, tempfile
import numpy as np
import shapely as sh
from PIL import Image

if not __debug__:
    sys.exit("Run without -O")
cli = argparse.ArgumentParser(description=__doc__)
cli.add_argument('repo', type=Path)
cli.add_argument('pack', type=Path)
cli.add_argument('--stage', type=Path, help='empty external directory for TVD1 and one parcel')
args = cli.parse_args()
base, pack = args.repo.resolve(), args.pack.resolve()
sys.path.insert(0, str(base/'tools/District15'))
import geometry as g
from common import read, sha, QUARTERS, STREAM, ROOT
from probe import load_part

if args.stage:
    out = args.stage.resolve()
    assert not any(out.is_relative_to(r) for r in (base, pack))
    out.mkdir(parents=True, exist_ok=True)
    assert not any(out.iterdir()), 'Use an empty staging folder'
else:
    temp = tempfile.TemporaryDirectory(dir=Path.cwd())
    out = Path(temp.name)
assert ROOT == base
g.TARGET = out
pair, docs = STREAM/'Paired/Q06', base/'docs/District15/Q06'
fid = 129704237
key = 'Q06-129704237'
source = pack/'placement.json'
assert sha(source) == '49990d7b4c7ba0af154310d6c76f54fef66391d6bdc7f54cd62bb36bf25ff1a3'
assert sha(source) in (pack/'READY.txt').read_text()
record = read(source)
item, = [x for x in record['objects'] if x['id']==key]
assert record['cell']=='Q06' and item['feature']==str(fid) and item['replace']==[str(fid)]
assert item['status']=='review' and item['epoch']=='2026-07' and item['yaw']==0
assert [(i['feature'],i['status']) for i in record['objects'] if i!=item] == [('274846137','hold')]
origin = np.array(item['world_xyz'])
manifest = read(QUARTERS/'q06_override.json')
sites = read(pair/'sites.json')
current = {i['id']:i for i in sites['sites']}
assert len(current)==len(sites['sites'])==19 and 274846137 in current
assert sorted([*current,*sites['held']])==sorted(manifest['house_ids'])
assert item['world_xyz']==current[fid]['position']==[-1274.675,29.952748358192995,-653.49]
old, = [i for i in read(docs/'sites.json')['sites'] if i['way']==fid]
assert old['placement']['metres_per_unit']==1 and old['origin_world']==item['world_xyz']
plan = np.array(old['placement']['wall_plan_world'])[:-1]
assert np.allclose(plan.mean(0),origin[[0,2]],rtol=0,atol=1e-9)
c,s = (plan[1]-plan[0])/np.linalg.norm(plan[1]-plan[0])
east,north,up = np.array([c,0,s]),np.array([s,0,-c]),np.array([0.,1.,0.])
def world(x,y,z=0):
    return origin+x*east+y*north+z*up

def digest(files):
    return hashlib.sha256(''.join(sha(f) for f in sorted(files)).encode()).hexdigest()

pins = [source, pack/'READY.txt', pack/'materials.json', pack/'A60-views.json', pack/'architecture.py',
        pack/'evidence.md', pack/'checks.json', *[pack/item[k] for k in ['blend','glb','collision']],
        pair/'sites.json', pair/'parts.json', docs/'sites.json', docs/'probes.csv', docs/'residual.json',
        QUARTERS/'district.json', QUARTERS/'q06_override.json', STREAM/'Details/index.json',
        *[base/'tools/District15'/f for f in ['geometry.py','probe.py','common.py']]]
views = read(pack/'A60-views.json')
assert views[0]['eye']==item['front_eye'] and views[0]['target']==item['target']
result = dict(id=key,base='308c627be6149702612258d82ec5e3fb83acad2b',placement=item,
              held_excluded=274846137,units='world XYZ metres, +Z south, yaw 0, scale 1')
parcel = {k:item[k] for k in ['id','address','epoch','world_xyz','front_eye','target']}
parcel.update(cell='Q06',replaces=fid,verticalFov=views[0]['vfov'])
ref = read(pack/'checks.json')['objects'][str(fid)]
assert sha(pack/item['blend'])==ref['blend_sha256']
mats = read(pack/'materials.json')
maps = set()
def bake(kind):
    solid = kind=='collision'
    src = pack/item[kind]
    info = g.bake(src,key+('-solid' if solid else ''),'collision' if solid else 'building')
    assert info['source']==ref['collision' if solid else 'visual']['sha256']
    assert info['opposed']==info['degenerate']==0
    data = (out/info['file']).read_bytes()
    magic,n,ni,nm = struct.unpack_from('<4sIII',data)
    assert (magic,n,ni,nm)==(b'TVD1',info['vertices'],3*info['triangles'],len(info['materials']))
    assert len(data)==16+36*n+4*ni and sum(m['indices'] for m in info['materials'])==ni
    v = np.frombuffer(data,g.LAYOUT,n,16)
    ids = np.frombuffer(data,'<u4',ni,16+36*n).reshape(-1,3)
    assert ids.max()<n and np.isfinite(v['uv']).all() and np.all(v['color']==255)
    t = v['pos'][ids].astype(float)
    a,b,d = t.transpose(1,0,2)
    normals = g.unit(np.cross(b-a,d-a))
    dot = (normals[:,None,:]*v['norm'][ids]).sum(2).min()
    assert dot>.99999
    uv = v['uv'][ids].astype(float)
    u,w = uv[:,1]-uv[:,0],uv[:,2]-uv[:,0]
    assert np.all(abs(u[:,0]*w[:,1]-u[:,1]*w[:,0])>0)
    if solid:
        assert nm==1 and info['materials'][0]['name']=='Collision'
    else:
        for m in info['materials']:
            name = m['name'].removeprefix('Q06.')
            spec = mats[name]
            assert abs(m['rough']-spec['roughness'])<1e-6 and abs(m['metallic']-spec['metallic'])<1e-6
            assert m['both']==spec['mask'] and m['cutoff']==(.419 if spec['mask'] else 0)
            m['leaf'] = spec['mask']
            for slot,suffix in [('albedo',''),('normal','_n')]:
                f,original = out/'Textures'/m[slot],pack/'maps'/(name+suffix+'.png')
                assert sha(f)[:24]+'.bytes'==m[slot]
                with Image.open(f) as im, Image.open(original) as artist:
                    pixels = np.asarray(im.convert('RGBA'))
                    assert np.array_equal(pixels,np.asarray(artist.convert('RGBA')))
                    if slot=='albedo' and m['leaf']:
                        assert pixels[:,:,3].min()<255*m['cutoff']<pixels[:,:,3].max()
                maps.add(original)
        result['leaf_masks'] = sorted(m['name'] for m in info['materials'] if m['leaf'])
        assert len(maps)==72 and len(result['leaf_masks'])==6
    xyz = t+origin
    lo,hi = xyz.min((0,1)),xyz.max((0,1))
    for ax,k in [(0,'x'),(2,'z')]:
        assert manifest['bounds']['min_'+k]<=lo[ax]<=hi[ax]<manifest['bounds']['max_'+k]
    result[kind] = dict(vertices=n,triangles=ni//3,materials=nm,baked_sha256=info['sha256'],
                        min_dot=dot,opposed=0,degenerate=0,world_bounds=[lo,hi])
    parcel[kind] = info
    return xyz

visual,solid = bake('glb'),bake('collision')
result['map_files'] = len(maps)
result['maps_digest'] = digest(maps)
assert (len(visual),len(solid))==(128716,256)

def hit(t,start,ray,limit,front=True):
    """Nearest triangle. Ignore back faces unless testing a two-sided obstruction."""
    a,b,d = t.transpose(1,0,2)
    u,w,p = b-a,d-a,start-a
    v = np.cross(ray,w)
    det = (u*v).sum(1)
    ok = det>1e-12 if front else abs(det)>1e-12
    inv = 1/np.where(ok,det,1)
    q = np.cross(p,u)
    x,y = (p*v).sum(1)*inv,(q@ray)*inv
    dist = (q*w).sum(1)*inv
    keep = ok&(x>=-1e-8)&(y>=-1e-8)&(x+y<=1+1e-8)&(dist>=0)&(dist<=limit)
    return float(dist[keep].min()) if keep.any() else None

def hulls(t):
    return sh.convex_hull(sh.multipoints(t[:,:,[0,2]]))

def crop(t,lo,hi):
    return t[((t.max(1)>=lo)&(t.min(1)<=hi)).all(1)]

def module(folder,part):
    f = folder/part['cache']
    pins.append(f)
    v,groups = load_part(f)
    assert len(v)==part['vertices'] and sum(len(i) for _,_,i in groups)==part['triangles']
    assert part['origin_world']==[-1219,28,-656]
    return {name:v[idx,:3]+part['origin_world'] for name,_,idx in groups}

ground = module(QUARTERS,manifest['modules'][0])
district = read(QUARTERS/'district.json')
walk = (np.array(district['walk_vertices'])+district['origin_world'])[np.reshape(district['walk_triangles'],(-1,3))]
walk = crop(walk,[-1369,0,-806],[-1069,80,-506])
surface = np.concatenate(list(ground.values()))
def grade(xz,t=walk):
    x,z = xz
    near = crop(t,[x-1e-7,0,z-1e-7],[x+1e-7,80,z+1e-7])
    return 80-hit(near,[x,80,z],-up,80,False)

camera = np.array(item['front_eye'])
levels = []
for view in views:
    if view['file'] in ('A60_overhead.png','A60_garden.png'):
        continue
    eye = np.array(view['eye'])
    y = grade(eye[[0,2]])
    levels.append([view['file'],float(eye[1]-y)])
    assert abs(y-grade(eye[[0,2]],surface))<.001
assert len(levels)==8
result['eyes_above_walk_m'] = levels
result['proposed_front_eye'] = None if abs(levels[0][1]-1.72)<.001 else camera+(1.72-levels[0][1])*up
result['wall_corners'] = [[x,grade([x,z]),z] for x,z in plan]
result['solids'] = {}
glb = g.GLB(pack/item['collision'])
assert glb.j['scenes'][0]['nodes']==list(range(12))
start = 0
for node in glb.j['nodes']:
    primitive, = glb.j['meshes'][node['mesh']]['primitives']
    count = len(glb.array(primitive['indices']))//3
    t = solid[start:start+count]-origin
    if node['name'].endswith('/A unverified north landing'):
        landing = slice(start,start+count)
    start += count
    edges = Counter((tuple(face[i]),tuple(face[(i+1)%3])) for face in t for i in range(3))
    assert all(edges[b,a]==n for (a,b),n in edges.items())
    volume = (t[:,0]*np.cross(t[:,1],t[:,2])).sum()/6
    name = node['name'].split('/')[-1]
    low = min(y-grade([x,z]) for x,y,z in np.unique(t.reshape(-1,3),axis=0)+origin)
    assert volume>0 and (low<0 or name=='A hipped roof')
    result['solids'][name] = dict(signed_m3=volume,min_y_minus_walk=low)
assert start==256

from paired import verify_layers
from access import verify_access

legacy_solid,context = verify_layers(base,pair,docs,current,fid,old,pins,visual,solid,manifest,result,
                                     crop,module,hit,hulls,ground)
verify_access(visual,solid,legacy_solid,context,result,item,camera,landing,
              east,north,up,world,grade,hulls,hit)
result['input_sha256'] = {('Model16/Q06/'+f.relative_to(pack).as_posix() if f.is_relative_to(pack)
                           else f.relative_to(base).as_posix()):sha(f) for f in pins}
result['preview_sha256'] = {f.name:sha(f) for f in sorted((pack/'views').glob('A60_*.png'))}
if args.stage:
    (out/'parcel.json').write_text(json.dumps(parcel,indent=1)+'\n',encoding='utf-8')
print(json.dumps(result,default=lambda a:a.tolist(),allow_nan=False,sort_keys=True,separators=(',',':')))
