"""Embed the exported cache and profiles in one offline desktop inspector."""
from validate import *
import base64
from shapely.ops import nearest_points
m=json.loads((out/'q06_override.json').read_text())
def pack(b):
    items=[]
    for k,t,rgb in read(b):
        n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
        n/=np.linalg.norm(n,axis=1)[:,None]
        c=np.clip(np.array(rgb)*(0.68+np.maximum(0,n@[-.54,.77,.34])[:,None]*.49),0,255).astype('u4')
        col=(255<<24)+(c[:,2]<<16)+(c[:,1]<<8)+c[:,0]
        items.append(np.column_stack([(t-O).reshape(-1,9).astype('<f4'),col.view('<f4')]))
    return base64.b64encode(np.concatenate(items).tobytes()).decode()
layers=[pack(b) for b in m['modules']]
routes={}
for row in list(csv.reader((docs/'profiles.csv').open()))[1:]:
    routes.setdefault(row[0],[]).append([round(float(v),4) for v in row[1:7]])
sectors={}
for i in range(3):
    for j in range(3):
        center=(-1319+100*i,-756+100*j)
        cellbox=box(center[0]-49,center[1]-49,center[0]+49,center[1]+49)
        l=max((l.intersection(cellbox) for l in lines.values()),key=lambda g:g.length)
        p=l.interpolate(.48,normalized=True).coords[0]
        q=l.interpolate(.50,normalized=True).coords[0]
        a=math.degrees(math.atan2(q[0]-p[0],p[1]-q[1]))%360
        sectors[sector(center)]=[list(center),[p[0],H(p)+1.72,p[1],a]]
dest=Path(sys.argv[1])
dest.mkdir(exist_ok=True,parents=True)
html=(here/'view.html').read_text(encoding='utf8')
for k,v in [('LAYERS',layers),('ROUTES',routes),('SECTORS',sectors)]:html=html.replace('@@'+k+'@@',json.dumps(v,separators=(',',':')))
(dest/'Q06.html').write_text(html,encoding='utf8')
write('cameras.csv','sector,cx,cz,eye_X,eye_Y,eye_Z,azimuth',[[k,*s,*p] for k,(s,p) in sorted(sectors.items())])
with (dest/'Copernicus-diagnostic.obj').open('w') as f:
    f.write('# Q06 diagnostic only. X mirrored for OBJ. Y = DSM EGM2008 - 44. Metres.\n')
    for j,t in enumerate(native(30)):
        for p in list(sh.geometry.polygon.orient(t).exterior.coords)[:3]:
            print('v',-p[0],cop(p),p[1],file=f)
        print('f',3*j+1,3*j+2,3*j+3,file=f)
