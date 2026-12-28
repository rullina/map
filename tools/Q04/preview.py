"""Offline desktop WebGL review using the exported Q01M mesh."""
from check import *
import base64
mf=assemble.validate(['Q04'])['Q04']['manifest']
chunks=[]
for spec in mf['modules']:
    data_out=[]
    for m,tr in read(cache/spec['cache'],spec['origin_world']):
        norm=np.cross(tr[:,1]-tr[:,0],tr[:,2]-tr[:,0])
        norm/=np.linalg.norm(norm,axis=1)[:,None]
        rgb=np.array(list(bytes.fromhex(palette[m])))/255
        shade=(.79+.32*np.maximum(0,norm@np.array([-.48,.81,.34])))[:,None]
        colors=np.repeat((rgb*shade)[:,None,:],3,axis=1)
        data_out.append(np.concatenate([tr-np.array([-919,34,-356]),colors],axis=2).astype('<f4').tobytes())
    chunks.append(base64.b64encode(b''.join(data_out)).decode())
profiles={}
for i in (46033695,129876268,168349910,129834803,46033690,130410552,95543832):
    line=route(i,roads[i][1])
    pp=[line.interpolate(x).coords[0] for x in list(range(math.ceil(line.length)))+[line.length]]
    profiles[names[i]]=dict(pos=[[round(a+919,5),round(Y((a,b))-34,5),round(b+356,5)] for a,b in pp],
        curves=[[round(height(p,k),4) for p in pp] for k in ['preview','ged','cop','skadi']],length=round(line.length,3))
views={}
sector=[]
for j in range(3):
    for i in range(3):
        key='ABC'[i]+str(j+1)
        x,z=X+100*i,Z+100*j
        win=box(x,z,x+100,z+100)
        axes=[(idx,route(idx,r[1])&win) for idx,r in roads.items() if idx in names and r[1].intersects(win)]
        idx,l=max(axes,key=lambda a:a[1].length)
        p=l.interpolate(.18,normalized=True).coords[0]
        q=l.interpolate(.27,normalized=True).coords[0]
        az=math.degrees(math.atan2(q[0]-p[0],p[1]-q[1]))%360
        views[key]=[[x+50+919,140,z+50+356,0,-90,120],[p[0]+919,Y(p)+1.72-34,p[1]+356,az,0,0]]
        heights=[Y(v)+44 for f in facets() if f.intersects(win) for v in s.get_coordinates(f&win)]
        sector.append([key,x+50,z+50,round(min(heights),3),round(max(heights),3),names[idx],*[round(a,4) for a in (p[0],Y(p)+1.72,p[1],az)],sum(win.contains(Point(np.mean(r['p'][:-1],axis=0))) for r in osm if r['id'] in houses)])
csvout('sectors','sector,plan_X,plan_Z,min_H,max_H,eye_axis,eye_X,eye_Y,eye_Z,heading,centers',sector)
html=(base/'viewer.html').read_text(encoding='utf8').replace('DATA_MESH',json.dumps(chunks)).replace('DATA_PROFILE',json.dumps(profiles)).replace('DATA_VIEWS',json.dumps(views))
Path(sys.argv[1]).write_text(html,encoding='utf8')
