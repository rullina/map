"""Read-only full P31 replay. No generated files, Blender or Unity required."""
from io import BytesIO, StringIO
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch
import json, os, runpy, sys

if not __debug__:
    raise SystemExit('Run without -O')
for k in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS']:
    os.environ[k]='1'
base,pack=map(lambda x:Path(x).resolve(),sys.argv[1:3])
here=Path(__file__).resolve().parent
sys.path[:0]=[str(here),str(here/'proxy')]
def run(script,*args):
    stream=StringIO()
    with patch.object(sys,'argv',list(map(str,[script,*args]))),redirect_stdout(stream):
        runpy.run_path(str(here/script),run_name='__main__')
    return stream.getvalue().strip()

print(run('proxy/check.py',base))
print(run('courtyard/check.py','--base',base,'--model16',pack.parent))
assert json.loads(run('yard.py',base,pack))==json.loads((here/'yard.json').read_bytes())
print('PASS fence and all three plant buffers')
# Expose only the three newly generated files to the importer in memory.
with patch.object(sys,'argv',['fit.py',str(base),str(pack)]):
    fit=runpy.run_path(str(here/'fit.py'))
virtual=Path('__P31_dry_run__')
mem={virtual/(fit['key']+s):fit['cut'](s)[0] for s in fit['pins']}
mem[virtual/'placement.json']=(pack/'placement.json').read_bytes()
original=Path.open
def reader(path,*args,**kwargs):
    if path in mem:
        return BytesIO(mem[path])
    return original(path,*args,**kwargs)
reference=json.loads((here.parents[2]/'docs/District19/P31/checks.json').read_bytes())
with patch.object(Path,'open',reader):
    result=json.loads(run('check.py',base,pack,virtual))
assert result==reference,'P31 evidence changed'
print('PASS original and fitted imports, retained posts, terrain, roads, camera and rays')
if len(sys.argv)>3:
    dst=Path(sys.argv[3])
    for path,data in mem.items():
        assert (dst/path.name).read_bytes()==data,path.name
    result=json.loads(run('check.py',base,pack,dst))
    if (dst/'packed.json').is_file():
        print('Packed Blender SHA-256',result.pop('blend_sha256'))
    assert result==reference
    print('PASS fitted exports on disk')
