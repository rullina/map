"""Assemble a file:// edition with local screenshots, reference reports and offline 3D payloads."""
from pathlib import Path
import argparse, html, hashlib, json, shutil, sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3]/'tools/District19/Ledger'))
from field_ledger import build as build_ledger, card_image

arg = argparse.ArgumentParser()
arg.add_argument('workspace', type=Path, help='Folder containing AtlasTerrain, AtlasCards, AtlasModels and work/three')
arg.add_argument('dest', type=Path)
arg.add_argument('--project', type=Path, default=HERE.parents[3])
arg.add_argument('--handoffs', type=Path, help='Model16 folder')
arg.add_argument('--overrides', type=Path, help='Revised ledger handoffs by team')
arg.add_argument('--checks', type=Path, help='District16 desktop captures folder')
args = arg.parse_args()
root, out = args.workspace.resolve(), args.dest.resolve()
st = args.project.resolve()
docs = st/'docs'
play = args.checks or st.parent/'Tavda-District-Checks/District16'
wave = args.handoffs or st.parent/'Tavda-Map/Model16'
ledger = build_ledger(st, wave, args.overrides)
out.mkdir(parents=True,exist_ok=True)
def copy(p, dest=None):
    target = out/(dest or p.name)
    target.parent.mkdir(exist_ok=True,parents=True)
    if not target.exists() or (p.stat().st_size,p.stat().st_mtime_ns)!=(target.stat().st_size,target.stat().st_mtime_ns):
        shutil.copy2(p,target)
    return target

def data(p):
    return json.loads(p.read_text('utf-8-sig'))

for name in ['index.html','atlas.css','atlas.js','chapters.js','terrain.js','scene.js','flight.js']:
    copy(HERE/name)
for d in [root/'AtlasTerrain/district.js', root/'AtlasTerrain/TERRAIN_ATTRIBUTION.md', root/'work/three/package/build/three.min.js']:
    copy(d)
copy(root/'work/three/package/LICENSE','THREE-LICENSE.txt')
dist = root/'AtlasModels/dist'
for f in dist.rglob('*.js'):
    copy(f,f.relative_to(dist))
def catalogue(path, prefix, suffix):
    script = path.read_text('utf-8').strip()
    if not script.startswith(prefix) or not script.endswith(suffix):
        raise ValueError(f'Unexpected model catalogue {path.name}')
    return json.loads(script[len(prefix):-len(suffix)])

template = (root/'AtlasModels/models.template.js').read_text('utf-8')
begin, end = template.split('/*CATALOG*/{}')
core = catalogue(out/'models.js', begin.lstrip(), end.rstrip())
added = catalogue(out/'drafts.js', 'Object.assign(window.TAVDA_MODELS,', ');')
catalog = core | added
actual = {p.stem for p in (out/'models').glob('*.js')}
if len(core) != 9 or len(added) != 20 or set(core).intersection(added) or actual != set(catalog):
    raise ValueError('Missing, extra or overlapping model keys')
positions = {row['id']: row for row in ledger if row['matched']}
properties = [m for m in catalog.values() if m['kind'] == 'property']
if len(properties) != len(positions) or {m['sourceId'] for m in properties} != set(positions):
    raise ValueError('Model catalogue does not cover the dated district properties')
for m in properties:
    r = positions[m['sourceId']]
    if m['cell'] != r['cell'] or m['epoch'] != r['epoch']:
        raise ValueError(f"Model does not match the ledger at {m['sourceId']}")
teams=root/'work/teams'
for id,name in [('E11','snow'),('E12','autumn'),('E13','mud'),('E14','sunplot')]:
    copy(teams/id/(name+'.js'))
for id in ('A03','E15','E16'):
    copy(teams/id/'index.html',id+'.html')
cards = data(root/'AtlasCards/cells.json')
cards.append(dict(id='Q32',title='Kirova and Sennaya',cx=-319,cz=244,
                  summary='South of Q33, the district narrows to one square. The 31 mapped footprints have estimated roof shapes and heights.',
                  why='Only the north edge joins another loaded square. The west edge faces Q13, outside this edition.',
                  next='Follow Kirova across the north edge. Compare the shoulders and paths on both sides. Check individual homes against dated views.',
                  places=[],images=[]))
terrain = catalogue(out/'district.js', 'window.DISTRICT=', ';')
centres = {c['id']:(c['xmin']+150,c['zmin']+150) for c in terrain['cells']}
assert len(cards)==len(centres)==len(terrain['cells'])==25
assert {c['id']:(c['cx'],c['cz']) for c in cards}==centres
# Legacy cards have no IDs. Project verified IDs only onto unique, dated addresses.
linked=set()
for row in ledger:
    if not row['matched']:
        continue
    title=row['title']
    places=[p for c in cards if c['id']==row['cell'] for p in c['places']
            if p['epoch']==row['epoch'] and p['address'] in (title,title.removesuffix(' Street'))]
    key=row['id']
    address=(row['cell'],row['epoch'],title.removesuffix(' Street'))
    if len(places)!=1 or address in linked or places[0].get('sourceId',key)!=key:
        raise ValueError(f'Missing, ambiguous or conflicting address for {key}')
    place=places[0]
    linked.add(address)
    kind='Unity preview · historical replacement' if row['state']=='Unity' else 'Optional Unity preview'
    place.update(sourceId=key,status=('Cleared lot · ' if place['status'].startswith('Cleared lot') else '')+kind)
assets = {}
def image(p):
    p = Path(p)
    assert p.is_file(), p
    digest = hashlib.sha256(p.read_bytes()).hexdigest()
    if digest not in assets:
        name = 'images/'+digest[:16]+p.suffix.lower()
        copy(p,name)
        assets[digest] = name
    return assets[digest]

for c in cards:
    for item in c['images']:
        item['path'] = image(card_image(item['path'], st, wave))
    if c['id']=='Q02':
        c['summary']='The 2019 view opens on the damaged frame of number 59. Choose the 2024 inspection to enter the yard of number 57.'

        c['images'].insert(0,dict(path=image(play/'Fire59/front.png'),caption='Unity · 59 Kirova in the June 2019 view.'))
annex=dict(homes=data(teams/'A02/homes.json'),tree=data(teams/'A07/brief.json'),school=data(teams/'A08/school.json'),poses=data(teams/'A06/poses.json'),ledger=ledger)
for c in [*annex['homes'],annex['tree'],annex['school']]:
    for item in c['images']:
        item['path']=image(card_image(item['path'], st, wave))
source = {}
for folder, prefix, names in [
    (play/'Fire59','fire','front Opening Later damage side rear Roof entry yard court Early Summer Autumn Winter Evening Night'),
    (play/'Street18','yard','court OldCourt stationC rear front joinery entry'),
    (docs/'District15/captures','district','GateTrees GateSign Motorcycle MergedDistrict CarsMerged CarsOld Northwest Q35Joint CloseAfter CloseBefore'),
    (docs/'District16/captures','roads','Road Kirova Q18 Q18Rear Q36 Q36Rear'),
    (docs/'District17/captures','lots','Q16 Q16Rear Q16Top Q33 Q33Rear Q33Top Q35 Q35Rear Q35Top')]:
    for name in names.split():
        source[prefix+'/'+name] = image(folder/(name+'.png'))
# The historical notes cite a private checkout with local edits. Use the
# District 18 baseline for navigation and keep the authors' revision notes.
reports = {}
(out/'reports').mkdir(exist_ok=True)
for f in sorted((wave/'Research18').rglob('E??.md')):
    report = f.read_text('utf-8-sig')
    report = report.replace('file:///D:/Unity/Projects/Tavda-Stitch/',
                            'https://github.com/rullina/map/blob/308c627be6149702612258d82ec5e3fb83acad2b/')
    report = report.replace('D:/Unity/Projects/Tavda-Stitch', 'the Map checkout')
    report = report.replace('D:/Unity/Kvartal01-Assets/Packages', 'the local package inventory')
    (out/'reports'/f.name).write_text(report, encoding='utf-8', newline='\n')
    reports[f.stem] = report
assert len(reports)==10
def js(x):
    return json.dumps(x,ensure_ascii=False,separators=(',',':'))
(out/'cards.js').write_text('window.CELLS='+js(cards)+';\nwindow.SHOTS='+js(source)+';\nwindow.REPORTS='+js(reports)+';\nwindow.ANNEX='+js(annex)+';\n',encoding='utf8')
credits = """<!doctype html><meta charset="utf-8"><title>Tavda • Sources</title>
<style>body{font:17px/1.6 system-ui;max-width:850px;margin:50px auto;color:#d6e5e5;background:#0c181f}a{color:#ffbe63}pre{font:14px/1.55 monospace;white-space:pre-wrap;overflow-wrap:anywhere}</style>
<h1>Tavda · Field Atlas</h1>
<p>Local desktop edition Q01.20. Dated property models and Unity captures belong to the Tavda map project. The miniature uses inferred heights and forms. Coarse ground sampling cannot establish individual potholes.</p>
<p>Map data © <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a> · <a href="https://opendatacommons.org/licenses/odbl/1-0/">ODbL 1.0</a>. The district data is in <a href="district.js">district.js</a>. Terrain from Mapzen Terrain Tiles, USGS GMTED2010 and SRTM. Sky from <a href="https://polyhaven.com/a/kloofendal_48d_partly_cloudy_puresky">Poly Haven</a>, CC0.</p>
<h2>Three.js r160</h2>"""
for item in ['THREE-LICENSE.txt','TERRAIN_ATTRIBUTION.md']:
    credits += '<pre>'+html.escape((out/item).read_text('utf-8-sig'))+'</pre>'
(out/'credits.html').write_text(credits,encoding='utf8')
print(len(cards),'squares,',len(assets),'unique images,',len(reports),'reports,',round(sum(p.stat().st_size for p in out.rglob('*') if p.is_file())/2**20,1),'MiB')
