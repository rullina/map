"""Verify overlay provenance and trim only the owned submeshes."""
from common import *
from probe import load_part,write_part
import numpy as np
def north(folder):
    r=read(folder/'residual.json')
    d=folder/'overlay/Assets/StreamingAssets/quarters'
    tgt=STREAM/'Paired/Q06'
    selected=read(tgt/'sites.json')
    assert not r['ground_replacement'] and set(r['preview_ids'])=={s['id'] for s in selected['sites']}
    assert r['held_ids']==selected['held']
    for n,h in r['input_sha256'].items():
        if n.endswith('.bytes'):checked(QUARTERS/n,h)
    parts=[]
    for part in read(d/'q06_override.json')['modules']:
        n=part['cache']
        if n=='q06_ground.bytes':continue
        checked(d/n,r['overlay_sha256'][n])
        assert cache(d/n)==(part['vertices'],part['triangles'])
        save(tgt/n,(d/n).read_bytes())
        parts.append(part)
    assert {p['cache'] for p in parts}=={'q06_buildings.bytes','q06_optional.bytes','q06_details.bytes'}
    save(tgt/'parts.json',dict(parts=parts))
    save(DOC/'Q06/residual.json',r)
    print('Q06',len(selected['sites']),'replacements',len(parts),'filtered caches')
def trim(source,dest,remove):
    a,parts=load_part(source)
    n={x for x,_,_ in parts}
    assert set(remove)<n,(source,remove,n)
    reduced=[(x,r,i) for x,r,i in parts if x not in remove]
    idx=np.unique(np.concatenate([i.ravel() for _,_,i in reduced]))
    index=np.full(len(a),-1,dtype=np.int32)
    index[idx]=np.arange(len(idx))
    write_part(dest,a[idx],[(x,r,index[i]) for x,r,i in reduced])
    v,output=load_part(dest)
    assert len(reduced)==len(output)
    for (n,r,i),(n2,r2,i2) in zip(reduced,output):
        assert n==n2 and r==r2 and np.array_equal(a[i],v[i2])
    return cache(dest)
def garden(team):
    d=team/'G08'
    r=read(d/'replacement.json')
    mods=read(d/'modules.json')
    m=read(QUARTERS/'q08_override.json')
    # The later Q08 boundary paint change has the same native ground and lot origin.
    for n,h in r['pins'].items():
        checked(team/'Q08'/n,h)
    for f,removed in r['remove_material_groups'].items():
        src=checked(team/'Q08'/f,r['pins'][f])
        m0=next(a for a in m['modules'] if a['cache']==f)
        m0['vertices'],m0['triangles']=trim(src,QUARTERS/f,removed)
    spec=mods['A24']
    original=d/spec['cache'];name='q08_garden.bytes'
    assert cache(original)==(spec['vertices'],spec['triangles'])
    save(QUARTERS/name,original.read_bytes())
    m['modules']=[p for p in m['modules'] if p['cache']!=name]
    m['modules'].append(dict(cache=name,file='q08_garden.obj',static=True,vertices=spec['vertices'],
                         triangles=spec['triangles'],origin_world=spec['origin_world']))
    save(QUARTERS/'q08_override.json',m)
    for n in ['replacement.json','modules.json','handoff.md','evidence.md','measurements.json','remove_ids.json','controls.csv']:
        save(DOC/'G08'/n,(d/n).read_bytes())
    print('G08 single A24 garden, verified retained triangles')
if __name__=='__main__':
    import sys
    north(Path(sys.argv[1]));garden(Path(sys.argv[2]))
