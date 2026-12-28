"""Verify the immutable paired layer, old site and adjacent prefabs."""
import csv
from prefab_mesh import prefab
import numpy as np
import shapely as sh
from common import QUARTERS, STREAM, read

def verify_layers(base,pair,docs,current,fid,old,pins,visual,solid,manifest,result,
                  crop,module,hit,hulls,ground):

    # Use the registered Q06 layer, never raw quarter fallbacks, in detailed mode.
    shared = {}
    for part in read(pair/'parts.json')['parts']:
        for name,t in module(pair,part).items():
            shared[part['cache']+'/'+name] = t
    assert len(shared)==24
    assert all('Q06' not in p['target'] for p in read(STREAM/'Details/index.json')['parts'])
    result['retained_triangles'] = {p:sum(len(t) for k,t in shared.items() if k.startswith(p))
                                     for p in sorted({k.split('/')[0] for k in shared})}
    fences = {k:v for k,v in shared.items() if 'fence' in k}
    result['fence_controls'] = {}
    for row in csv.DictReader((docs/'probes.csv').open()):
        if row['case'] not in ('P002','P058','P059'):
            continue
        pt = np.array([float(row[k]) for k in ('x','y','z')])
        ray = np.array([float(row[k]) for k in ('dx','dy','dz')])
        length = float(row['length'])
        contacts = {k:hit(t,pt,ray,length) for k,t in fences.items()}
        assert hit(solid,pt,ray,length,False) is None
        expected = float(row['metres'])
        if expected<0:
            assert not any(contacts.values())
        else:
            assert abs(contacts['q06_details.bytes/q6_fence']-expected)<1e-5
        result['fence_controls'][row['case']] = dict(start=pt,ray=ray,length=length,hits=contacts)
    assert len(result['fence_controls'])==3

    proxy = prefab(current[fid],base,fid,pins)
    assert {k.replace('_','/'):len(v) for k,v in proxy.items()}==old['groups']
    result['proxy'] = dict(resource=current[fid]['resource'],groups={k:len(t) for k,t in proxy.items()},
                           disabled='Visual_Optional',replace_root_only=True)
    lo = np.minimum(visual.min((0,1)),solid.min((0,1)))
    hi = np.maximum(visual.max((0,1)),solid.max((0,1)))
    neighbors = []
    for site in read(docs/'sites.json')['sites']:
        i = site['way']
        if i==fid or i not in current:
            continue
        if np.any(np.array(site['world_min'])>hi+.25) or np.any(np.array(site['world_max'])<lo-.25):
            continue
        neighbors.append(i)
        for name,t in prefab(current[i],base,fid,pins).items():
            if 'Optional' not in name:
                shared[str(i)+'/'+name] = t
    result['neighbors_in_bounds'] = neighbors

    # Compare XZ triangle hulls (including vertical faces), then interval overlap in Y.
    def overlaps(target,other):
        near = crop(other,lo-.25,hi+.25)
        if not len(near):
            return 0,0
        limit = near.min((0,1)),near.max((0,1))
        t = target[((target.max(1)[:,[0,2]]>=limit[0][[0,2]])&
                    (target.min(1)[:,[0,2]]<=limit[1][[0,2]])).all(1)]
        if not len(t):
            return 0,0
        m,n = sh.STRtree(hulls(near)).query(hulls(t),predicate='intersects')
        x,y = t[m,:,1],near[n,:,1]
        return len(m),int(((x.max(1)>=y.min(1))&(x.min(1)<=y.max(1))).sum())

    result['overlaps'] = {}
    for kind,t in [('visual',visual),('solid',solid)]:
        checks = {k:overlaps(t,u) for k,u in shared.items()}
        result['overlaps'][kind] = {k:v for k,v in checks.items() if v[0]}
        assert not any(v[1] for v in checks.values()), checks
    legacy_solid = np.concatenate([u for k,u in proxy.items() if k.startswith('Solid')])
    result['stacked_solid_pairs'] = overlaps(solid,legacy_solid)
    assert result['stacked_solid_pairs'][1]>0

    roads = hulls(np.concatenate([v for k,v in ground.items() if k not in ('terrain_grass','road_shoulder')]))
    shoulder = hulls(ground['road_shoulder'])
    barrier = hulls(np.concatenate(list(fences.values())))
    result['plan_gap_m'] = {}
    for kind,t in [('visual',visual),('solid',solid)]:
        projected = hulls(t)
        tree = sh.STRtree(projected)
        result['plan_gap_m'][kind] = {k:float(tree.query_nearest(obj,return_distance=True,all_matches=False)[1].min())
                                     for k,obj in [('road_path_slab',roads),('shoulder',shoulder),('fences',barrier),
                                                   ('road_worn',hulls(shared['q06_details.bytes/road_worn']))]}
        assert result['plan_gap_m'][kind]['road_path_slab']>0

    # Adversarial control. Re-enabling the raw layers duplicates the building and trees.
    raw = {}
    for part in manifest['modules'][1:]:
        for name,t in module(QUARTERS,part).items():
            raw[part['cache']+'/'+name] = t
    worn = 'q06_details.bytes/road_worn'
    assert len(raw[worn])==237 and np.array_equal(shared[worn],raw[worn])
    result['road_worn_unchanged'] = len(raw[worn])
    result['raw_conflicts'] = {}
    for name,t in raw.items():
        counts = overlaps(visual,t)[1],overlaps(solid,t)[1]
        if any(counts):
            result['raw_conflicts'][name] = counts
    assert result['raw_conflicts']['q06_optional.bytes/q6_bark'][1]>0


    return legacy_solid, np.concatenate([t for name,t in shared.items()
                                         if '/Visual_' not in name and name!=worn])
