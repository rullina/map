"""Freeze a restricted, attributed OSM selection and a draft DSM grid before modeling."""
import csv, json, math, hashlib, sys
from pathlib import Path
from shapely.geometry import LineString, Polygon, box, Point
import rasterio
import numpy as np

base=Path(__file__).resolve().parent
doc=base.parents[1]/'docs/Q02'
def save(name,rows):
    with (doc/name).open('w',encoding='utf8',newline='') as f:
        csv.writer(f,lineterminator='\n').writerows(rows)
def read(path,sha):
    data=Path(path).read_bytes()
    assert hashlib.sha256(data).hexdigest()==sha
    return data
osm=read(sys.argv[1],'6611ab45a4e542d17ed7b6f91d69d8facaeaa835cc85e5ae75faedb2e34252f6')
read(sys.argv[2],'b09fa348085217e9b8c04465c5752cabfed0a3f4749538660c02329872740076')
data=json.loads(osm)['elements']
sx,sz=58918.784086,111319.490793
N={e['id']:[round((e['lon']-65.274283)*sx,7),round((58.04342-e['lat'])*sz,7)] for e in data if e['type']=='node'}
W={e['id']:e for e in data if e['type']=='way'}
cells={r['id']:box(*[int(r[k]) for k in ['xmin','zmin','xmax','zmax']]) for r in csv.DictReader((base.parents[1]/'map/cells.csv').open(encoding='utf-8-sig')) if r['id'] in ['Q01','Q02','Q03','Q08','Q09']}
def owner(p):
    return next(q for q,b in cells.items() if b.bounds[0]<=p[0]<b.bounds[2] and b.bounds[1]<=p[1]<b.bounds[3])
controls=[['node','control','X','Z','owner','image_dx','image_dz','distance_m','source']]
for j,label,u,v in [(586497390,'Rabochaya N',396,276),(586497380,'Rabochaya S',380,330),(1422751306,'Narodnaya N',634,347),(586497384,'Narodnaya S',620,397),(586497402,'Zavodskaya N',882,416),(586497399,'Zavodskaya S',862,468)]:
    x,z=N[j]
    dx=(65.2534-65.274283)*sx+(u-633.5)*.625-x
    dz=(58.04342-58.04485)*sz+(v-360)*.625-z
    controls.append([j,label,x,z,owner(N[j]),round(dx,1),round(dz,1),round(math.hypot(dx,dz),1),'G1 visual estimate'])
save('controls.csv',controls)
ways={}
segments=[['role','way','from_node','to_node','owner','X0','Z0','X1','Z1','length_m','width_est','scope']]
def route(i,name,a,b,width,scope='strip',cut=None):
    nodes=W[i]['nodes']
    pts=nodes[nodes.index(a):nodes.index(b)+1]
    line=LineString([N[j] for j in pts])
    if cut:
        from shapely.ops import substring
        line=substring(line,*cut)
    ways[name]=dict(id=i,points=list(line.coords),width=width,scope=scope)
    for q,area in cells.items():
        p=area.intersection(line)
        if p.length<.0001:continue
        segments.append([name,i,a,b,q,*p.coords[0],*p.coords[-1],round(p.length,5),width,scope])
route(245779802,'N1',1422751306,586497390,7.5)
route(132733471,'N2',586497402,1422751306,7.5)
route(132737938,'S1',586497380,586497384,7.5)
route(132737938,'S2',586497384,586497399,7.5)
route(128818929,'Walk',1643121560,1450344115,2.4)
route(95543832,'Zavodskaya',586497399,586497403,5.8,'junction',(0,55))
ways['Zavodskaya']['next_node']=N[586497403]
route(130410551,'ZavodskayaSouth',586497391,586497399,5,'junction',(-21,1e4))
route(93323493,'NarodnayaNorth',1422751306,1422751248,4.5,'junction',(0,38))
route(128848239,'Narodnaya',586497386,1422751306,4.5,'junction',(-57,1e4))
route(95543825,'Rabochaya',586497380,586497390,7.5,'junction')
route(132737931,'RabochayaNorth',586497390,586497416,7.5,'junction',(0,20))
route(46033693,'RabochayaSouth',586497383,586497380,6,'junction',(-20,1e4))
for i,name,a,b,w in [(132733471,'N_exit',586497405,586497402,7.5),(132737938,'S_exit',586497399,586497400,7.5),(128818929,'Walk_exit',1450344108,1643121560,2.4)]:
    route(i,name,a,b,w,'seam only',(-22,1e4) if a!=586497399 else (0,22))
# Stop at Zavodskaya. Use the next OSM node to establish the cross-boundary tangent.
assert 586497391 in W[130410551]['nodes'] and W[46033689]['tags']['surface']=='unpaved'
route(46033689,'Uritskogo',586497391,586497396,6,'east link',(0,55))
save('continuations.csv',segments)
front=[['way','house','owner','X_mean','Z_mean','area_m2','in_Q02_m2','level_tag','note']]
houses=[]
for i,e in W.items():
    t=e['tags']
    if 'building' not in t:continue
    pts=[N[j] for j in e['nodes'][:-1]]
    p=Polygon(pts)
    x,z=np.mean(pts,axis=0)
    if not -1387<x<-1076 or p.distance(LineString([(-1385,-202),(-1078,-112)]))>40:continue
    num=t.get('addr:housenumber','').replace(chr(1040),'A')
    houses.append(dict(id=i,points=pts,num=num,owner=owner((x,z))))
    front.append([i,num,owner((x,z)),round(x,4),round(z,4),round(p.area,3),round(p.intersection(cells['Q02']).area,3),t.get('building:levels',''),'unconfirmed number' if 'fixme' in t else ''])
save('ownership.csv',front)
lines={i:[N[j] for j in W[i]['nodes']] for i in (170179924,170179931,170179945,170179948,93257865,93257884,93323537,93323553)}
ids={w['id'] for w in ways.values()}|set(lines)|{h['id'] for h in houses}
versions={i:[W[i]['version'],W[i]['timestamp'],{k:v for k,v in W[i]['tags'].items() if k in ['oneway','surface','maxspeed','highway','natural','barrier']}] for i in sorted(ids)}
with rasterio.open(sys.argv[2]) as d:
    assert d.tags()['AREA_OR_POINT']=='Point'
    arr=d.read(1).astype(float)
    def sample(x,z):
        u,v=(~d.transform)*(65.274283+x/sx,58.04342-z/sz)
        u-=.5
        v-=.5
        c,r=int(u),int(v)
        u-=c
        v-=r
        h=(1-v)*((1-u)*arr[r,c]+u*arr[r,c+1])+v*((1-u)*arr[r+1,c]+u*arr[r+1,c+1])
        assert 50<h<110
        return round(h-44,6)
    grid=[[sample(x,z) for x in range(-1429,-1008,30)] for z in range(-296,125,30)]
out=dict(credit='Geodata © OpenStreetMap contributors, ODbL 1.0. Copernicus WorldDEM-30, see docs/Q02/SOURCES.md.',ways=ways,houses=houses,lines=lines,versions=versions,point55=N[2471716694],grid=grid)
(base/'strip.json').write_text(json.dumps(out,ensure_ascii=False,indent=1)+'\n',encoding='utf8')


from PIL import Image
read(sys.argv[3],'7a16d7d97a5a1283d4c8b64280572edab25f9e6c89542f6fd2224e0903e0a946')
rgb=np.asarray(Image.open(sys.argv[3]),dtype=float)
codes=np.floor(((rgb[:,:,0]*256+rgb[:,:,1]+rgb[:,:,2]/256)-32768-44)*65535/70).astype(int)
assert np.array_equal(codes[163:182,104:123],np.asarray(Image.open(base/'../Q01/height_Q01.png')))
(base/'native.json').write_text(json.dumps(codes[175:196,103:122].tolist())+'\n')
