"""Assemble a file:// edition with local screenshots, reference reports and offline 3D payloads."""
from pathlib import Path
import argparse, html, hashlib, json, shutil

HERE = Path(__file__).resolve().parent
arg = argparse.ArgumentParser()
arg.add_argument('workspace', type=Path, help='Folder containing AtlasTerrain, AtlasCards, AtlasModels and work/three')
arg.add_argument('dest', type=Path)
arg.add_argument('--project', type=Path, default=Path('D:/Unity/Projects/Tavda-Stitch'))
args = arg.parse_args()
root, out = args.workspace.resolve(), args.dest.resolve()
st = args.project.resolve()
docs = st/'docs'
play = st.parent/'Tavda-District-Checks/District16'
wave = st.parent/'Tavda-Map/Model16'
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
assert len(list((out/'models').glob('*.js')))==14
teams=root/'work/teams'
for id,name in [('E11','snow'),('E12','autumn'),('E13','mud'),('E14','sunplot')]:
    copy(teams/id/(name+'.js'))
for id in ('A03','E15','E16'):
    copy(teams/id/'index.html',id+'.html')
cards = data(root/'AtlasCards/cells.json')
assert len({c['id'] for c in cards})==24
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
        item['path'] = image(item['path'])
    if c['id']=='Q02':
        c['summary']='The 2019 view opens on the damaged frame of number 59. Choose the 2024 inspection to enter the yard of number 57.'
        for p in c['places']:
            if p['address'].startswith('59 '):
                p['status']='Unity preview · historical replacement'
        c['images'].insert(0,dict(path=image(play/'Fire59/front.png'),caption='Unity · 59 Kirova in the June 2019 view.'))
annex=dict(homes=data(teams/'A02/homes.json'),tree=data(teams/'A07/brief.json'),school=data(teams/'A08/school.json'),poses=data(teams/'A06/poses.json'),ledger=data(teams/'A01/ledger.json'))
for c in [*annex['homes'],annex['tree'],annex['school']]:
    for item in c['images']:
        item['path']=image(item['path'])
source = {}
for folder, prefix, names in [
    (play/'Fire59','fire','front Opening Later damage side rear Roof entry yard court Early Summer Autumn Winter Evening Night'),
    (play/'Street18','yard','court OldCourt stationC rear front joinery entry'),
    (docs/'District15/captures','district','GateTrees GateSign Motorcycle MergedDistrict CarsMerged CarsOld Northwest Q35Joint CloseAfter CloseBefore'),
    (docs/'District16/captures','roads','Road Kirova Q18 Q18Rear Q36 Q36Rear'),
    (docs/'District17/captures','lots','Q16 Q16Rear Q16Top Q33 Q33Rear Q33Top Q35 Q35Rear Q35Top')]:
    for name in names.split():
        source[prefix+'/'+name] = image(folder/(name+'.png'))
reports = {}
for f in sorted((wave/'Research18').rglob('E??.md')):
    copy(f,'reports/'+f.name)
    reports[f.stem]=f.read_text('utf-8-sig')
assert len(reports)==10
def js(x):
    return json.dumps(x,ensure_ascii=False,separators=(',',':'))
(out/'cards.js').write_text('window.CELLS='+js(cards)+';\nwindow.SHOTS='+js(source)+';\nwindow.REPORTS='+js(reports)+';\nwindow.ANNEX='+js(annex)+';\n',encoding='utf8')
credits = """<!doctype html><meta charset="utf-8"><title>Tavda • Sources</title>
<style>body{font:17px/1.6 system-ui;max-width:850px;margin:50px auto;color:#d6e5e5;background:#0c181f}a{color:#ffbe63}pre{font:14px/1.55 monospace;white-space:pre-wrap;overflow-wrap:anywhere}</style>
<h1>Tavda · Field Atlas</h1>
<p>Local desktop edition Q01.18. Dated property models and Unity captures belong to the Tavda map project. The miniature uses inferred heights and forms. Coarse ground sampling cannot establish individual potholes.</p>
<p>Map data © <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a> · <a href="https://opendatacommons.org/licenses/odbl/1-0/">ODbL 1.0</a>. The district data is in <a href="district.js">district.js</a>. Terrain from Mapzen Terrain Tiles, USGS GMTED2010 and SRTM. Sky from <a href="https://polyhaven.com/a/kloofendal_48d_partly_cloudy_puresky">Poly Haven</a>, CC0.</p>
<h2>Three.js r160</h2>"""
for item in ['THREE-LICENSE.txt','TERRAIN_ATTRIBUTION.md']:
    credits += '<pre>'+html.escape((out/item).read_text('utf-8-sig'))+'</pre>'
(out/'credits.html').write_text(credits,encoding='utf8')
print(len(cards),'squares,',len(assets),'unique images,',len(reports),'reports,',round(sum(p.stat().st_size for p in out.rglob('*') if p.is_file())/2**20,1),'MiB')
