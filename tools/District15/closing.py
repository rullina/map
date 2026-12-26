"""Validated additions from the last completed handoffs. No source-folder edits."""
import hashlib,struct,zipfile
from common import save,read,sha,cache,QUARTERS,STREAM
from masks import residual,pin
from geometry import TARGET
from probe import load_part
import numpy as np

def median(team,add,patches):
    d=team.parent/'Tavda-Q03/pass2'
    info=read(d/'placement.json')
    source=read(d/'selectors.json')
    pin(STREAM/source['input'],source['input_sha256'])
    pin(QUARTERS/'q03_ground.bytes',info['ground_sha256'])
    assert info['replaceSet']==[p['id'] for p in source['removals']]
    v,groups=load_part(STREAM/source['input'])
    masks={k:np.ones(len(i),bool) for k,c,i in groups}
    for r in source['removals']:
        for mat,start,n in r['ranges']:
            assert n>0 and start>=0 and len(masks[mat])>=start+n and masks[mat][start:start+n].all()
            masks[mat][start:start+n]=False
    assert sum(np.sum(~x) for x in masks.values())==1026
    p=d/'filtered.bytes'
    pin(p,source['filtered_sha256'])
    u,gs=load_part(p)
    for k,c,i in groups:
        preserved=i[masks[k]]
        if len(preserved):
            assert np.array_equal(v[preserved],u[next(t for mat,b,t in gs if k==mat and b==c)])
    part='Retained q03_estimates.bytes'
    patches.append(residual('median',u,gs,source['origin'],'Q03/Q03 studied/'+part,'district',True))
    checks={r['id']:r for r in read(d/'checks.json')}
    for s in info['trees']:
        p=d/s['asset']
        pin(p,checks[s['id']]['sha256'])
        add(p,'Q03',s['id'],'district',s['position'],epoch='2018-07')

def northwest(team,add,patches):
    d=team/'Q07/pass2'
    spec=read(d/'selectors.json')
    for f,h in spec['inputs'].items():
        pin(QUARTERS/f,h)
    g=QUARTERS/spec['module']
    v,groups=load_part(g)
    for count,mode in [(4,'north'),(5,'northExtra')]:
        masks=[np.ones(len(i)*3,bool) for k,c,i in groups]
        rows=[o for o in spec['selectors'] if o['id'] in {'C%02d'%n for n in range(count)}]
        assert len(rows)==4*count
        for row in rows:
            slot=row['slot']
            name,_,idx=groups[slot]
            lo=row['index_start'];hi=lo+row['index_count']
            assert name==row['material'] and 0<=lo<hi<=idx.size and lo%3==hi%3==0
            assert hashlib.sha256(idx.ravel()[lo:hi].tobytes()).hexdigest()==row['index_sha256']
            assert masks[slot][lo:hi].all()
            masks[slot][lo:hi]=False
        kept=[(k,c,i.ravel()[mask].reshape(-1,3)) for (k,c,i),mask in zip(groups,masks) if mask.any()]
        assert sum(len(i) for k,c,i in kept)==10820-356*count
        patches.append(residual('northwest-'+str(count),v,kept,spec['origin_world'],'Q07/q07_yard',mode,True))
    for s in read(d/'replacement.json')['entries']:
        if not s.get('glb'):continue
        p=d/s['glb']
        pin(p,s['sha256'])
        add(p,'Q07',s['id'],'northExtra' if s['selector_id']=='C04' else 'district',s['origin_world'])
    d=team/'Q23/pass2'
    source=read(d/'replacement.json')
    pin(QUARTERS/source['remove']['cache'],source['sha256'])
    assert source['remove']['triangles']==3828
    for s in read(d/'placement.json'):
        add(d/s['glb'],'Q23',s['id'],'district',s['world_xyz'],epoch=s['epoch'],lod=d/s['lod1'])

def k60(team,selectors):
    d=team.parent/'Tavda-Kirova-Q02/pass2'
    data=read(d/'replacement.json')
    for k in ('row','sites'):
        pin(STREAM/'Kirova'/('row.bytes' if k=='row' else 'sites.json'),data[k+'_sha256'])
    with zipfile.ZipFile(STREAM/'Kirova/row.bytes') as z:
        entry=z.read(data['entry'])
        assert hashlib.sha256(entry).hexdigest()==data['entry_sha256']
    def records(b):
        assert b[:4]==b'Q2P1'
        i=8
        for _ in range(struct.unpack_from('<I',b,4)[0]):
            first=i
            for j in range(3):i=b.index(0,i)+1
            n,k=struct.unpack_from('<II',b,i+1)
            i+=9+n*32+k*4
            assert n>=3 and k%3==0 and i<=len(b)
            yield b[first:i]
        assert i==len(b)
    original=list(records(entry))
    lod=data['lod'][1]
    pin(d/lod['file'],lod['sha256'])
    pair=(d/lod['file']).read_bytes()
    inserts=list(records(pair))
    assert len(inserts)==8
    for m,b in zip(lod['insert'],inserts):
        assert hashlib.sha256(b).hexdigest()==m['record_sha256']
    for s in data['remove']:
        assert hashlib.sha256(original[s['index']]).hexdigest()==s['record_sha256']
        _,group,part=s['path'].split('/')
        selectors.append(dict(mode='district',feature=int(data['entry']),group=group,part=part,solid=s['solid'],
                              material=s['material'],triangles=s['triangles']))
    original[38:45]=inserts
    joined=b'Q2P1'+struct.pack('<I',len(original))+b''.join(original)
    assert hashlib.sha256(joined).hexdigest()==lod['merged_sha256'] and lod['triangles']==65140
    save(TARGET/'kirova-60.bytes',pair)
    for p in d.glob('K60*.png'):
        save(STREAM/'Kirova'/p.name,p.read_bytes())
    assert len(list(d.glob('K60*.png')))==6

def add_finished(team,add,patches,selectors):
    for file,owner,mode in [('T01/pass2/T01-T002.glb','T01','gate'),('T02/pass3/T02-SM1.glb','T02','outline')]:
        p=team/file
        s=read(p.parent/'placement.json')
        add(p,owner,s['id'],mode,s['world_xyz'],epoch=s['epoch'])
    median(team,add,patches)
    northwest(team,add,patches)
    k60(team,selectors)
