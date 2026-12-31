"""Rebuild twice, diff hashes and test Q01, Unity metadata and Atlas. Run in a working copy."""
import argparse, hashlib, os, re, subprocess, sys
from pathlib import Path
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--final', action='store_true', help='Include school, car shell and desktop walkthrough checks')
args=parser.parse_args()
root=Path(__file__).resolve().parents[1]
def run(*args):
    env=os.environ.copy()
    env.pop('PYTHONOPTIMIZE',None)
    subprocess.run([sys.executable,'-B','-X','utf8',*args],check=True,cwd=root,env=env)
def snapshot():
    files=list((root/'Assets/StreamingAssets/quarters').glob('*'))+list((root/'tools/Q01/models').glob('*'))+[root/'tools/Q01/rooms.json',root/'tools/Q01/plants.csv',root/'docs/Q01/seams.csv']
    return {p.relative_to(root):hashlib.sha256(p.read_bytes()).hexdigest() for p in files if p.is_file()}
run('tools/district.py','--check')
run('tools/kirova.py')
run('tools/yard_register.py')
run('tools/east.py')
before=snapshot()
run('tools/Q01/generate.py')
first=snapshot()
run('tools/Q01/generate.py')
second=snapshot()
if first!=second:raise SystemExit('Non-deterministic bake')
changes=[str(k) for k,v in second.items() if k.parts[:3]!=('tools','Q01','models') and before.get(k)!=v]
print('Repeat build OK. Updated files:',changes,flush=True)
run('tools/Q01/validate.py', *(['--final'] if args.final else []))
run('tools/Q01/terrain_check.py')
run('tools/district.py','--check')
guids={}
for p in (root/'Assets').rglob('*'):
    if p.name.startswith('.'):continue
    if p.suffix!='.meta':
        if not Path(str(p)+'.meta').is_file():raise SystemExit('Missing metadata for '+str(p))
        continue
    m=re.search('^guid: ([a-f0-9]{32})',p.read_text(encoding='utf-8-sig'),re.M)
    if not p.with_suffix('').exists() or not m or m[1] in guids:raise SystemExit('Invalid metadata '+str(p))
    guids[m[1]]=p
for p in [root/'ProjectSettings'/f for f in ('EditorBuildSettings.asset','GraphicsSettings.asset','QualitySettings.asset')]+[root/'Assets/Scenes/TavdaMain.unity']:
    for key in re.findall(r'guid: ([0-9a-f]{32})',p.read_text(encoding='utf-8-sig')):
        if not key.startswith('0000000000000000') and key not in guids:raise SystemExit(f'{p.name} unresolved GUID {key}')
print(len(guids),'unique Unity GUIDs',flush=True)
run('tools/District20/coverage.py','--check')
run('tools/District20/WALKDOC/build_walkthrough.py','--check')
run('tools/District20/FIELDS/check_fields.py')
run('tools/Park/ground.py','--check')
run('tools/Park/check_routes.py')
run('tools/Park/trees.py')
run('tools/Park/crossing.py')
run('tools/Park/test_kerb.py')
run('tools/Park/test_wheel.py')
run('tools/Park/entrance.py')
run('tools/Park/test_entrance_supports.py')
run('tools/Park/review.py','--check')
run('map/build.py','--check')
if args.final:
    # Several Park checks are standalone programs. Run each in its own process.
    park = Path('tools/Park')
    for test in sorted((root/park).glob('test_*.py')):
        if test.name not in {'test_kerb.py', 'test_wheel.py', 'test_entrance_supports.py'}:
            run((park/test.name).as_posix())
    run('-m', 'unittest', 'discover', '-s', 'tools/Park/Drive', '-p', 'test_*.py')
    run('tools/District16/check_parcels.py')
    run('tools/District19/Walkthrough/check_parcels.py')
    run('tools/District19/Walkthrough/check_evidence.py')
    run('tools/District20/QSEAM/check.py','--root','.','--candidate','.')
    run('tools/school41/check_release.py')
    run('tools/school41/check_seams.py')
    run('tools/District20/SIGN/check_sign.py')
    run('-I','tools/District20/SQA/check_entrance.py','--root','.')
    run('-I','tools/District20/SQA/test_controls.py','--root','.')
    run('tools/District20/CAR/check.py')
    run('tools/District20/WHEEL/check_wheels.py','.','--joined')
    run('tools/District20/TREE/check.py','.','--scratch','.')
    run('tools/District20/TREE/canopy.py','--root','.','--out','Assets/StreamingAssets/Details','--check')
print('Offline checks passed. Unity Play Mode check is separate.')
