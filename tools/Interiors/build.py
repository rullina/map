"""Compile the reviewed room catalogue to Unity and an optional offline desktop tour."""
import argparse
import json
import math
import re
from pathlib import Path
from urllib.parse import urlparse

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SOURCE = ROOT/'Studies/Interiors/venues.json'
TARGET = ROOT/'Assets/StreamingAssets/interiors.json'
NUM = (float,int)


def finish(label):
    s = label.lower()
    if 'mirror clip' in s: return 'metal'
    if re.search(r'glass pane|clear transom|clear glazing|glass case (front|top|divider|shelf)|left return glass|glass deck|floating glass shelf|cover glass|cooler glass field',s):
        return 'clear'
    if 'blind backing' in s: return 'matte'
    if re.search(r'\b(lit|light panel|light strip|led|luminaire|bulb|tube light|downlight|fluorescent|lightbox|diffuser)\b',s):
        return 'light'
    if re.search(r'\b(glass|glazing|mirror|pane)\b',s): return 'glass'
    if re.search(r'\b(metal|steel|aluminum|aluminium|chrome|brass|stainless)\b',s): return 'metal'
    if re.search(r'\b(wood|timber|oak|veneer|wooden|pine|parquet|laminate|plywood)\b',s): return 'wood'
    if re.search(r'\b(sofa|cushion|fabric|upholstery|upholstered|carpet|rug|curtain|linen|duvet|pillow|bedspread)\b',s): return 'cloth'
    return 'matte'


def vec(x,y,z):
    return dict(x=x,y=y,z=z)


def valid(nums):
    return all(type(i) in NUM and math.isfinite(i) and abs(i)<1000 for i in nums)


def check(condition, details):
    if not condition: raise ValueError(details)


def compile_views(venues):
    views = []
    used = set()
    for venue in venues:
        identifier = venue['id']
        check(re.fullmatch('[a-z0-9][a-z0-9_-]*',identifier) and identifier not in used, identifier)
        used.add(identifier)
        check(venue['sources'], 'Missing sources for ' + identifier)
        for s in venue['sources']:
            url = urlparse(s['url'])
            check(url.scheme in ('https','http') and url.hostname and not url.username and not url.password, identifier)
            check(s['kind'] in ('visual','listing','location','text','plan') and s['note'], identifier)
        for no,r in enumerate(venue['rooms'],1):
            key = f'{identifier}-{no:02d}'
            check(any(s['kind']=='visual' for s in venue['sources']), 'No indoor view for ' + key)
            check(r['basis'] and r['name'] and r['parts'],key)
            eye = r['eye']
            check(len(eye) in (4,5) and valid(eye) and .4<=eye[1]<=4, key)
            parts = []
            left=right=eye[0]
            near=far=eye[2]
            for n, p in enumerate(r['parts']):
                ref = f'{key} / {n+1} / {p[0]}'
                check(len(p)==10 and p[0] and valid(p[1:7]+[p[8]]),ref)
                label,x,y,z,w,h,d,color,a,shape = p
                check(min(w,h,d)>0 and max(w,h,d)<150 and shape in ('box','cylinder'),ref)
                check(re.fullmatch(r'#[0-9a-fA-F]{6}',color),ref)
                # Thin floor finishes, trims below the shoe and ceiling fittings are passable.
                solid = y+h/2>.06 and y-h/2<min(1.85,max(1.1,eye[1]+.08))+.025 and max(w,d)>.025
                co,si=abs(math.cos(math.radians(a))),abs(math.sin(math.radians(a)))
                dx,dz=(w*co+d*si)/2,(d*co+w*si)/2
                left,right=min(left,x-dx),max(right,x+dx)
                near,far=min(near,z-dz),max(far,z+dz)
                proxy=.92 if shape=='cylinder' else 1
                parts.append(dict(label=label,center=vec(x,y,z),size=vec(w,h,d),yaw=a,
                                  color=color.lower(),shape=shape,finish=finish(label),solid=solid,proxy=proxy))
            loc=venue.get('location') or {}
            pin=loc.get('x') is not None and 'address' in (loc.get('match') or '')
            framing={'culture-rossiya-01':(46,-2),'culture-lenin-01':(46,-7),'quick-lisichkin-khleb-01':(46,29),
                     'faith-st-nicholas-01':(47,-4),'market-dobrocen-yelokhina-7a-03':(52,3)}
            fov,pitch=framing.get(key,(64,eye[4] if len(eye)>4 else 5))
            fov=r.get('fov',fov)
            if len(eye)==5:pitch=eye[4]
            check(valid([fov,pitch]) and 15 <= fov <= 105 and abs(pitch)<90,key)
            views.append(dict(id=key,venue=venue['name'],address=venue['address'] or 'Address unresolved',
                              left=left-.35,right=right+.35,near=near-.35,far=far+.35,
                              pin=pin,cell=loc.get('cell') or '',east=loc.get('x') or 0,south=loc.get('z') or 0,
                              room=r['name'],eye=vec(*eye[:3]),yaw=eye[3],pitch=pitch,fov=fov,parts=parts))
    return views


def export_html(dest, three, venues, views):
    library = three/'build/three.min.js'
    check(json.loads((three/'package.json').read_text())['version']=='0.160.1','Three.js 0.160.1 required')
    html = (HERE/'tour.html').read_text(encoding='utf8')
    atlas=json.loads((ROOT/'index.html').read_text(encoding='utf8').split('<script id="data" type="application/json">')[1].split('</script>')[0])
    data = dict(map={k:atlas[k] for k in ('roads','buildings','water','railways')},places=[{**v,'rooms':[dict(name=r['name'],basis=r['basis']) for r in v['rooms']]} for v in venues],
                views=views)
    for token,value in (('@@THREE@@', library.read_text(encoding='utf8')),
                        ('@@LICENSE@@',(three/'LICENSE').read_text(encoding='utf8')),
                        ('@@DATA@@',json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c'))):
        html=html.replace(token,value)
    dest.write_text(html, encoding='utf8')


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--check',action='store_true')
    ap.add_argument('--tour',type=Path)
    ap.add_argument('--three',type=Path)
    args=ap.parse_args()
    venues=json.loads(SOURCE.read_text(encoding='utf8'))
    views=compile_views(venues)
    check(views,'No studies')
    raw=(json.dumps(dict(views=views),ensure_ascii=False,separators=(',',':'),allow_nan=False)+'\n').encode()
    if args.check:
        check(TARGET.read_bytes()==raw,'Recompile interiors.json')
    else:
        TARGET.write_bytes(raw)
    if args.tour:
        check(args.three, 'Pass --three PATH to a local three@0.160.1 package')
        export_html(args.tour,args.three,venues,views)
    print(len(venues),'venues,',sum(bool(v['rooms']) for v in venues),'modeled,',len(views),'views,',
          sum(len(v['parts']) for v in views),'parts')


if __name__=='__main__':
    main()
