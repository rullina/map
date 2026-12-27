"""Stage the nine-cell baseline and the artists' two prefab catalogs without changing source exports."""
from common import *
import argparse
def baseline(survey,ground):
    for p in sorted((survey/'Scripts').glob('Tavda*.cs')):
        save(ASSETS/'Scripts/Tavda'/p.name,p.read_bytes())
    for p in (survey/'quarters').glob('*'):
        if p.is_file():save(QUARTERS/p.name,p.read_bytes())
    src=survey/'Kirova'
    dest=STREAM/'Kirova'
    newer=ground/'274846205'
    rec=ROOT/'docs/Q02/row-inputs.json'
    reg=read(rec)
    qa=read(newer/'qa.json')
    checked(newer/'property.q2p','f8304aa5c85a37f441fe41bbfa792f2b5b2e55f74657eb72434ea6314b5615db')
    import hashlib
    with zipfile.ZipFile(src/'row.bytes') as z:
        assert len(z.namelist())==len(reg['sites'])==18
        for k in z.namelist():
            expected=(qa if k=='274846205' else reg['sites'][k])['hashes']['property.q2p']
            assert hashlib.sha256(z.read(k)).hexdigest()==expected
    reg['sites']['274846205']={k:qa[k] for k in ['colliders','road_clearance_m','hashes']}
    reg['updates']={'274846205':'dfe29d119e32d3a8af574ef78b35a11a4d330f1c'}
    for p in [src/'sites.json',src/'row.bytes']:
        save(dest/p.name,p.read_bytes())
        reg['files'][p.name]=sha(p)
    save(rec,reg)
    for n in ('GROUND59.md','EVIDENCE.md'):
        save(DOC/'Kirova'/n,(ground.parents[1]/'docs/Q02/estates'/n).read_bytes())
def catalogs(pairs,north):
    files=[('Q03',checked(pairs,'47b4ebba1c7e7f8e9006bd3ce3fb895858194c24186aca22b771d5fce610913b'),'Assets/Q03Pairs'),
           ('Q06',checked(north,'c794d860d53632ccba5abf7cdeff2bc3cd0efcbffae552f9a9045a26e4511051'),'Unity/Assets/Q06Review')]
    for cell,f,root in files:
        with zipfile.ZipFile(f) as z:
            names=z.namelist()
            assert len(names)==len(set(names))
            # Preserve every artist GUID. Only active prefabs go under Resources.
            if cell=='Q03':
                spec=json.loads(z.read('Assets/Q03Pairs/replacement.json'))
                selected={s['prefab']:s for s in spec['entries']}
                held={h['way'] for h in spec['holds']}
                assert len(selected)==36 and len(held)==17
                for n in ['PAIRS.md','pending.csv','outdoor.csv','GARDENS_36.md','OBSERVATIONS.md']:
                    p='docs/Q03/properties/'+n
                    if p in names:save(DOC/cell/n,z.read(p))
            else:
                spec=json.loads(z.read('sites.json'))
                selected={s['unity_prefab']:s for s in spec['sites'] if s['way'] in spec['preview_ids'] and not s['held']}
                held=set(spec['held_ids'])
                assert len(selected)==19 and len(held)==6
                for n in ['README.md','sites.json','materials.json','doors.json','Sources/properties/SOURCES.md','Sources/yards/SOURCES.md']:
                    save(DOC/cell/n,z.read(n))
            active={s['way'] for s in selected.values()}
            ids=set(read(QUARTERS/(cell.lower()+'_override.json'))['house_ids'])
            assert not active&held and active|held==ids and len(active)==len(selected)
            out=ASSETS/('Q03Pairs' if cell=='Q03' else 'Q06Review')
            imports={}
            for n in names:
                if not n.startswith(root+'/') and n!=root+'.meta':continue
                file=n.removesuffix('.meta')
                if '..' in Path(n).parts or Path(file).suffix not in ('','.json','.png','.prefab','.fbx','.mat','.asset'):raise ValueError(n)
                p=out.parent/n.split('Assets/',1)[1]
                if cell=='Q06' and any('/Q06_'+str(i)+'/' in n or n.endswith('/Q06_'+str(i)+'.meta') for i in held):continue
                if n=='Assets/Q03Pairs/Prefabs.meta':
                    p=out/'Resources/Q03.meta'
                if file in selected:
                    p=out/'Resources'/cell/Path(n).name
                if cell=='Q06' and file.endswith('.asset') and p.parent.name.startswith('Q06_'):
                    # Match the embedded mesh name. Move the original GUID with its asset.
                    p=p.with_name(p.parent.name+'_'+p.name)
                imports[p]=n
            for p,n in imports.items():
                p.parent.mkdir(parents=True,exist_ok=True)
                if not p.exists() or p.read_bytes()!=z.read(n):p.write_bytes(z.read(n))
            metadata(out/'Resources'/cell)
            sites=[]
            for n,s in selected.items():
                at=s.get('unityPosition',s.get('origin_world'))
                yaw=s['unityEuler'][1] if cell=='Q03' else 0
                label=s.get('label',s.get('address'))
                sites.append(dict(id=s['way'],resource=cell+'/'+Path(n).stem,position=at,yaw=yaw,label=label))
            base=STREAM/'Paired'/cell
            save(base/'sites.json',dict(cell=cell,sites=sites,held=sorted(held)))
            if cell=='Q03':
                sources={m['cache']:m for m in read(QUARTERS/'q03_override.json')['modules']}
                for m in spec['modules']:checked(QUARTERS/m['cache'],m['sha256'])
                parts=[]
                for m in json.loads(z.read('Residual/residuals.json')):
                    p=base/m['cache'];save(p,z.read('Residual/'+p.name))
                    checked(p,m['sha256'])
                    n,t=cache(p);assert t==m['triangles']
                    parts.append(dict(cache=p.name,origin_world=sources[p.name]['origin_world'],vertices=n,triangles=t))
                save(base/'parts.json',dict(parts=parts))
            print(cell,len(sites),'sites',len(held),'holds',len(imports),'assets incl. metadata')
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--survey',type=Path)
    ap.add_argument('--ground',type=Path)
    ap.add_argument('--pairs',type=Path)
    ap.add_argument('--north',type=Path)
    arg=ap.parse_args()
    if arg.survey:baseline(arg.survey,arg.ground)
    if arg.pairs:catalogs(arg.pairs,arg.north)
