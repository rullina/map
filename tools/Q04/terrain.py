"""Local metres. north -Z. Preserve the diagonal and every edge kink."""
from pathlib import Path
import json,csv,math
import numpy as np
import shapely as s
from shapely.geometry import Polygon,Point,LineString,box
base=Path(__file__).resolve().parent
root=base.parents[1]
doc=root/'docs/Q04'
cache=root/'Assets/StreamingAssets/quarters'
data=json.loads((base/'grids.json').read_text())
osm=json.loads((base/'osm.json').read_text())
X,Z=-1069,-506
W=box(X,Z,X+300,Z+300)
sx,sz=58918.784086,111319.490793
def csvout(name,head,rows):
    with (doc/(name+'.csv')).open('w',encoding='utf8',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(head.split(','))
        w.writerows(rows)
def height(p,k='preview'):
    x,z=p
    g=data[k]
    u=(x-g['x'])/g['dx']
    v=(z-g['z'])/g['dz']
    i,j=math.floor(u),math.floor(v)
    r=g['h']
    if u==len(r[0])-1:i-=1
    if v==len(r)-1:j-=1
    assert 0<=j<len(r)-1 and 0<=i<len(r[0])-1,(p,k)
    a,b=r[j][i:i+2]
    c,d=r[j+1][i:i+2]
    u-=i
    v-=j
    return a+(b-a)*u+(c-a)*v+(max(0,u+v-1) if k in ['preview','t06'] else u*v)*(a+d-b-c)
g=data['preview']
g['h']=(44+np.array(g['code'])*70/65535).tolist()
data['t06']=dict(x=X,z=Z,dx=30,dz=30,h=[[height((x,z),'cop') for x in range(X,X+301,30)] for z in range(Z,Z+301,30)])
def facets(k='preview'):
    grid=data[k]
    for j in range(len(grid['h'])-1):
        for i in range(len(grid['h'][0])-1):
            a,b,c,d=[(grid['x']+(i+u)*grid['dx'],grid['z']+(j+v)*grid['dz']) for u,v in [(0,0),(1,0),(0,1),(1,1)]]
            for tri in [(a,b,c),(b,c,d)]:
                p=Polygon(tri)&W
                if p.area>1e-10:yield p
def Y(p):return height(p)-44
names={46033690:'Pushkina',46033695:'Proletarskaya',95543832:'Zavodskaya S',130410552:'Zavodskaya N',129834803:'Kuybysheva',129876268:'Kalinina S',168349910:'Kalinina N'}
widths={46033690:6.,46033695:6.,95543832:5.8,130410552:5.8,129834803:5.8,129876268:5.,168349910:4.5}
roads={}
houses={}
refs={}
fences={}
for r in osm:
    t=r['tags']
    i=r['id']
    if r['kind']=='node':continue
    if 'building' in t:
        x,z=np.mean(r['p'][:-1],axis=0)
        refs[i]=Polygon(r['p'])
        if X<=x<X+300 and Z<=z<Z+300:houses[i]=(refs[i],t)
    if 'barrier' in t:fences[i]=LineString(r['p'])&W
    if 'highway' not in t:continue
    line=LineString(r['p'])
    l=line&W
    if l.length==0:continue
    h=t['highway']
    tag=t.get('surface','unknown')
    mat={'sand':'sand_road','unpaved':'gravel_road','compacted':'q04_compacted'}.get(tag,'sidewalk_grey' if h in ('steps','footway') else 'unpaved_estimate')
    roads[i]=(line,l,widths.get(i,3.5 if h=='service' else 1.7),tag,mat,names.get(i,h))
edges={a:(LineString(points),q) for a,q,points in [('N','Q05',[(X,Z),(X+300,Z)]),('E','Q15',[(X+300,Z),(X+300,Z+300)]),('S','Q03',[(X,Z+300),(X+300,Z+300)]),('W','Q01',[(X,Z),(X,Z+300)])]}
def borders(k):
    pts=s.get_coordinates(list(facets(k)))
    for side,(e,_) in edges.items():
        offsets=set(range(301))
        for p in pts:
            if e.distance(Point(p))<1e-7:
                d=e.project(Point(p))
                if abs(round(d)-d)>.0001:offsets.add(round(d,7))
        for d in sorted(offsets):
            p=e.interpolate(d).coords[0]
            yield [side,d,*p,round(height(p,k)-44,7)]
def exits():
    for side,(edge,q) in edges.items():
        for i,(_,l,w,t,m,n) in roads.items():
            for a in s.get_parts(l&edge):
                if a.is_empty:continue
                x,z=a.coords[0]
                b=l.interpolate(.01 if l.project(a)<.001 else l.length-.01)
                y=round(Y((x,z)),6)
                yield [side,q,i,n,round(x,6),round(z,6),round(58.04342-z/sz,8),round(65.274283+x/sx,8),y,y,round(math.degrees(math.atan2(x-b.x,b.y-z))%360,4),w,t]
def route(i,l):
    a,b=l.coords[0],l.coords[-1]
    return s.reverse(l) if (a[1]>b[1] if i in (46033695,95543832,130410552) else a[0]>b[0]) else l
def reports():
    for k,file in [('preview','border_heights'),('t06','copernicus_edges')]:
        csvout(file,'side,m from west or north edge,X,Z,ground Y',borders(k))
    csvout('seams','edge,neighbor,way,name,x,z,lat,lon,ground Y,surface Y,outward azimuth degrees,estimated width m,surface OSM',exits())
    rows=[]
    peaks=[]
    for i,(_,line,w,tag,mat,label) in roads.items():
        l=route(i,line)
        ss=list(range(math.ceil(l.length)))+[l.length]
        pp=[l.interpolate(d).coords[0] for d in ss]
        for k in ('preview','ged','cop','skadi','t06'):
            hh=[height(p,k) for p in pp]
            for j,((x,z),d,h) in enumerate(zip(pp,ss,hh)):
                rows.append([i,label,k,round(d,5),round(x,5),round(z,5),round(h,5)]+[round(hh[j+r]-h,5) if j+r<len(ss) and d+r<=l.length else '' for r in (10,25,50)])
            for dist in (10,25,50):
                candidates=[(abs(hh[j+dist]-h),j,hh[j+dist]-h) for j,h in enumerate(hh) if j+dist<=l.length]
                if not candidates:continue
                _,j,dh=max(candidates)
                peaks.append([i,label,k,round(l.length,3),round(hh[-1]-hh[0],3),round(min(hh),3),round(max(hh),3),dist,j,round(dh,3),round(100*dh/dist,3),*[round(a,3) for a in pp[j]]])
    csvout('profiles','way,name,source,station_m,X,Z,H,delta10,delta25,delta50',rows)
    csvout('slopes','way,name,source,length,total_delta,min_H,max_H,span_m,start,delta_H,percent,start_X,start_Z',peaks)
if __name__=='__main__':reports()
