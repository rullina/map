"""Freeze cropped public observations for repeatable offline generation."""
import hashlib,json,sys
from pathlib import Path
from math import floor
import numpy as np
from PIL import Image
import shapely as s
import rasterio

root=Path(__file__).resolve().parents[2]
here=root/'tools/Q03'
osm,terr,cop,ged=map(Path,sys.argv[1:])
def check(path,digest):
    assert hashlib.sha256(path.read_bytes()).hexdigest()==digest
check(terr,'7a16d7d97a5a1283d4c8b64280572edab25f9e6c89542f6fd2224e0903e0a946')
check(cop,'b09fa348085217e9b8c04465c5752cabfed0a3f4749538660c02329872740076')
check(ged,'93e0f3b0b631b82a9ba56d26c30681a87f4d4cccfd15d0c0f40693762e5c0189')
src=json.loads(osm.read_text(encoding='utf8'))['elements']
nodes={e['id']:((e['lon']-65.274283)*58918.784086,(58.04342-e['lat'])*111319.490793) for e in src if e['type']=='node'}
cell=s.box(-1069,-206,-769,94)
rows=[]
for e in src:
    t=e.get('tags',{})
    if e['type']=='node' and t.get('amenity')=='drinking_water' and cell.contains(s.Point(nodes[e['id']])):
        p=[nodes[e['id']]]
    elif e['type']=='way' and any(k in t for k in ('building','highway','natural')):
        p=[nodes[i] for i in e['nodes']]
        if not s.LineString(p).intersects(cell):continue
        if 'building' not in t:p=list(s.LineString(p).intersection(cell.buffer(10,join_style=2)).coords)
    else:continue
    rows.append(dict(id=e['id'],version=e['version'],edited=e['timestamp'],
        tags={k:v for k,v in t.items() if k in ('building','building:levels','addr:housenumber','highway','oneway','surface','smoothness','natural','amenity')},
        points=np.round(p,8).tolist()))
def write(name,d):
    (here/name).write_text(json.dumps(d,ensure_ascii=True,indent=1)+'\n',encoding='utf8',newline='\n')
write('osm.json',dict(credit='OpenStreetMap contributors, ODbL 1.0',objects=rows))
a=np.array(Image.open(terr)).astype(float)
h=a[:,:,0]*256+a[:,:,1]+a[:,:,2]/256-32768
codes=np.floor((h[163:182,104:123]-44)*65535/70)
assert np.array_equal(codes,np.array(Image.open(root/'tools/Q01/height_Q01.png')))
# Save native samples. The diagnostic sources keep their original grid transforms.
with rasterio.open(cop) as ds:
    assert ds.tags()['AREA_OR_POINT']=='Point'
    print(ds.transform)
    c=ds.read(1)
g=np.load(ged)
grids={}
for k,arr,c0,r0,dc,dr in [
    ('cop',c,(65.274283-65)*2400,(59-58.04342)*3600,2400/58918.784086,3600/111319.490793),
    ('ged',g,(65.274283+180.00125)*3600-431*2048-.5,(85.00125-58.04342)*3600-47*2048-.5,3600/58918.784086,3600/111319.490793)]:
    j=floor(r0-206*dr)-1;i=floor(c0-1069*dc)-1
    grids[k]=dict(c0=c0-i,r0=r0-j,dc=dc,dr=dr,data=arr[j:floor(r0+94*dr)+3,i:floor(c0-769*dc)+3].tolist())
grids['terr']=dict(row=178,col=119,data=h[178:196,119:137].tolist())
write('heights.json',grids)
print(len(rows),'objects, 361 exact Q01 codes')
