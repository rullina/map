"""Import Q04 native prefabs with only their referenced dependencies. Verify without the source."""
import argparse, csv, hashlib, json, re, sys, uuid
from pathlib import Path

BASE=Path(__file__).resolve().parents[1]
DEST=BASE/'Assets/TavdaEast'
STREAM=BASE/'Assets/StreamingAssets/East'
DOC=BASE/'docs/Q04'
RELEASE='1baf529842fa1433c356b2acd743d9425c987f14'
HOLD={274846204,274846277,274846192,274846170,274846148,128848219}
YARD={274846139,274846167,273447646}
URP={'933532a4fcc9baf4fa0491de14d08ed7','d0353a89b1f911e48b9e16bdc9f2e058'}

def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def meta(path):
    fn=Path(str(path)+'.meta')
    if fn.exists():return
    key=uuid.uuid5(uuid.NAMESPACE_URL,'tavda/'+path.relative_to(BASE).as_posix()).hex
    folder='folderAsset: yes\n' if path.is_dir() else ''
    fn.write_bytes(f'fileFormatVersion: 2\nguid: {key}\n{folder}DefaultImporter:\n  externalObjects: {{}}\n'.encode())

def write(p,data):
    p.parent.mkdir(exist_ok=True,parents=True)
    p.write_bytes(data)
    meta(p)

def calibrate(catalog):
    # Gamma shading multiplies encoded map values. The source gains target linear samples.
    from PIL import Image,ImageStat
    means={}
    for f in (DEST/'Maps').glob('*_color.jpg'):
        guid=re.search(r'^guid: ([a-f0-9]{32})',Path(str(f)+'.meta').read_text(),re.M)[1]
        with Image.open(f) as img:means[guid]=ImageStat.Stat(img.convert('RGB')).mean
    results=[]
    for folder in sorted(DEST.glob('Q04_*')):
        if not folder.is_dir():continue
        specs=json.loads((catalog/folder.name/'materials.json').read_bytes())
        for path in sorted(folder.glob('*.mat')):
            spec=specs[path.stem]
            target=list(bytes.fromhex(spec['tint']))
            text=path.read_text()
            slot=text.split('_BaseMap:')[1].split('m_Scale:')[0]
            key=re.search(r'guid: ([a-f0-9]{32})',slot)
            mean=means[key[1]] if key else [255.]*3
            if bool(key)!=bool(spec['asset']):raise ValueError(path)
            factors=[round(t/m,6) for t,m in zip(target,mean)]
            color='{r: %s, g: %s, b: %s, a: 1}'%tuple(factors)
            text,n=re.subn(r'(_BaseColor|_Color): \{[^}]+\}',lambda m:m[1]+': '+color,text)
            assert n==2,path
            path.write_bytes(text.encode())
            results.append([folder.name,path.stem,spec['tint'],*[round(v,5) for v in mean]])
    raw='site,material,tint,mean_r,mean_g,mean_b\n'+''.join(','.join(map(str,r))+'\n' for r in results)
    (DOC/'east-tints.csv').write_bytes(raw.encode())

def load(source,field,catalog):
    raw=field.read_text(encoding='utf-8-sig')
    rows=list(csv.DictReader(raw.splitlines()))
    assert len(rows)==62 and len({r['way'] for r in rows})==62
    held={int(r['way']) for r in rows if r['placement']=='hold'}
    assert held==HOLD and YARD=={int(r['way']) for r in rows if r['house_state']=='withheld'}
    sites=[dict(way=int(r['way']),x=float(r['x']),y=float(r['y']),z=float(r['z']),yaw=float(r['yaw']),
                yardOnly=r['house_state']=='withheld',beds=int(r['bed_candidates'])) for r in rows if r['placement']=='active']
    expected={f"Q04_{r['way']}" for r in sites}
    files=[p for p in source.rglob('*') if p.parent!=source and p.suffix in ('.asset','.mat','.prefab','.jpg','.png')]
    guids={re.search(r'^guid: ([a-f0-9]{32})',Path(str(p)+'.meta').read_text(),re.M)[1]:p for p in files}
    assert len(guids)==len(files)
    roots=[p for p in files if p.suffix=='.prefab']
    assert {p.stem for p in roots}==expected and len(roots)==56
    pending=list(roots)
    selected=set()
    while pending:
        p=pending.pop()
        if p in selected:continue
        selected.add(p)
        if p.suffix in ('.mat','.prefab'):
            refs=set(re.findall(r'guid: ([a-f0-9]{32})',p.read_text()))
            for key in refs-URP:pending.append(guids[key])
    for p in sorted(selected):
        rel=p.relative_to(source)
        target=DEST/'Resources/East'/p.name if p.suffix=='.prefab' else DEST/rel
        target.parent.mkdir(parents=True,exist_ok=True)
        for src,dst in [(p,target),(Path(str(p)+'.meta'),Path(str(target)+'.meta'))]:
            data=src.read_bytes()
            if src.suffix in ('.prefab','.mat','.meta'):
                data=b'\n'.join(s.rstrip() for s in data.splitlines())+b'\n'
            dst.write_bytes(data)
    for folder in [DEST]+[p for p in DEST.rglob('*') if p.is_dir()]:meta(folder)
    assert all(v['license']=='CC0-1.0' for v in json.loads((source/'licenses.json').read_bytes()).values())
    DOC.mkdir(parents=True,exist_ok=True)
    (DOC/'east-licenses.json').write_bytes((source/'licenses.json').read_bytes())
    (DOC/'east-sites.csv').write_bytes(raw.encode())
    # Rebuild only the six original held shells. Never load the full proxy module under the new row.
    sys.path.insert(0,str(BASE/'tools/Q04'))
    import generate as q
    assert set(q.houses)=={int(r['way']) for r in rows}
    STREAM.mkdir(parents=True,exist_ok=True)
    meta(STREAM)
    q.cache=STREAM
    for i in sorted(held):q.house(i,*q.houses[i])
    assert set(q.layers)=={'homes','details'}
    parts=[q.save(k,v) for k,v in q.layers.items()]
    for part in parts:meta(STREAM/part['cache'])
    index=dict(sites=sites,held=sorted(held),parts=parts)
    write(STREAM/'index.json',(json.dumps(index,indent=2)+'\n').encode())
    calibrate(catalog)
    write(STREAM/'route.txt',(source/'route.txt').read_bytes().replace(b'\r\n',b'\n'))
    payload={p.relative_to(BASE).as_posix():digest(p) for directory in [DEST,STREAM]
             for p in sorted(directory.rglob('*')) if p.is_file() and p.suffix!='.meta'}
    (DOC/'east-files.json').write_bytes((json.dumps(dict(source=RELEASE,files=payload),indent=1)+'\n').encode())

def check():
    index=json.loads((STREAM/'index.json').read_bytes())
    sites=index['sites']
    ways={s['way'] for s in sites}
    manifest=json.loads((STREAM.parent/'quarters/q04_override.json').read_bytes())
    assert ways.isdisjoint(HOLD) and set(index['held'])==HOLD
    assert len(sites)==len(ways)==56 and ways|HOLD==set(manifest['house_ids'])
    assert {s['way'] for s in sites if s['yardOnly']}==YARD
    assert {f.stem for f in DEST.rglob('*.prefab')}=={f'Q04_{i}' for i in ways}
    record=json.loads((DOC/'east-files.json').read_bytes())
    assert record['source']==RELEASE
    for name,sha in record['files'].items():
        path=BASE/name
        if digest(path)!=sha and (path.suffix not in ('.mat','.prefab','.json','.txt') or
                                 hashlib.sha256(path.read_bytes().replace(b'\r\n',b'\n')).hexdigest()!=sha):
            raise ValueError(name)
    tints=list(csv.DictReader((DOC/'east-tints.csv').read_text().splitlines()))
    assert len(tints)==len(list(DEST.rglob('*.mat')))
    for row in tints:
        mat=DEST/row['site']/(row['material']+'.mat')
        color=mat.read_text().split('_BaseColor: {')[1].split('}')[0]
        rgb=[float(c.split(':')[1]) for c in color.split(',')[:3]]
        for t,c,v in zip(bytes.fromhex(row['tint']),rgb,'rgb'):
            assert abs(t-c*float(row['mean_'+v]))<.001,mat
    print(len(tints),'calibrated material gains')
    print('Q04 native prefab check:' ,len(ways),'sites,',len(YARD),'yard only,',len(HOLD),'held,',len(record['files']),'files verified')

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--source',type=Path)
    parser.add_argument('--field',type=Path)
    parser.add_argument('--catalog',type=Path)
    args=parser.parse_args()
    if args.source:load(args.source,args.field,args.catalog)
    check()
