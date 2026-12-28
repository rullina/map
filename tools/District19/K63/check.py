"""K63 pinned-input replay, both District15 bakes, garden patches, walk and gate rays."""
import hashlib
import json
import os
from pathlib import Path
import sys

for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[key] = '1'
import numpy as np
import shapely as sh
import mesh

def read(p):
    return json.loads(p.read_bytes())

def match(p, digest):
    assert hashlib.sha256(p.read_bytes()).hexdigest() == digest, p

def replay(base, pack, findings):
    if not __debug__:
        raise RuntimeError('Assertions required')
    data = read(findings)
    d, pair = data['district'], data['paired']
    md = base/'Assets/Q03Pairs/Models'
    for k, digest in d['sha256'].items():
        match((pack.parent if k.startswith(('K63/', 'K65/')) else base)/k, digest)
    for k, digest in pair['sha256'].items():
        match(md/k, digest)
    prefab = base/'Assets/Q03Pairs/Resources/Q03/Q03-274846219.prefab'
    match(prefab, pair['prefab_sha256'])
    assert prefab.read_bytes().count(b'BoxCollider:') == 59
    assert mesh.check(base, pack) == data['mesh']
    obj, = read(pack/'placement.json')['objects']
    assert obj['replace'] == ['274846219'] and obj['world_xyz'] == d['origin_xyz']
    sys.path.insert(0,str(base/'tools/District15'))
    from geometry import GLB
    for key in ('glb','collision'):
        model = GLB(pack/obj[key])
        parts = [v['pos'][i]+obj['world_xyz'] for _,v,i in model.meshes(collision_only=True)]
        if key == 'glb':
            assert model.j['nodes'][model.j['scenes'][0]['nodes'][0]]['name'].startswith('Y01 ')
            yard = sh.union_all(sh.polygons(parts[0][:,:,::2]))
        else:
            solid = sh.union_all(sh.polygons(np.vstack(parts)[:,:,::2]))
        a,b,c = np.vstack(parts).transpose(1,0,2)
        u,v = b-a,c-a
        for ray in data['gate']:
            p = np.cross(ray['direction'],v)
            det = (u*p).sum(1)
            q = ray['origin']-a
            n = np.cross(q,u)
            with np.errstate(divide='ignore', invalid='ignore'):
                x,y,t = (p*q).sum(1)/det, (n@ray['direction'])/det, (n*v).sum(1)/det
                mask = (abs(det)>1e-12)&(x>=0)&(y>=0)&(x+y<=1)&(t>0)
            assert abs(t[mask].min()-ray[key+'_first_hit_m']) < 1e-7
    for f in pair['sha256']:
        if f.endswith('garden2024.json'):
            site = read(md/f)
            tr = np.array(site['blenderToWorld'])[[0,2]]
            for patch in site['patches']:
                poly = sh.Polygon(np.array(patch['outline'])@tr[:,:2].T+tr[:,3])
                for name,g in [('Y01',yard),('solid',solid)]:
                    area = pair['patches'][patch['label']][name+'_m2']
                    assert abs(g.intersection(poly).area-area)<1e-7
    osm = read(base/'tools/Q03/osm.json')['objects']
    old, = [r for r in osm if r['id']==274846219]
    assert abs(solid.distance(sh.Polygon(old['points']))-d['former_house_to_solid_m'])<1e-7
    floor = read(base/'Assets/StreamingAssets/quarters/district.json')
    points = np.array(floor['walk_vertices']) + floor['origin_world']
    a,b,c = points[np.array(floor['walk_triangles']).reshape(-1,3)].transpose(1,0,2)
    inv = np.linalg.inv(np.stack([(b-a)[:,::2],(c-a)[:,::2]],1))
    for pose in d['cameras'].values():
        eye = np.array(pose['eye'])
        uv = np.einsum('ij,ijk->ik',(eye-a)[:,::2],inv)
        inside = (uv.min(1)>=-1e-7)&(uv.sum(1)<=1.0000001)
        h = (a[:,1]+uv[:,0]*(b-a)[:,1]+uv[:,1]*(c-a)[:,1])[inside]
        assert len(h) and max(abs(h-pose['walk_y']))<1e-6 and max(abs(eye[1]-h-1.72))<.001
    print('PASS K63 input pins, importer, gate rays, garden areas, footprint and walk eyes')

if __name__ == '__main__':
    _,base,pack,flag,findings = sys.argv
    assert flag=='--check'
    replay(Path(base),Path(pack),Path(findings))