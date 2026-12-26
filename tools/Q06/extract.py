"""Reduce the local public OSM snapshot and the two source rasters to Q06. No network."""
import hashlib,json,sys
from pathlib import Path
import numpy as np
from PIL import Image
from shapely.geometry import LineString,Polygon,Point,box
import rasterio

here=Path(__file__).resolve().parent
t,osm,cop,ged=map(Path,sys.argv[1:])
assert hashlib.sha256(t.read_bytes()).hexdigest()=='7a16d7d97a5a1283d4c8b64280572edab25f9e6c89542f6fd2224e0903e0a946'
assert hashlib.sha256(cop.read_bytes()).hexdigest()=='b09fa348085217e9b8c04465c5752cabfed0a3f4749538660c02329872740076'
r=np.asarray(Image.open(t),float)
raw=r[:,:,0]*256+r[:,:,1]+r[:,:,2]/256-32768
codes=np.floor((raw-44)*65535/70)
assert np.array_equal(codes[163:182,104:123],np.asarray(Image.open(here.parent/'Q01/height_Q01.png')))
with rasterio.open(cop) as ds:
    assert ds.tags()['AREA_OR_POINT']=='Point' and np.allclose(ds.xy(0,0),(65,59))
    heights=ds.read(1,window=((3415,3431),(600,620)))
    assert np.isfinite(heights).all() and 30<heights.min()<heights.max()<110
src=dict(terrarium=raw[146:169,104:123].tolist(),cop=heights.tolist(),buildings={},ways={},nodes={},yards={})
assert hashlib.sha256(ged.read_bytes()).hexdigest()=='93e0f3b0b631b82a9ba56d26c30681a87f4d4cccfd15d0c0f40693762e5c0189'
src['ged']=np.load(ged,allow_pickle=False)[764:778,218:241].tolist()
a=json.loads(osm.read_bytes())['elements']
xz={e['id']:[round((e['lon']-65.274283)*58918.784086,2),round((58.043420-e['lat'])*111319.490793,2)] for e in a if e['type']=='node'}
rawxz={e['id']:[(e['lon']-65.274283)*58918.784086,(58.043420-e['lat'])*111319.490793] for e in a if e['type']=='node'}
q=box(-1369,-806,-1069,-506)
for e in a:
    t=e.get('tags',{})
    i=e['id']
    row=dict(date=e['timestamp'],v=e['version'])
    if e['type']=='node' and q.contains(Point(xz[i])) and any(k in t for k in ('entrance','traffic_calming','highway')):
        src['nodes'][i]=dict(row,p=xz[i],kind='entrance' if 'entrance'in t else t.get('traffic_calming',t.get('highway')))
    if e['type']!='way':continue
    pts=[xz[n] for n in e['nodes']]
    row.update(p=pts)
    if 'highway'in t and LineString(pts).intersects(q.buffer(5)):
        src['ways'][i]=dict(row,raw=[rawxz[n] for n in e['nodes']],kind=t['highway'],surface=t.get('surface','unknown'),covered=t.get('covered')=='yes')
    elif 'building'in t and Polygon(pts).intersects(q.buffer(2)):
        x,z=np.mean(pts[:-1],axis=0)
        src['buildings'][i]=dict(row,owned=bool(-1369<=x<-1069 and -806<=z<-506),kind=t['building'],levels=t.get('building:levels'),doors=[n for n in e['nodes'][:-1] if src['nodes'].get(n,{}).get('kind')=='entrance'])
    elif (t.get('barrier')=='fence' or t.get('amenity')=='waste_disposal' or t.get('power')=='transformer') and LineString(pts).intersects(q):
        src['yards'][i]=dict(row,kind=t.get('barrier',t.get('amenity',t.get('power'))))
print('owned',sum(b['owned'] for b in src['buildings'].values()),'ways',len(src['ways']))
(here/'source.json').write_text(json.dumps(src,separators=(',',':'),sort_keys=True)+'\n')
