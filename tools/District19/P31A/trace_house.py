"""Trace generator calls to prove P31A ownership before masking the old Q01M row."""
import argparse
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile

for var in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[var] = '1'
import numpy as np


def check(base):
    row = 'q01_g3_ne_row.bytes'
    q = base/'Assets/StreamingAssets/quarters'
    sys.path.insert(0,str(base/'tools/District15'))
    from probe import load_part
    v, groups = load_part(q/row)
    origin = next(m['origin_world'] for m in json.loads((q/'q01_override.json').read_bytes())['modules']
                  if m['cache']==row)
    expected = json.loads((Path(__file__).resolve().parents[3]/'docs/District19/P31A/exclusions.json').read_bytes())
    spans = {m:(a,b) for m,a,b,_ in expected['caches'][row]['exclude']}
    captured = {}

    def observe(frame,event,arg):
        if frame.f_code.co_name=='house' and frame.f_globals.get('__name__')=='generate':
            if event in ('call','return') and frame.f_locals['i']==274846130:
                assert frame.f_globals['g']==2
                captured[event] = {m:len(tris) for m,tris in frame.f_globals['groups'][2].items()}

    with tempfile.TemporaryDirectory(dir=Path.cwd(),prefix='q01-source-') as tmp:
        dst = Path(tmp)/'tools/Q01'
        dst.mkdir(parents=True)
        for filename in ('generate.py','yards.py','yards.txt','grid.json','height_Q01.png','source.json',
                         'palette.txt','streetscape.py','crossing.py','interior.py'):
            shutil.copyfile(base/'tools/Q01'/filename,dst/filename)
        sys.path.insert(0,str(dst))
        sys.setprofile(observe)
        try:
            import generate
        finally:
            sys.setprofile(None)
            sys.path.pop(0)
        assert Path(generate.__file__).parent==dst
        found = {}
        for name,_,idx in groups:
            t = np.round(np.array(generate.groups[2][name])-origin,5)
            a = captured['call'].get(name,0)
            b = captured['return'].get(name,0)
            valid = np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1)>=1e-6
            assert np.array_equal(t[valid].astype('<f4'),v[idx,:3]),name
            if valid[a:b].any():
                found[name] = (int(valid[:a].sum()),int(valid[:b].sum()))
        assert found==spans
        assert sum(b-a for a,b in found.values())==196
        print('PASS 274846130 generated spans match 196 faces in 11 materials. All row positions match.')


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Assertions required')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base',type=Path,required=True)
    check(parser.parse_args().base.resolve())
