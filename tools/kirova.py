"""Build or verify the Kirova street and satellite yard studies. Run from the project root."""
import argparse, csv, hashlib, json, math, sys, tempfile, uuid, zipfile
from pathlib import Path

from Q02 import street

BASE = Path(__file__).resolve().parents[1]
DEST = BASE / 'Assets/StreamingAssets/Kirova'
REG = BASE / 'docs/Q02/row-inputs.json'
META = 'fileFormatVersion: 2\nguid: {}\nDefaultImporter:\n  externalObjects: {{}}\n'
OPEN = 274469332
BUILD = '397586e901314ed311f2f2493cc1ba7ed3ba6f4e'


def save(path, data):
    path.write_bytes(data)
    meta = Path(str(path)+'.meta')
    if not meta.exists():
        guid = uuid.uuid5(uuid.NAMESPACE_URL,'tavda/'+path.relative_to(BASE).as_posix()).hex
        meta.write_bytes(META.format(guid).encode())


def sha(data):
    return hashlib.sha256(data).hexdigest()


def bake(src):
    ids = [int(i) for i in (src/'test_ids.txt').read_text().split()]
    manifest = json.loads((street.ASSETS/'q02_override.json').read_bytes())
    if sorted(ids)!=sorted(manifest['house_ids']) or len(ids)!=18:
        raise ValueError('Expected a complete Q02 replacement')
    DEST.mkdir(exist_ok=True)
    folder = Path(str(DEST)+'.meta')
    if not folder.exists():
        folder.write_bytes((META.format('c05d2276de8042ed9f0c8964eea5a45c')+'folderAsset: yes\n').encode())
    sites, materials, checks, yards = [], set(), {}, {}
    poses = {r['view']:r for r in csv.DictReader((src/'Unity/poses.csv').open(encoding='utf-8-sig'))}
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        with zipfile.ZipFile(tmp/'row.bytes','w') as archive:
            for i in ids:
                root = src/str(i)
                qa = json.loads((root/'qa.json').read_bytes())
                p = json.loads((root/'placement.json').read_bytes())
                data = (root/'property.q2p').read_bytes()
                if not (p['feature']==qa['key']==i and p['quarter']=='Q02' and p['scale']==[1,1,1]
                        and qa['triangles']==p['triangles'] and qa['opposing_normals']==qa['degenerate']==0
                        and qa['road_clearance_m']>0 and (qa['colliders']==0)==(i==OPEN)
                        and sha(data)==qa['hashes']['property.q2p']
                        and sha((root/'placement.json').read_bytes())==qa['hashes']['placement.json']):
                    raise ValueError(f'Invalid property {i}')
                yard=poses[f'Yard-{i}']
                yards[str(i)]=p['yard']
                if not p['yard']['features'] or sha((root/'property.blend').read_bytes())!=qa['hashes']['property.blend']:
                    raise ValueError(f'Missing yard or stale Blender source {i}')
                pose=poses[f'Front-{i}']
                label={274846200:'57 west?',274846201:'57 east?',OPEN:'Open plot'}.get(i,p['alias'] or f'Site {i}')
                sites.append(dict(feature=i, label=label, triangles=p['triangles'], origin_world=p['origin_world'],
                                  yaw_y_deg=p['yaw_y_deg'],
                                  yard=[float(yard[k]) for k in ('x','y','z','true_bearing','pitch_down','vfov')],
                                  front=[float(pose[k]) for k in ('x','z','true_bearing')]))
                materials.update(qa['materials'])
                checks[str(i)]={k:qa[k] for k in ('colliders','road_clearance_m','hashes')}
                archive.writestr(zipfile.ZipInfo(str(i)),data,compress_type=zipfile.ZIP_DEFLATED,compresslevel=2)
        save(DEST/'row.bytes',(tmp/'row.bytes').read_bytes())
        scene = street.Scene(False)
        scene.ground()
        del scene.mesh["ground"]  # Only the district owns terrain.
        scene.paint()
        scene.props(boulevard=True)
        scene.export(tmp,inventory_dir=tmp)
        parts = json.loads((tmp/'q02_override.json').read_bytes())['modules']
        for m in parts:
            save(DEST/m['cache'],(tmp/m['cache']).read_bytes())
    rights=json.loads((src/'Surfaces/library.json').read_bytes())
    for name in sorted(materials):
        if not rights[name]['rights'].startswith('Original procedural'):
            raise ValueError(name)
        for channel in ('base','normal','orm'):
            file=name+'_'+channel+'.png'
            save(DEST/file,(src/'Surfaces'/file).read_bytes())
    save(DEST/'sites.json',(json.dumps(dict(sites=sites,modules=parts),indent=1)+'\n').encode())
    files={f.name:sha(f.read_bytes()) for f in sorted(DEST.iterdir()) if f.suffix!='.meta'}
    (REG.parent/'yards.json').write_bytes((json.dumps(yards,indent=1)+'\n').encode())
    REG.write_bytes((json.dumps(dict(worker_base=BUILD,sites=checks,materials=rights,files=files),indent=2)+'\n').encode())


def check():
    reg=json.loads(REG.read_bytes())
    for k,v in reg['files'].items():
        data=(DEST/k).read_bytes()
        if k.endswith('.json'):
            data=data.replace(b'\r\n',b'\n')
        if sha(data)!=v:
            raise ValueError(k)
    info=json.loads((DEST/'sites.json').read_bytes())
    ids=sorted(str(v['feature']) for v in info['sites'])
    manifest=json.loads((street.ASSETS/'q02_override.json').read_bytes())
    if ids!=sorted(map(str,manifest['house_ids'])) or ids!=sorted(reg['sites']):
        raise ValueError('Inconsistent ownership')
    yards=json.loads((REG.parent/'yards.json').read_bytes())
    if sorted(yards)!=ids or any(len(s['yard'])!=6 for s in info['sites']):
        raise ValueError('Yard record or camera missing')
    with zipfile.ZipFile(DEST/'row.bytes') as z:
        if sorted(z.namelist())!=ids:
            raise ValueError('Duplicate or missing property')
        for k in ids:
            if sha(z.read(k))!=reg['sites'][k]['hashes']['property.q2p']:
                raise ValueError(f'Wrong mesh {k}')
    print(len(ids),'sites,',len(reg['materials']),'materials,',sum(s['triangles'] for s in info['sites']),
          'triangles, minimum road clearance',min(s['road_clearance_m'] for s in reg['sites'].values()))


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--source',type=Path,help='Frozen worker yard export. Omit for verification only.')
    args=ap.parse_args()
    if args.source:
        bake(args.source)
    check()
