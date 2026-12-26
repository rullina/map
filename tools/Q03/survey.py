"""Q03 source grids, metric profiles and exit measurements. Run from the repository root."""
import csv, json, math
from pathlib import Path
import numpy as np
import shapely as s

here=Path(__file__).resolve().parent
root=here.parents[1]
doc=root/'docs/Q03'
cache=root/'Assets/StreamingAssets/quarters'
def load(path):
    return json.loads(path.read_text(encoding='utf8'))
def save(path,obj):
    path.write_text(json.dumps(obj,indent=1)+'\n',encoding='utf8',newline='\n')
def table(name,head,rows):
    with (doc/name).open('w',encoding='utf8',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(head.split(','))
        for row in rows:w.writerow([round(float(v),8) if isinstance(v,(float,np.floating)) else v for v in row])
def sector(x,z):
    return 'ABC'[min(2,int((x+1069)//100))]+str(1+min(2,int((z+206)//100)))
x0,z0,x1,z1=-1069,-206,-769,94
cell=s.box(x0,z0,x1,z1)
origin=np.array([-919.,37.,-56.])
obj={e['id']:e for e in load(here/'osm.json')['objects']}
ways={k:s.LineString(e['points']) for k,e in obj.items() if 'highway' in e['tags']}
lines={k:l.intersection(cell) for k,l in ways.items()}
names=dict(zip(sorted(ways),['Gagarina','Uritskogo','Pushkina','Proletarskaya','Zavodskaya','Median walk','Gagarina link','Kirova W','Kirova E','Service','Impassable footway']))
width=dict(zip(sorted(ways),[5,6,6,6,5.8,2.4,5.0,7.5,7.5,3.5,1.4]))
surface={k:obj[k]['tags'].get('surface','unknown') for k in ways}
grids=load(here/'heights.json')
g=load(root/'tools/Q01/grid.json')
dx,dz=g['dx'],g['dz']
tx,tz=g['min_x']+(grids['terr']['col']-104)*dx,g['min_z']+(grids['terr']['row']-163)*dz
a=np.floor((np.array(grids['terr']['data'])-44)*65535/70)*70/65535
def sample(b,c,r,tri):
    i,j=math.floor(c),math.floor(r)
    u,v=c-i,r-j
    p,q=b[j][i:i+2]
    m,n=b[j+1][i:i+2]
    if not tri:return (p*(1-u)+q*u)*(1-v)+(m*(1-u)+n*u)*v
    return p+(q-p)*u+(m-p)*v if u+v<=1 else n+(m-n)*(1-u)+(q-n)*(1-v)
def Y(x,z):
    return sample(a,(x-tx)/dx,(z-tz)/dz,True)
def diag(x,z,key):
    d=grids[key]
    return sample(d['data'],d['c0']+x*d['dc'],d['r0']+z*d['dr'],False)
def gridtri():
    for r in range(len(a)-1):
        for c in range(len(a[0])-1):
            x,z=tx+c*dx,tz+r*dz
            p,q,m,n=(x,z),(x+dx,z),(x,z+dz),(x+dx,z+dz)
            for tri in (s.Polygon([p,q,m]),s.Polygon([n,m,q])):
                t=cell.intersection(tri)
                if t.area>0:yield t
sides=dict(N=((-1069,-206),(1,0),'Q04'),W=((-1069,-206),(0,1),'Q02'),S=((-1069,94),(1,0),'Q12'),E=((-769,-206),(0,1),'Q14'))
def border():
    edges=[];exits=[];other=[]
    for side,(pt,dr,neighbor) in sides.items():
        start=np.array(pt);d=np.array(dr)
        edge=s.LineString([start,start+d*300])
        knots=set(range(301))
        for t in gridtri():
            for v in s.get_coordinates(t.intersection(edge)):
                b=round(edge.project(s.Point(v)),8)
                if min(abs(b-i) for i in knots)>.0001:knots.add(b)
        for b in sorted(knots):
            x,z=start+d*b
            edges.append((side,b,x,z,Y(x,z)))
        for b in range(301):
            x,z=start+d*b
            other.append((side,b,x,z,sample(c30,min((x-x0)/30,9.999999999),min((z-z0)/30,9.999999999),True)-44))
        for k,l in lines.items():
            for i in (0,-1):
                x,z=l.coords[i]
                if edge.distance(s.Point(x,z))>1e-7:continue
                u,v=l.coords[1 if i==0 else -2]
                az=math.degrees(math.atan2(x-u,v-z))%360
                exits.append((side,neighbor,k,names[k],x,z,58.04342-z/111319.490793,65.274283+x/58918.784086,Y(x,z),Y(x,z),az,width[k],surface[k]))
    for name,rows in [('border_heights',edges),('cop30_border',other)]:table(name+'.csv','side,m from west or north edge,X,Z,ground Y',rows)
    table('seams.csv','edge,neighbor,way,name,x,z,lat,lon,ground Y,surface Y,outward azimuth deg,estimated width m,surface OSM',exits)
    print(len(edges),'samples',len(exits),'exits')
c30=[[diag(x,z,'cop') for x in range(x0,x1+1,30)] for z in range(z0,z1+1,30)]
def heights(x,z):return [Y(x,z)+44,diag(x,z,'cop'),diag(x,z,'ged')]
def measurements():
    border()
    data=[];peaks=[];results=[]
    for k,line in lines.items():
        def row(b):
            x,z=line.interpolate(b).coords[0]
            return [x,z,*heights(x,z)]
        values=np.array([row(i) for i in [*range(math.ceil(line.length)),line.length]])
        results.append((k,names[k],line.length,*values[0,2:],*values[-1,2:],*values[:,2:].min(0),*values[:,2:].max(0)))
        for i,(x,z,h,c,m) in enumerate(values):
            data.append([k,names[k],min(i,line.length),x,z,h,c,m,c-h,m-h])
        for span in (10,25,50):
            if line.length<span:continue
            starts=[*range(math.ceil(line.length-span)),line.length-span]
            diffs=np.array([np.subtract(row(i+span),row(i))[2:] for i in starts])
            for j,key in enumerate(('preview','cop','ged')):
                i=abs(diffs[:,j]).argmax();b=starts[i]
                peaks.append([k,names[k],span,key,b,*row(b)[:2],*row(b+span)[:2],*diffs[i],100*diffs[i,j]/span])
    table('profiles.csv','way,name,chainage_m,X,Z,preview_H,cop_H,ged_H,cop_minus_preview,ged_minus_preview',data)
    table('grades.csv','way,name,span_m,peak_source,start_m,X0,Z0,X1,Z1,preview_delta,cop_delta,ged_delta,peak_percent',peaks)
    table('roads.csv','way,name,length_m,'+','.join(t+'_'+k for t in ['start','end','min','max'] for k in ['preview','cop','ged']),results)
    table('cop30.csv','X,Z,cop_H,preview_H,ged_H',[(x,z,diag(x,z,'cop'),44+Y(x,z),diag(x,z,'ged')) for z in range(z0,z1+1,30) for x in range(x0,x1+1,30)])
    p=np.array([(*v,*heights(*v)) for t in gridtri() for v in t.exterior.coords])
    print('preview extrema',p[p[:,2].argmin()],p[p[:,2].argmax()])
    print('length',sum(l.length for l in lines.values()))
    for r in peaks:
        if r[3]=='preview' and (r[0] in [132733471,132737938] or r[2]==25):print(r[1],r[2],np.round(r[4:],3))
    controls=[]
    for k,j,u,v in [(46033695,46033690,546,24),(46033695,132733471,447,360),(46033695,128818929,431,414),(46033695,132737938,417,467),(46033695,46033689,320,806),(46033683,132737938,879,599)]:
        x,z=lines[k].intersection(lines[j]).coords[0]
        xx,zz=x0+(u+.5)/3,z0+(v+.5)/3
        controls.append([names[k],names[j],u,v,x,z,xx,zz,xx-x,zz-z,math.hypot(xx-x,zz-z)])
    table('control.csv','road,cross,u,v,osm_X,osm_Z,approx_X,approx_Z,dX,dZ,distance_m',controls)
if __name__=='__main__': measurements()
