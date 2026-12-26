"""Q06 common-source preview and independent DSM diagnostics. X east, Z south."""
import csv,json,math
from pathlib import Path
import numpy as np
from shapely.geometry import Polygon,LineString,Point,box
from shapely.ops import linemerge
from shapely import get_parts

here=Path(__file__).resolve().parent
root=here.parents[1]
docs=root/'docs/Q06'
out=root/'Assets/StreamingAssets/quarters'
data=json.loads((here/'source.json').read_text())
G=json.loads((here.parent/'Q01/grid.json').read_text())
dx,dz=G['dx'],G['dz']
x0,z0=G['min_x'],G['min_z']-17*dz
grid=np.floor((np.array(data['terrarium'])-44)*65535/70)*70/65535
dsm=np.array(data['cop'])
dtm=np.array(data['ged'])
def ged(p):
    lat,lon=coords(p)
    return sample(dtm,(lon+180.00125)*3600-431*2048-.5-218,(85.00125-lat)*3600-47*2048-.5-764,False)-44
Q=box(-1369,-806,-1069,-506)
O=np.array([-1219,28,-656])
ways={int(i):w for i,w in data['ways'].items()}
lines={i:LineString(w['p']) for i,w in ways.items()}
houses={int(i):Polygon(b['p']) for i,b in data['buildings'].items() if b['owned']}
neighbors=dict(N='Q19',S='Q01',W='Q07',E='Q05')
edges={s:LineString([a,b]) for s,a,b in [('N',(-1369,-806),(-1069,-806)),('S',(-1369,-506),(-1069,-506)),('W',(-1369,-806),(-1369,-506)),('E',(-1069,-806),(-1069,-506))]}
streets={'Rabochaya':[132737931,135291612,172869993,172869994],'Narodnaya':[93323493],
         '9 January':[129834809,370735034,231316188,370735035,231316186],
         'Kalinina passage':[128971244],'Kalinina':[168349910],
         'West walk':[129101940,274900720,274900724],'East walk':[129125296],
         'A1 service road':[132993883]}
def coords(p):
    return 58.043420-p[1]/111319.490793,65.274283+p[0]/58918.784086
def sample(a,i,j,tri=True):
    m,n=math.floor(i),math.floor(j)
    assert 0<=m<a.shape[1]-1 and 0<=n<a.shape[0]-1,(i,j)
    u,v=i-m,j-n
    A,B,C,D=a[n:n+2,m:m+2].flat
    return A+(B-A)*u+(C-A)*v+(max(0,u+v-1) if tri else u*v)*(A+D-B-C)
def H(p):return sample(grid,(p[0]-x0)/dx,(p[1]-z0)/dz)
def cop(p):
    lat,lon=coords(p)
    return sample(dsm,(lon-65)*2400-600,(59-lat)*3600-3415,False)-44
def native(step=None):
    for m in range(grid.shape[1]-1 if step is None else 10):
        for n in range(grid.shape[0]-1 if step is None else 10):
            x,z,w,h=(x0+m*dx,z0+n*dz,dx,dz) if step is None else (-1369+step*m,-806+step*n,step,step)
            for c in [(x,z),(x+w,z+h)]:
                p=Polygon([c,(x+w,z),(x,z+h)]).intersection(Q)
                if p.area>0:yield p
def width(i):
    return {129101940:1.7,93323493:4.5,168349910:4.5,129876268:5,128971244:4.5,231316186:5}.get(i,
        dict(secondary=7.5,residential=6,service=3.6,steps=1.7,footway=1.7)[ways[i]['kind']])
def material(i):
    w=ways[i]
    if w['kind'] in ['footway','steps']:return 'sidewalk_grey'
    if w['kind']=='secondary':return 'paving_asphalt'
    return {'asphalt':'paving_asphalt','concrete:plates':'q6_slab','unpaved':'gravel_road'}.get(w['surface'],'unpaved_estimate')
def write(path,header,rows):
    with (docs/path).open('w',encoding='utf8',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(header.split(','))
        w.writerows(rows)
def route(name):
    seg=[lines[i].intersection(Q) for i in streets[name]]
    l=linemerge(seg) if len(seg)>1 else seg[0]
    assert l.geom_type=='LineString',name
    axis=1 if name in ('Rabochaya','Narodnaya','West walk','East walk') else 0
    return l.reverse() if (l.coords[0][axis]<l.coords[-1][axis])==bool(axis) else l
def sector(p):return 'ABC'[min(2,int((p[0]+1369)//100))]+str(1+min(2,int((p[1]+806)//100)))
def profiles():
    for diagnostic in [False,True]:
        draft=np.array([[cop((-1369+i*30,-806+j*30)) for i in range(11)] for j in range(11)])
        def coarse(p):
            return sample(draft,min(10-1e-12,(p[0]+1369)/30),min(10-1e-12,(p[1]+806)/30))
        f=coarse if diagnostic else H
        assert abs(sum(t.area for t in native(30 if diagnostic else None))-Q.area)<1e-6
        nodes=[p for t in native(30 if diagnostic else None) for p in t.exterior.coords]
        rows=[]
        for side,l in edges.items():
            knots=set(range(301))|{round(l.project(Point(p)),7) for p in nodes if l.distance(Point(p))<1e-7}
            for d in sorted(knots):
                if 0<abs(d-round(d))<1e-4:continue
                p=l.interpolate(d).coords[0]
                rows.append([side,d,*p,round(f(p),7)])
        write('cop_border.csv' if diagnostic else 'border_heights.csv','side,m from west or north edge,X,Z,ground Y',rows)
        write('cop_south.csv' if diagnostic else 'south.csv','side,m from west or north edge,X,Z,ground Y',[r for r in rows if r[0]=='S'])
    exits=[]
    for side,l in edges.items():
        for i,b in lines.items():
            for pt in get_parts(b.intersection(l)):
                if pt.is_empty:continue
                assert pt.geom_type=='Point', (side,i)
                p=pt.coords[0]
                v=np.subtract(b.interpolate(b.project(pt)+.01).coords[0],b.interpolate(b.project(pt)-.01).coords[0])
                if np.dot(v,dict(N=(0,-1),S=(0,1),W=(-1,0),E=(1,0))[side])<0:v=-v
                name=next((k for k,r in streets.items() if i in r),ways[i]['kind'])
                exits.append([side,neighbors[side],i,name,*np.round(p,6),*np.round(coords(p),8),round(H(p),6),round(H(p),6),round(math.degrees(math.atan2(v[0],-v[1]))%360,4),width(i),ways[i]['surface']])
    write('seams.csv','edge,neighbor,way,name,x,z,lat,lon,ground Y,surface Y,outward azimuth °,estimated width m,surface OSM',exits)
    rows=[];peaks=[]
    for name in streets:
        l=route(name)
        def point(d): return l.interpolate(d).coords[0]
        def y(d):return [H(point(d))+44,cop(point(d))+44,ged(point(d))+44]
        samples=list(range(math.ceil(l.length)))+[l.length]
        for d in samples:
            s=y(d)
            rows.append([name,*np.round([d,*point(d),*s,s[1]-s[0]],5)]+[round(y(d+w)[j]-s[j],5) if d+w<=l.length else '' for w in (10,25,50) for j in range(3)])
        for w in (10,25,50):
            vals=[(H(point(d+w))-H(point(d)),d) for d in samples if d+w<=l.length]
            if not vals:continue
            for kind,(v,d) in zip(['min','max'],[min(vals),max(vals)]):
                peaks.append([name,kind,w,d,*np.round([*point(d),*point(d+w),v,v*100/w,cop(point(d+w))-cop(point(d)),ged(point(d+w))-ged(point(d))],4)])
        print(name,round(l.length,2),np.round(y(0),2),np.round(y(l.length),2))
    write('profiles.csv','route,station,X,Z,H_preview,H_CopDSM,H_GEDTM,Cop_minus_preview,dH10,dCop10,dGED10,dH25,dCop25,dGED25,dH50,dCop50,dGED50',rows)
    write('grades.csv','route,extreme,run,start,X0,Z0,X1,Z1,rise,percent,DSM_rise,GED_rise',peaks)
if __name__=='__main__':profiles()
