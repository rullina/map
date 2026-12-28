"""Repeat Q03 generation twice, require identical measurements, metadata and mesh caches."""
import hashlib,subprocess,sys
from survey import *
def run(file,*args):
    subprocess.run([sys.executable,'-B','-X','utf8',str(here/file),*args],cwd=root,check=True)
def snapshot():
    paths=[*cache.glob('q03_*'),*(doc/n for n in ('roads.csv','profiles.csv','grades.csv','cop30.csv','border_heights.csv','cop30_border.csv','seams.csv','buildings.csv','control.csv','furniture.csv'))]
    return {p.relative_to(root).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(paths)}
for i in range(2):
    run('survey.py');run('build.py')
    if not i:first=snapshot()
    else:assert snapshot()==first
run('check.py',*sys.argv[1:])
(doc/'SHA256SUMS').write_text(''.join(h+'  '+p+'\n' for p,h in first.items()),encoding='utf8',newline='\n')
print('Two runs identical',len(first),'files')
