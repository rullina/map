"""Resolve exact recorded Q01 vegetation and car calls without reseeding the generator."""
import hashlib, io, csv, json, re
import numpy as np
from common import ROOT, QUARTERS, DOC, read, checked, save, metadata, cache
from probe import load_part, write_part, project
from geometry import TARGET

PLANTS = ROOT/'tools/Q01/plants.csv'
VEG = QUARTERS/'q01_vegetation.bytes'
OPT = QUARTERS/'q01_optional.bytes'
ORIGIN = [-1219.,35.,-356.]

def pin(p,digest):
    b=p.read_bytes()
    if hashlib.sha256(b).hexdigest()!=digest and not (
          p.suffix in ('.json','.csv','.py') and hashlib.sha256(b.replace(b'\r\n',b'\n')).hexdigest()==digest):
        raise ValueError('Changed parent '+str(p))

def residual(filename,v,groups,origin,target,mode,solid):
    p=TARGET/(filename+'.bytes')
    # Do not leave unused vertices in the replacement collider or bounds.
    keys=np.unique(np.concatenate([g[2].ravel() for g in groups]))
    dense=np.full(len(v),-1,dtype='i4')
    dense[keys]=np.arange(len(keys))
    write_part(p,v[keys],[(k,c,dense[i]) for k,c,i in groups])
    metadata(p)
    n,m=cache(p)
    return dict(file=p.name,vertices=n,triangles=m,origin=origin,target=target,mode=mode,solid=solid)

def strict_strip(team,rows):
    changes={}
    for name,path,x0,x1 in [('T11','replacements.json',-1161,-1138),('T12','suppress.csv',-1138,-1116),
                       ('T13','suppress.csv',-1116,-1099),('T15','suppression.csv',-1099,-1069)]:
        p=team/name/path
        if name=='T11':
            state=read(p)
            pin(PLANTS,state['sha256'])
            lines=[o['original'] for o in state['rows']]
        else:
            lines=p.read_text(encoding='utf-8-sig').splitlines()[1:]
        keys={rows.index(a)+1 for a in lines}
        expected={i for i,row in enumerate(rows[1:],2)
                  if x0<=float(row.split(',')[1])<x1 and -245<=float(row.split(',')[2])<-206}
        if expected!=keys or len(keys)!=len(lines) or keys&changes.keys():
            raise ValueError((name,expected,keys))
        changes.update(dict.fromkeys(keys,name))
    return changes

def tree_parts(rows,selected):
    checked(VEG,'b5ea636f6536c291261f0884c2c3dec88a9ba99c4e9ee2247c5e976233ade508')
    v,groups=load_part(VEG)
    assert next(m['origin_world'] for m in read(QUARTERS/'q01_override.json')['modules'] if m['cache']==VEG.name)==ORIGIN
    masks={n:np.ones(len(t),bool) for n,c,t in groups}
    report=[]
    xyz=v[:,:3]+ORIGIN
    for line,owner in sorted(selected.items()):
        kind,xx,zz,yy,rr=rows[line-1].split(',')
        x,z,y,r=map(float,(xx,zz,yy,rr))
        tree=kind=='tree'
        found={}
        for key,col,idx in groups:
            if (key=='bush_green')==tree:continue
            faces=xyz[idx]
            if key=='bark_trunk':
                radius=np.linalg.norm(faces[:,:,[0,2]]-[x,z],axis=2)
                ids=np.where((np.abs(radius-.07*r)<.0015).all(axis=1))[0]
                assert tree and len(ids)==19 and abs(faces[ids,:,1].min()-y+.38)<.002
            else:
                poles=np.where((np.abs(faces[:,:,[0,2]]-[x,z])<.0012).all(axis=2).any(axis=1))[0]
                if not len(poles):continue
                assert len(poles)==(14 if tree else 10),(key,line,poles)
                start=poles[0]-4
                assert start>=0
                ids=np.arange(start,start+(102 if tree else 30))
            points=faces[ids].reshape(-1,3)
            assert np.linalg.norm(points[:,[0,2]]-[x,z],axis=1).max()<r*1.42
            assert masks[key][ids].all()
            masks[key][ids]=False
            found[key]=ids
            p=project(points)
            a,b=np.floor(p[:,:2].min(axis=0)*1.92),np.ceil(p[:,:2].max(axis=0)*1.92)
            report.append([owner,line,kind,xx,zz,yy,rr,key,len(ids),int(ids[0]),int(ids[-1]),*a,*b])
        assert sum(map(len,found.values()))==(121 if tree else 30),(line,found)
    return v,[(k,c,i[masks[k]]) for k,c,i in groups if masks[k].any()],report

def bakes(team):
    pin(PLANTS,'bb298cb2e7ee8f4d5089f6c976c45b4e036242c5818df9803fa7d3f7774831f1')
    rows=PLANTS.read_text().splitlines()
    main=strict_strip(team,rows)
    school=main.copy()
    ids={'-'.join(s.split(',')[:3]):i for i,s in enumerate(rows[1:],2)}
    placement=read(team/'T01/pass2/replacement.json')
    pin(PLANTS,placement['sha256'])
    assert len(placement['gate_mask_lines'])==len(placement['gate_mask_ids'])==63
    for line,k in zip(placement['gate_mask_lines'],placement['gate_mask_ids']):
        assert ids[k]==line and line not in school
        school[line]='T01'
    records=[]
    for suffix,items,mode in [('strip',main,'strip'),('gate',school,'gate')]:
        v,g,report=tree_parts(rows,items)
        records.append(residual('plants-'+suffix,v,g,ORIGIN,'Q01/q01_vegetation',mode,True))
    s=io.StringIO()
    w=csv.writer(s,lineterminator='\n')
    w.writerow('owner line kind x z ground size material faces first last left top right bottom'.split())
    w.writerows(report)
    save(DOC/'plant-mask.csv',s.getvalue())
    for filename,digest in read(team/'V01/placement.json')['inputs'].items():
        pin(ROOT/filename,digest)
    v,g=load_part(OPT)
    assert sum(len(i) for k,c,i in g if k.startswith('car_'))==2952
    parts=[item for item in g if not item[0].startswith('car_')]
    records.append(residual('parking-clear',v,parts,ORIGIN,'Q01/q01_optional','parking',True))
    return records
