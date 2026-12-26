"""Coordinate independent cell branches and aggregate only their public status files."""
from pathlib import Path
import argparse
import csv
import json
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
STAGES = ('research', 'model', 'verify', 'blocked', 'review')
SECTORS = {f'{letter}{row}' for letter in 'ABC' for row in range(1, 4)}


def git(*args, data=None):
    return subprocess.run(['git', *args], cwd=ROOT, input=data, text=True,
                          stdout=subprocess.PIPE, check=True).stdout.strip()


def catalog():
    with (ROOT/'map/cells.csv').open(encoding='utf-8-sig') as f:
        return {r['id'] for r in csv.DictReader(f)}


def validate(q, record, revision=None):
    if set(record) != {'cell','phase','message','sectors','evidence'} or record['cell'] != q:
        raise ValueError('Wrong status schema or cell')
    sectors, message, path = (record[k] for k in ('sectors','message','evidence'))
    if not isinstance(sectors,list) or len(set(sectors)) != len(sectors) or not set(sectors) <= SECTORS:
        raise ValueError('Use distinct sectors A1 to C3')
    if record['phase'] not in STAGES or not isinstance(message,str) or not 1 <= len(message.strip()) <= 280:
        raise ValueError('Invalid phase or public summary')
    if not isinstance(path,str) or (path and not re.fullmatch(fr'(?:docs|cells)/{q}/[A-Za-z0-9_-]+\.(?:md|csv|json)',path)):
        raise ValueError('Use evidence in this cell')
    if (sectors or record['phase']=='review') and (not path or path.endswith('/status.json')):
        raise ValueError('Cite evidence for surveyed sectors or review')
    if path:
        if revision:
            git('cat-file','-e',revision+':'+path)
        elif not (ROOT/path).is_file():
            raise ValueError('Missing evidence')
    return record


def publish(args):
    q=args.cell
    if q not in catalog():
        raise ValueError('Unknown grid cell')
    branch='work/'+q
    path=f'cells/{q}/status.json'
    if git('status','--porcelain'):
        raise ValueError('Commit or preserve changes first. Start from a clean checkout.')
    if args.command=='claim':
        git('fetch','origin','main')
        if git('rev-parse','HEAD')!=git('rev-parse','origin/main'):
            raise ValueError('Start from current main')
        if git('ls-remote','origin','refs/heads/'+branch):
            raise ValueError('Already reserved. Stop and check ownership.')
        git('switch','-c',branch)
        record=json.loads((ROOT/path).read_text()) if (ROOT/path).exists() else dict(cell=q,sectors=[],evidence='')
        record.update(phase='research',message='Квадрат закреплён. Проверка исходных данных.')
    else:
        if git('branch','--show-current')!=branch:
            raise ValueError('Use your claimed branch')
        record=json.loads((ROOT/path).read_text())
        record.update(phase=args.phase,message=args.message)
        if args.sectors is not None: record['sectors']=args.sectors
        if args.evidence is not None: record['evidence']=args.evidence
    validate(q,record,'HEAD')
    (ROOT/path).parent.mkdir(parents=True,exist_ok=True)
    (ROOT/path).write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    git('add','--',path)
    if git('diff','--cached','--name-only'):
        git('commit','-m',q+' status: '+record['phase'],'--',path)
    # An empty expected ref makes creation atomic. Updates are ordinary fast-forwards.
    guard=['--force-with-lease=refs/heads/'+branch+':'] if args.command=='claim' else []
    git('push',*guard,'-u','origin','HEAD:refs/heads/'+branch)


def snapshot():
    ids=catalog()
    result={}
    main=git('rev-parse','HEAD')
    branches=git('for-each-ref','--format=%(refname)','refs/remotes/origin/work/').splitlines()
    refs={r.split('/')[-1]:r for r in branches if r.removeprefix('refs/remotes/origin/work/') in ids}
    present={p.parent.name for p in (ROOT/'cells').glob('Q*/status.json')}
    for q in sorted((present|refs.keys()) & ids):
        path=f'cells/{q}/status.json'
        ref=refs.get(q)
        revision=git('rev-parse',ref) if ref else main
        try:
            size=int(git('cat-file','-s',revision+':'+path))
            if size>4096: raise ValueError('Oversized record')
            record=validate(q,json.loads(git('show',revision+':'+path)),revision)
            if ref and (ROOT/path).is_file() and record==json.loads((ROOT/path).read_text()):
                ref=None
                revision=main
            stamp=git('log','-1','--format=%cI',revision,'--',path)
        except (ValueError,TypeError,KeyError,subprocess.CalledProcessError):
            if not ref: raise
            record=dict(cell=q,phase='blocked',message='Проверьте файл статуса в ветке',sectors=[],evidence='')
            stamp=git('log','-1','--format=%cI',revision)
        result[q]=dict(record,sha=revision,branch=bool(ref),time=stamp)
    seed=json.loads((ROOT/'map/progress.json').read_text())
    return dict(schema=1,main=main,records=result,accepted={q:r['done'] for q,r in seed['items'].items()})


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    commands=parser.add_subparsers(dest='command',required=True)
    commands.add_parser('snapshot')
    commands.add_parser('claim').add_argument('cell')
    update=commands.add_parser('report')
    update.add_argument('cell')
    update.add_argument('phase',choices=STAGES)
    update.add_argument('message')
    update.add_argument('--sectors',nargs='*')
    update.add_argument('--evidence')
    args=parser.parse_args()
    try:
        if args.command=='snapshot':print(json.dumps(snapshot(),ensure_ascii=False))
        else:publish(args)
    except (ValueError,subprocess.CalledProcessError) as exc:
        sys.exit(str(exc))
