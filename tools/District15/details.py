"""Compile reversible photo studies from isolated handoffs. Keep all base modules intact."""
import argparse, zipfile, hashlib, math
from pathlib import Path
from common import read, sha, save, ROOT, STREAM, QUARTERS, DOC
from geometry import bake, TARGET
from masks import bakes, pin

OLD_59='3dfeefe36d2d7dc29bd1432f81eb7d120e4343b3e898c1a990d2576e15a3b005'
JUNE_59='f8304aa5c85a37f441fe41bbfa792f2b5b2e55f74657eb72434ea6314b5615db'

def main(team,baseline):
    TARGET.mkdir(exist_ok=True,parents=True)
    items=[]
    selectors=[]
    records=[]
    used=set()
    def add(p,owner,key,mode,xyz,yaw=0,parent='',kind='plant',epoch='2024-09-20',solid=False,lod=False):
        if key in used or len(xyz)!=3 or not all(map(math.isfinite,xyz)):
            raise ValueError(key)
        used.add(key)
        info=bake(p,key,kind)
        if lod:
            lower=bake(p.with_stem(key+'-LOD1') if lod==True else lod,key+'-LOD1',kind)
            if lower['triangles']>=info['triangles']:raise ValueError(key)
            info['lower']=lower
        items.append(dict(key=key,mode=mode,origin=xyz,yaw=yaw,parent=parent,kind=kind,
                          solid=solid,owner=owner,epoch=epoch,mesh=info))
        records.append(dict(id=key,owner=owner,source=p.relative_to(team.parent).as_posix(),
                        source_sha256=info['source'],mode=mode,epoch=epoch,vertices=info['vertices'],
                        triangles=info['triangles'],camera='metres, east/up/south',world_xyz=xyz,
                        yaw=yaw,sha256=info['sha256']))
    for p in sorted((team/'T11/assets').glob('*/placement.json')):
        s=read(p)
        add(p.parent/s['glb'],'T11',s['id'],'strip',s['world_xyz'],s['yaw_y_deg'])
    for owner in ('T12','T13'):
        d=team/owner
        for s in read(d/'placement.json'):
            add(d/s['glb'],owner,s['id'],'outline' if owner=='T12' else 'strip',s['world_xyz'],s['yaw_degrees'])
    d=team/'T15/T15-52S'
    s=read(d/'placement.json')
    add(d/s['file'],'T15',s['id'],'outline',s['world_xyz'],s['yaw_deg'])
    if len(items)!=14:raise ValueError('Reconcile observation changes')
    d=team/'T01'
    s=read(d/'placement.json')
    for f,h in s['source_sha256'].items():
        pin(ROOT/f,h)
    add(d/s['export'],'T01',s['asset'],'gate',s['unity_world_xyz'],epoch='2020-07')
    d=team/'V01'
    for s in read(d/'placement.json')['objects']:
        key=s['id']
        add(d/'export'/(key+'.obj'),'V01',key,'edge' if key=='V01-07' else 'parking',
            s['unity_xyz'],s['unity_yaw_deg'],kind='car',solid=True)
    with zipfile.ZipFile(STREAM/'Kirova/row.bytes') as z:
        hashes={n:hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist()}
    assert hashes['274846205']==JUNE_59
    old=baseline/'Assets/StreamingAssets/Kirova'
    with zipfile.ZipFile(old/'row.bytes') as z:
        raw=z.read('274846205')
        assert hashlib.sha256(raw).hexdigest()==OLD_59
    site=next(s for s in read(old/'sites.json')['sites'] if s['feature']==274846205)
    target=next(s for s in read(STREAM/'Kirova/sites.json')['sites'] if s['feature']==274846205)
    assert all(site[k]==target[k] for k in ('origin_world','yaw_y_deg','feature'))
    save(TARGET/'historical-59.bytes',raw)
    d=team/'T02'
    source=read(d/'placements.json')
    for s in source['objects']:
        if s['date']!='2019-06': continue
        assert hashes[s['parent']]==source['parents'][s['parent']]['sha256']['property.q2p']
        key=s['id']
        add(d/'assets'/s['glb'],'T02',key,'june19',s['unity_world_xyz'],s['unity_world_yaw_deg'],
            s['parent'],epoch=s['date'],lod=key.endswith(('E02','W01')))
    for group in read(d/'replacements.json')['actions']:
        for a in group['remove_only']:
            assert not a['collider']
            selectors.append(dict(mode='june19',feature=int(group['parent']),group=a['label'],
                  part=a['part'],material=a['material'],triangles=a['triangles']))
    d=d/'pass2'
    for s in read(d/'measurements.json')['objects']:
        assert hashes[s['parent']]==s['parent_sha256']
        add(d/s['file'],'T02',s['id'],'june19' if s['date']=='2019-06' else 'june24',
            s['unity_world'],s['yaw_world_deg'],s['parent'],epoch=s['date'])
    for part,material,triangles in [('twigs','Log',7544),('','DarkLeaf',2502),('.001','Ochre',1266),('.002','Grass',1272)]:
        selectors.append(dict(mode='june24',feature=274846205,group='08 Dark sheets and growth estimate',
                 part='Street shrub'+(' ' if part=='twigs' else '')+part,material=material,triangles=triangles))
    assert len(selectors)==12
    d=team/'V02'
    for s in read(d/'placement.json')['variants']:
        key=s['id']
        if not s['date']:continue  # An undated plan annotation is never a parked car.
        assert not s['replace'] and not s['remove_colliders']
        assert hashes[str(s['parent'])]==s['parent_q2p_sha256']
        add(d/'assets'/(key+'.glb'),'V02',key,'june19' if s['date']=='2019-06' else 'truck',
            s['origin_world'],s['yaw_y_deg'],str(s['parent']),'car',s['date'],True)
    parts=bakes(team)
    from closing import add_finished
    add_finished(team,add,parts,selectors)
    save(TARGET/'index.json',dict(version=1,objects=items,selectors=selectors,parts=parts,historical=site))
    save(DOC/'specialists.json',records)
    print(len(items),'objects,',sum(s['triangles'] for s in records),'source triangles,',len(selectors),'selective removals,',len(parts),'residuals')
    print('Ready for an isolated Unity review. No acceptance implied.')

if __name__=='__main__':
    args=argparse.ArgumentParser()
    args.add_argument('team',type=Path)
    args.add_argument('baseline',type=Path)
    a=args.parse_args()
    main(a.team,a.baseline)
