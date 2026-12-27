"""Recover source IDs from generator call boundaries, then check baked face order."""
import importlib.util
from pathlib import Path
import shutil
import sys
import tempfile
import numpy as np
from residual import digest, read, ROW, FENCE, PIVOT, R


def trace(base,folder):
    from probe import load_part
    q = base/'Assets/StreamingAssets/quarters'
    sources = base/'tools/Q01'
    names = ('generate.py','source.json','grid.json','height_Q01.png','palette.txt')
    hashes = {name:digest(sources/name) for name in (*names,'plants.csv','yards.py','yards.txt','crossing.py','streetscape.py','interior.py')}
    seen, spans = {}, []
    with tempfile.TemporaryDirectory(dir=folder) as temp:
        for n in names:
            shutil.copyfile(sources/n, Path(temp)/n)
        spec = importlib.util.spec_from_file_location('trace_q01',Path(temp)/'generate.py')
        gen = importlib.util.module_from_spec(spec)
        sys.modules[spec.name]=gen

        def capture(frame,event,arg):
            if event not in ('call','return') or frame.f_globals is not gen.__dict__:
                return
            kind = frame.f_code.co_name
            if kind not in ('house','fence','plant') or gen.g not in (2,6,7):
                return
            offsets = {k:len(t) for k,t in gen.groups[gen.g].items()}
            if event=='call':
                seen[frame]=offsets
            else:
                before=seen.pop(frame)
                key = (frame.f_locals['i'] if kind=='house' else gen.i if kind=='fence'
                       else len(gen.plant_inventory)+1)
                for mat,stop in offsets.items():
                    first = before.get(mat,0)
                    if first<stop:
                        spans.append((gen.g,key,mat,first,stop))

        previous = sys.getprofile()
        sys.path.insert(0,str(sources))
        try:
            sys.setprofile(capture)
            spec.loader.exec_module(gen)
        finally:
            sys.setprofile(previous)
            sys.path.pop(0)
            sys.modules.pop(spec.name)
    assert gen.seed==290924 and not seen
    csv = (sources/'plants.csv').read_text().splitlines()
    for i,(kind,*values) in enumerate(gen.plant_inventory,1):
        assert csv[i]==','.join([kind,*[f'{v:.3f}' for v in values]])
    modules = read(q/'q01_override.json')['modules']
    house, fence, plants = {}, {}, {}
    for layer in (2,6,7):
        rec = modules[layer]
        v,groups = load_part(q/rec['cache'])
        for name,_,idx in groups:
            points = np.round(np.array(gen.groups[layer][name])-rec['origin_world'],5)
            normal = np.cross(points[:,1]-points[:,0],points[:,2]-points[:,0])
            keep = np.linalg.norm(normal,axis=1)>=.000001
            assert np.array_equal(points[keep].astype('<f4'),v[idx,:3]),name
            counts = np.r_[0,np.cumsum(keep)]
            for group,owner,mat,a,b in spans:
                if group!=layer or mat!=name:
                    continue
                i,j = int(counts[a]),int(counts[b])
                if layer==2 and owner==274846178:
                    assert name not in house
                    house[name]=[i,j-1]
                elif layer==6 and owner==93323537:
                    t = (v[idx[i:j],:3]+rec['origin_world']-PIVOT) @ R.T
                    pick = (t[:,:,0].max(1)>-19.8)&(t[:,:,0].min(1)<9.29)&(abs(t[:,:,2].mean(1)+11)<1)
                    if pick.any():
                        fence.setdefault(name,[]).extend((i+np.flatnonzero(pick)).tolist())
                elif layer==7 and owner in (142,241,287,345):
                    plants.setdefault(str(owner),{})[name]=[i,j-1]
    for k,ids in fence.items():
        assert ids==list(range(ids[0],ids[-1]+1))
        fence[k]=[ids[0],ids[-1]]
    return dict(proxy=dict(cache=ROW,faces=house,triangles=sum(b-a+1 for a,b in house.values())),
                frontage=dict(cache=FENCE,way=93323537,faces=fence),plants=plants,source_sha256=hashes)
