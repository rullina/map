"""Freeze minimal attributed public inputs. Run manually with local source files."""
from pathlib import Path
import json,sys,hashlib,gzip,math
import numpy as np
from PIL import Image
from shapely.geometry import box,LineString,Polygon
base=Path(__file__).parent
folder=Path(sys.argv[1])
win=box(-1069,-506,-769,-206)
records=json.loads((folder/'osm.json').read_text(encoding='utf8'))['elements']
sx,sz=58918.784086,111319.490793
points={a['id']:[round((a['lon']-65.274283)*sx,6),round((58.043420-a['lat'])*sz,6)] for a in records if a['type']=='node'}
items=[]
for a in records:
    t=a.get('tags',{})
    if not t:continue
    if a['type']=='node':
        if not any(k in t for k in ('building','entrance','man_made','barrier')):continue
        x,z=points[a['id']]
        if not (-1075<=x<-760 and -535<=z<-200):continue
        ps=[points[a['id']]]
    elif a['type']=='way':
        if not any(k in t for k in ('building','highway','barrier','landuse')):continue
        ps=[points[n] for n in a['nodes']]
        shape=(Polygon if 'building' in t or 'landuse' in t else LineString)(ps)
        if not shape.intersects(win.buffer(5)):continue
    else:continue
    tags={k:v for k,v in t.items() if k in ('building','building:levels','addr:housenumber','highway','surface','roof:shape','barrier','incline','entrance','landuse','construction','man_made','pump','start_date','building:colour')}
    items.append(dict(id=a['id'],kind=a['type'],version=a['version'],edited=a['timestamp'],tags=tags,p=ps))
(base/'osm.json').write_text(json.dumps(items,indent=1)+'\n')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
cop=Path(sys.argv[2])
hashes={p.name:sha(p) for p in [cop,folder/'terr.png',folder/'srtm.gz',folder/'osm.json',folder/'gedtm.npy']}
assert hashes['terr.png']=='7a16d7d97a5a1283d4c8b64280572edab25f9e6c89542f6fd2224e0903e0a946'
assert hashes[cop.name]=='b09fa348085217e9b8c04465c5752cabfed0a3f4749538660c02329872740076'
t=np.asarray(Image.open(folder/'terr.png')).astype(float)
codes=np.floor((t[:,:,0]*256+t[:,:,1]+t[:,:,2]/256-32768-44)*65535/70).astype(int)
assert (codes[163:182,104:123]==np.asarray(Image.open(base.parent/'Q01/height_Q01.png'))).all()
grid=json.loads((base.parent/'Q01/grid.json').read_text())
def patch(a,col,row,c0,r0,dx,dz):
    return dict(x=(c0+col*dx-65.274283)*sx,z=(58.043420-r0+row*dz)*sz,dx=dx*sx,dz=dz*sz,h=a[row:row+17,col:col+27].tolist())
data=dict(sha256=hashes,preview=dict(x=grid['min_x']+15*grid['dx'],z=grid['min_z'],dx=grid['dx'],dz=grid['dz'],code=codes[163:182,119:137].tolist()),
    cop=patch(np.asarray(Image.open(cop)),612,3424,65,59,1/2400,1/3600),
    ged=patch(np.load(folder/'gedtm.npy'),234,772,-180.00125+(431*2048+.5)/3600,85.00125-(47*2048+.5)/3600,1/3600,1/3600),
    skadi=patch(np.frombuffer(gzip.decompress((folder/'srtm.gz').read_bytes()),'>i2').reshape(3601,3601),919,3424,65,59,1/3600,1/3600))
for k in ('cop','ged','skadi'):
    g=data[k]
    print(k,g['x'],g['z'],np.min(g['h']),np.max(g['h']))
(base/'grids.json').write_text(json.dumps(data,indent=1)+'\n')
