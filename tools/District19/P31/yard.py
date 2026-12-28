"""Optional P31 yard selectors for 308c627. Return compact Q01M parts in memory."""
import sys, json, hashlib
from pathlib import Path
import numpy as np
from proxy.building import Buffer, require, digest, checked, PROBE, module

STATIC='q01_static_details.bytes'
BASE='q01_vegetation.bytes'
VARIANTS={BASE:'off','plants-strip.bytes':'strip','plants-gate.bytes':'gate'}
LINES={250,303,314,316,378,379}

def select(root,pack,key):
    root,pack=Path(root),Path(pack)
    require(key in (STATIC,*VARIANTS),'Wrong source')
    def pin(path,h):
        raw=path.read_bytes()
        require(digest(raw)==h or (path.suffix!='.bytes' and digest(raw.replace(b'\r\n',b'\n'))==h),path.name)
        return raw
    def load(path):
        return json.loads(path.read_bytes())
    probe=module(root/PROBE,checked(PROBE,(root/PROBE).read_bytes()))
    source=pack/'suppression.json'
    old=json.loads(pin(source,'2ed86021281404c4b4a4031330a76574b798f2052190395b2ac621c48ea0e48a'))
    block=old['selection'][key]
    sa=root/'Assets/StreamingAssets'
    q=sa/'quarters'
    manifest=json.loads(pin(q/'q01_override.json','a14722b5acf443df0b8a00ebd534e3036b33cce5905e39e8a20c6bb858257043'))
    for name in ('TavdaWorldBootstrap','TavdaQuarterMesh'):
        fn='Assets/Scripts/Tavda/'+name+'.cs'
        checked(fn,(root/fn).read_bytes())
    t=STATIC if key==STATIC else BASE
    target='Q01/'+Path(t).stem
    spec,=[m for m in manifest['modules'] if m['cache']==t]
    origin=spec['origin_world']
    path=q/key
    if key not in (STATIC,BASE):
        path=sa/'Details'/key
        spec,=[x for x in load(path.parent/'index.json')['parts'] if x['file']==key]
        require((spec['mode'],spec['target'],spec['solid'],spec['origin'])==(VARIANTS[key],target,True,origin),'Variant changed')
    require(origin==block['origin_world'],'Changed origin')
    v,groups=probe.load_part(Buffer(pin(path,block['sha256'])))
    require(spec['vertices']==len(v) and spec['triangles']==sum(len(i) for _,_,i in groups),'Changed counts')
    indices={k:i for k,_,i in groups}
    keep={m:np.ones(len(i),bool) for m,i in indices.items()}
    lines=(root/'tools/Q01/plants.csv').read_text(encoding='utf-8-sig').splitlines()
    removed=[]
    for r in block['ranges']:
        m,a,b,n=r['material'],r['first'],r['stop'],int(r['id'])
        require(0<=a<b<=len(indices[m]) and b-a==r['count'] and keep[m][a:b].all(),'Overlapping or truncated run')
        xyz=v[indices[m][a:b],:3]+origin
        h=digest(xyz.astype('<f8').tobytes())
        require(h==r['xyz_f64_sha256'],'Wrong triangle stream')
        if key==STATIC:
            require(n==93323567 and [a,b]=={'fence_grey':[600,618],'fence_steel':[1032,1056],
                    'metal_fence_dark':[5476,5546]}[m],'Outside frontage')
        else:
            require(n in LINES and lines[n-1]==old['plants']['candidates'][str(n)]['csv'],'Wrong plant')
            kind,x,z,_,radius=lines[n-1].split(',')
            d=np.linalg.norm(xyz[:,:,[0,2]]-[float(x),float(z)],axis=2)
            require(d.max()<float(radius)*1.42 and
                    (abs(d-.07*float(radius)).max()<.0015 if m=='bark_trunk' else d.min()<.0012),'Wrong stem')
        keep[m][a:b]=False
        removed.append([n,m,a,b,h])
    # Only the three selected fence materials and bark_trunk are solid here.
    count=sum(b-a for _,_,a,b,_ in removed)
    solid=sum(b-a for _,m,a,b,_ in removed if m=='bark_trunk' or key==STATIC)
    require((count,solid)==((112,112) if key==STATIC else (271,19)),'Wrong counts')
    if key==STATIC:
        require(keep['metal_fence_dark'][5466:5476].all() and keep['metal_fence_dark'][5546:5556].all(),'Shared post')
    selected=[(k,c,i[keep[k]]) for k,c,i in groups]
    used=np.unique(np.vstack([i for _,_,i in selected]))
    out=Buffer()
    probe.write_part(out,v[used],[(k,c,np.searchsorted(used,i)) for k,c,i in selected])
    xyz,result=probe.load_part(out)
    for (k,c,i),(m,col,idx) in zip(selected,result,strict=True):
        require(k==m and c==col and v[i].tobytes()==xyz[idx].tobytes(),'Changed retained geometry')
    return xyz,result,dict(target=target,origin_world=origin,solid=True,sha256=block['sha256'],
        triangles_before=spec['triangles'],triangles_removed=count,collision_removed=solid,
        triangles_after=spec['triangles']-count,vertices_after=len(xyz),residual_sha256=digest(out.getvalue()),
        remove=removed)

if __name__=='__main__':
    root,pack=map(Path,sys.argv[1:3])
    reports={k:select(root,pack,k)[2] for k in (STATIC,*VARIANTS)}
    require(len({tuple((n,k,h) for n,k,a,b,h in reports[key]['remove']) for key in VARIANTS})==1,'Plant variants differ')
    print(json.dumps(dict(feature=274846129,columns=['id_or_csv_line','material','first','stop','world_xyz_f64le_sha256'],
        ranges='zero-based half-open per material in original buffer',sources=reports),separators=(',',':')))
