"""Tavda Kirova street draft. Default writes Q02 only. --review DIR writes both blocks outside Assets."""
import argparse, csv, hashlib, json, math, random, struct, uuid
from collections import defaultdict
from pathlib import Path
import numpy as np
import shapely as sh
from shapely.geometry import Polygon, Point, LineString, box
from shapely.ops import substring

BASE=Path(__file__).resolve().parent
ROOT=BASE.parents[1]
DOC=ROOT/'docs/Q02'
ASSETS=ROOT/'Assets/StreamingAssets/quarters'
DATA=json.loads((BASE/'strip.json').read_text(encoding='utf8'))
WAYS=DATA['ways']
info=json.loads((BASE/'../Q01/grid.json').read_text())
dx,dz=info['dx'],info['dz']
X0,Z0=info['min_x']-dx,info['min_z']+12*dz
GRID=np.array(json.loads((BASE/'native.json').read_text()))*70./65535
PAL=dict(x.split() for x in (ROOT/'tools/Q01/palette.txt').read_text().splitlines() if x.strip())
PAL.update(k_wall='71513e',k_blue='528ba3',k_roof='2f7793',k_timber='654b3c',k_board='918675',
           k_curb='a8a494',k_wire='35363a',k_lamp='d4dae0',k_lens='2b3033',k_picket='e4dece',
           k_rust='843d36',k_grey='75716a',paint_ochre='edc235',paint_patch='585754',
           paint_dirt='a69072',k_sign='eeeeea',k_yellow='ffba25',k_birch='ddd8c4',k_stone='777570')
O=np.array([-1219.,35.,-156.])
TILE=box(-1369,-206,-1069,94)
def H(x,z):
    u,v=(x-X0)/dx,(z-Z0)/dz
    i,j=math.floor(u),math.floor(v)
    u,v=u-i,v-j
    a,b=GRID[j][i:i+2]
    c,d=GRID[j+1][i:i+2]
    return a*(1-u-v)+u*b+v*c if u+v<=1 else d*(u+v-1)+(1-u)*c+(1-v)*b

def pos(p,dh=0):
    x,z=p
    return np.array([x,H(x,z)+dh,z])
def line(k):return LineString(WAYS[k]['points'])
def district_line(k):return LineString(WAYS[k].get('district_points',WAYS[k]['points']))
def unit(v):return v/np.linalg.norm(v)
def frame(l,s):
    p=np.array(l.interpolate(s).coords[0])
    d=unit(np.array(l.interpolate(min(l.length,s+.05)).coords[0])-np.array(l.interpolate(max(0,s-.05)).coords[0]))
    return p,d,np.array([-d[1],d[0]])
def xyz(v):return np.array([v[0],0,v[1]])
UP=np.array([0.,1.,0.])
def polys(g):
    if g.is_empty:return
    if g.geom_type=='Polygon':
        if g.area>1e-8:yield g
    elif hasattr(g,'geoms'):
        for part in g.geoms:yield from polys(part)
def facets(g):
    for p in polys(g):
        for tri in sh.constrained_delaunay_triangles(p).geoms:
            yield np.array(tri.exterior.coords[:3])
def writecsv(path,rows):
    with path.open('w',encoding='utf8',newline='') as f:csv.writer(f,lineterminator='\n').writerows(rows)
def planes(bounds):
    for i in range(len(GRID[0])-1):
        for j in range(len(GRID)-1):
            x,z=X0+dx*i,Z0+dz*j
            if not bounds.intersects(box(x,z,x+dx,z+dz)):continue
            a,b,c,d=(x,z),(x+dx,z),(x,z+dz),(x+dx,z+dz)
            for pts in [(a,c,b),(b,c,d)]:
                for p in polys(Polygon(pts).intersection(bounds)):yield p

class Scene:
    def __init__(self,review):
        self.review=review
        self.bounds=box(-1410,-254,-1058,-56) if review else TILE
        self.mesh=defaultdict(lambda:defaultdict(list))
        self.planes=list(planes(self.bounds))
        self.random=random.Random(20240920)
        self.houses=[h for h in DATA['houses'] if review or h['owner']=='Q02']
        self.inventory=[['module','source','role','x','z','height_m','status']]
    def tri(self,layer,mat,pts,out):
        a,b,c=pts
        n=np.cross(b-a,c-a)
        if np.linalg.norm(n)<1e-8:return
        if n@out<0:b,c=c,b
        self.mesh[layer][mat].append([a,b,c])
    def quad(self,l,m,a,b,c,d,n):
        self.tri(l,m,(a,b,c),n)
        self.tri(l,m,(a,c,d),n)
    def beam(self,l,m,a,b,w,h=None):
        d=unit(b-a)
        x=unit(np.cross(d,UP if abs(d[1])<.99 else [1,0,0]))*w/2
        y=unit(np.cross(d,x))*(h or w)/2
        mid=(a+b)/2
        for s in (() if m=='k_curb' else (a,b)):
            self.quad(l,m,s-x-y,s+x-y,s+x+y,s-x+y,s-mid)
        for u,v in [(x,y),(-x,y),(y,x),(-y,x)]:
            self.quad(l,m,a+u-v,b+u-v,b+u+v,a+u+v,u)
    def owns(self,p,margin=0):
        a,b,c,d=self.bounds.bounds
        return a+margin<=p[0]<c-margin and b+margin<=p[1]<d-margin
    def record(self,l,id,role,p,h,kind='illustrative'):
        self.inventory.append([l,id,role,*np.round(p,4),round(h,3),kind])
    def drape(self,g,m,layer='optional',dh=.016):
        for plane in self.planes:
            if plane.intersects(g):
                for t in facets(g.intersection(plane)):
                    self.tri(layer,m,[pos(p,dh) for p in t],UP)
    def ground(self):
        groups=defaultdict(list)
        for k,w in WAYS.items():
            if self.review and w['scope'] in ('seam only','east link','district link'):continue
            m='sidewalk_grey' if k.startswith('Walk') else ('paving_asphalt' if k[0:2] in ('N1','N2','S1','S2') or k in ('N_exit','S_exit') or k.startswith('Rabochaya') else 'unpaved_estimate')
            if k=='Zavodskaya' and not self.review:
                # Its near-parallel approach needs the full tangent before clipping the ribbon.
                full=LineString([*w['points'][:-1],w['next_node']])
                groups[m].append(full.buffer(w['width']/2,cap_style='round',join_style='round'))
            elif k in ('Uritskogo','Sverdlova'):
                # Preserve the full tangent beyond Q02 before clipping at the cell limits.
                groups['gravel_road'].append(line(k).buffer(w['width']/2,cap_style='flat'))
            else:
                groups[m].append((line(k) if self.review else district_line(k)).buffer(w['width']/2,cap_style='round',join_style='round'))
        road=sh.union_all(groups['paving_asphalt']+groups['unpaved_estimate']+groups['gravel_road'])
        groups['road_shoulder']=[road.buffer(.65,quad_segs=2)]
        remaining=self.bounds
        for m in ('paving_asphalt','gravel_road','unpaved_estimate','sidewalk_grey','road_shoulder','terrain_grass'):
            shape=remaining if m=='terrain_grass' else sh.union_all(groups[m])
            self.drape(remaining.intersection(shape),m,'ground',0)
            remaining=remaining.difference(shape)
        self.walk={}
        self.indices=[]
        for plane in self.planes:
            for t in facets(plane):
                a,b,c=[pos(p) for p in t]
                if np.cross(b-a,c-a)[1]<0:b,c=c,b
                for v in [a,b,c]:
                    self.indices.append(self.walk.setdefault(tuple(np.round(v-O,7)),len(self.walk)))
    def buildings(self):
        for h in self.houses:
            pts=np.array(h['points'])
            shape=sh.orient_polygons(Polygon(pts))
            pts=np.array(shape.exterior.coords[:-1])
            id=h['id']
            north=id>=274846000
            target=np.array([-.285,.959])*(1 if north else -1)
            edges=list(zip(pts,np.roll(pts,-1,axis=0)))
            a,b=max(edges,key=lambda e:np.dot(unit(e[1]-e[0]),[target[1],-target[0]])+.002*np.linalg.norm(e[1]-e[0]))
            d=unit(b-a)
            n=np.array([-d[1],d[0]])
            mid=pts.mean(axis=0)
            depth=max((pts-a)@n)
            center=depth/2
            y=max(H(*p) for p in pts)+.29
            top=y+2.84
            peak=top+min(2.7,depth*.26)
            wall=['k_wall','wall_wood_siding','wall_plaster_warm','k_timber','wall_wood_log'][id%5]
            roof=['roof_slate_dark','roof_brown','roof_weathered','roof_galvanized'][id%4]
            if id==274469304:wall='k_blue'
            if id==274469307:wall,roof='k_blue','k_roof'
            if id==274469310:wall='k_timber'
            if id==274846205:wall='wall_brick_red'
            if id==274846187:roof='roof_red'
            def at(p,Y):return xyz(p)+Y*UP
            def lid(p):return peak-(peak-top)*abs((p-a)@n-center)/center
            mask=Polygon([a+d*i+n*j for i,j in [(-70,-70),(70,-70),(70,center),(-70,center)]])
            for g in [shape.intersection(mask),shape.difference(mask)]:
                for t in facets(g):self.tri('houses',roof,[at(p,lid(p)) for p in t],UP)
            for u,v in edges:
                t=unit(v-u)
                out=xyz([t[1],-t[0]])
                q=[u,v]
                if ((u-a)@n-center)*((v-a)@n-center)<-1e-6:q.insert(1,u+(v-u)*(center-(u-a)@n)/((v-u)@n))
                for s,e in zip(q,q[1:]):
                    for m,y0,y1,z0,z1 in [('k_stone',H(*s)-.55,y,H(*e)-.55,y),(wall,y,lid(s),y,lid(e))]:
                        self.quad('houses',m,at(s,y0),at(e,z0),at(e,z1),at(s,y1),out)
                    self.beam('optional','fascia',at(s,lid(s)),at(e,lid(e)),.135)
                length=np.linalg.norm(v-u)
                if length<3:continue
                count=max(1,int(length/2.55))
                for index in range(count):
                    c=at(u+(v-u)*(index+.5)/count,y+1.51)+out*.055
                    dw=xyz(t)
                    for material,offset,width,height in [('trim_window_white',0,1.28,1.56),('glass_s1',.045,1.08,1.35),('trim_window_white',.075,.065,1.4)]:
                        k=c+out*offset
                        self.beam('optional',material,k-dw*width/2,k+dw*width/2,.054,height)
                    self.beam('optional','trim_window_white',c-dw*.56+out*.075+UP*.29,c+dw*.56+out*.075+UP*.29,.052,.065)
            # Separate trim, siding and flue from the measured plan proxy.
            for u,v in edges:
                tangent=unit(v-u)
                out=xyz([tangent[1],-tangent[0]])
                if wall not in ('wall_brick_red','wall_plaster_warm'):
                    for dy in np.arange(.13,2.83,.242):
                        self.beam('optional','k_board',at(u,y+dy)+out*.009,at(v,y+dy)+out*.009,.017,.022)
                self.beam('optional','fascia',at(u,y),at(u,top),.1)
            chimney=mid+n*.67+d*.8
            if shape.contains(Point(chimney)):
                self.beam('optional','k_stone',at(chimney,top-.1),at(chimney,peak+.65),.38)
                self.beam('optional','k_lens',at(chimney,peak+.65),at(chimney,peak+.74),.49)
            self.record('houses',id,'OSM outline, estimated pitched roof',mid,peak-H(*mid),'mapped outline')
    def paint(self):
        for k in ('N1','N2','S1','S2'):
            l=line(k)
            for s in np.arange(9,l.length-9,8):
                self.drape(substring(l,s,s+2.8).buffer(.066,cap_style='flat'),'paint_crossing')
            for shift in [-3.57,3.57]:
                self.drape(substring(l,8,l.length-8).offset_curve(shift).buffer(.06,cap_style='flat'),'paint_crossing')
            if k in ['N1','S2']:
                for s in ([42,44,48,54,60,93] if k=='N1' else [55,60,63,77,78,85,108,122]):
                    p,d,n=frame(l,s)
                    p+=n*self.random.uniform(1.1,2.45)
                    self.drape(Polygon([p+d*i+n*j for i,j in [(-.9,-.3),(.65,-.46),(.87,.29),(-.44,.36)]]),'paint_patch',dh=.012)
            # End the median curb flush with the ground at each opening.
            for s in np.arange(7,l.length-7,3):
                ends=[p-3.84*n for p,d,n in (frame(l,s),frame(l,min(s+3,l.length-7)))]
                if all(self.owns(p,.11) for p in ends):
                    start=.035 if s>7 else -.078
                    stop=.035 if s+3<l.length-7 else -.078
                    self.beam('optional','k_curb',pos(ends[0],start),pos(ends[1],stop),.17,.15)
        if self.review:
            # Approximate yellow/white band across Rabochaya at its northern signal.
            p,d,n=frame(line('Rabochaya'),line('Rabochaya').length-6)
            for i in range(10):
                a=p+n*(i-4.5)*.72
                self.drape(LineString([a-d*1.55,a+d*1.55]).buffer(.345,cap_style='flat'),'paint_crossing' if i%2 else 'paint_ochre')

    def tree(self,p,h,source,birch=False):
        if not self.owns(p,2.6):return
        base=pos(p,-.18)
        self.beam('green','k_birch' if birch else 'bark_trunk',base,base+UP*h*.82,.32)
        if not birch:self.beam('green','k_birch',base-.01*UP,base+UP*1.35,.34)
        m=self.random.choice(['foliage_green','foliage_olive','foliage_lime','foliage_dark'])
        for j in range(3):
            center=base+UP*h*(.6+.077*j)+np.array([.5*math.cos(2.1*j),0,.5*math.sin(2.1*j)])
            R=1.35 if not birch else 1.7
            ring=[]
            for v,r in [(-.32,.07),(-.15,.84),(.05,1),(.22,.72),(.29,.05)]:
                pts=[center+UP*(h*v)+np.array([math.cos(t),0,math.sin(t)])*r*R*self.random.uniform(.8,1.13) for t in np.arange(7)*math.tau/7]
                for i in range(7 if ring else 0):
                    self.quad('green',m,ring[i-1],ring[i],pts[i],pts[i-1],(ring[i]+pts[i-1])/2-center)
                ring=pts
        self.record('green',source,'birch' if birch else 'pollard',p,h)
    def props(self, boulevard=False):
        for id,pts in DATA['lines'].items():
            if not id.startswith('17'):continue
            l=LineString(pts)
            for s in np.linspace(0,l.length,20):
                p=frame(l,s)[0]
                self.tree(p,self.random.uniform(5,6.8),id)
        for k,s in [('S2',53),('N1',27),('N2',74),('S1',114)]:
            p,d,n=frame(line(k),s)
            self.tree(p+5.6*n,10,k,True)
        for k in (['Walk'] if boulevard else ['S1','S2','N1','N2','Walk']):
            l=line(k)
            last=None
            stations=np.arange(16,l.length-8,31) if k!='Walk' else [17,48,79,110,139,178,209,241,271,300]
            for s in stations:
                p,d,n=frame(l,s)
                p+=n*(2.2 if k=='Walk' else 6.4)
                if not self.owns(p,2.4):continue
                h=9 if k=='Walk' else 6.4
                top=pos(p,h)
                self.beam('furniture','metal_pole',pos(p,-.3),top,.14)
                self.record('furniture',k,'lamp' if k=='Walk' else 'utility',p,h)
                for side in ([-1,1] if k=='Walk' else [-1]):
                    arm=xyz(n)*side
                    end=top+arm*(2 if k=='Walk' else .86)+UP*.73
                    self.beam('furniture','metal_pole',top-UP*.17,end,.067)
                    self.beam('furniture','k_lamp',end-arm*.34,end+arm*.14,.18,.09)
                if last is not None and k!='Walk':
                    for side in [-.1,.1]:
                        a=last+side*xyz(n)
                        for t in np.linspace(.125,1,8):
                            b=last*(1-t)+top*t+side*xyz(n)-UP*1.9*t*(1-t)
                            self.beam('optional','k_wire',a,b,.024)
                            a=b
                last=top
        for k in ['S1','S2']:
            p,d,n=frame(line(k),line(k).length-9)
            p+=n*5.1
            c=pos(p,2.37)
            self.beam('furniture','metal_pole',pos(p,-.22),c,.07)
            for width,m,offset in [(.51,'k_sign',0),(.37,'k_yellow',.042)]:
                t=c-xyz(d)*offset
                a,b=xyz(n)*width,UP*width
                self.quad('furniture',m,t-a,t+b,t+a,t-b,-xyz(d))
            self.record('furniture',k,'priority face against travel',p,2.37)
        if self.review:
            for s in (0,line('Rabochaya').length):
                p,d,n=frame(line('Rabochaya'),s)
                p+=n*4.7-d*4.7
                c=pos(p,3.1)
                self.beam('furniture','metal_pole',pos(p,-.22),c,.12)
                self.beam('furniture','k_lens',c-.6*UP,c+.6*UP,.38)
                for dy in [-.37,0,.37]:
                    a=c+UP*dy
                    self.beam('furniture','k_grey',a-xyz(d)*.28,a+xyz(d)*.29,.22)
                self.record('furniture','Rabochaya','signal proxy unlit',p,3.1)
        if boulevard:return  # The property layer owns fences, gates and utility spans.
        footprints=sh.union_all([Polygon(h['points']).buffer(.22) for h in DATA['houses']])
        for id in ['93257865','93257884','93323537','93323553']:
            src=DATA['lines'][id]
            l=LineString(src[4:6] if id=='93323537' else src[2:4])
            if l.coords[0][0]>l.coords[-1][0]:l=l.reverse()

            # Short open intervals express uncertain access, never add drive connections.
            for i,s in enumerate(np.arange(0,l.length-2,21)):
                material=['fence_wood','k_board','fence_steel','k_rust','k_picket'][i%5]
                for j in np.arange(s,min(s+14,l.length-1.6),1.6):
                    a,b=[frame(l,t)[0] for t in [j,j+1.59]]
                    if not all(self.owns(p,.12) for p in [a,b]) or LineString([a,b]).intersects(footprints):continue
                    h=1.14 if i%3==0 else 1.56
                    self.beam('optional','k_timber',pos(a,-.13),pos(a,h+.09),.105)
                    for v in [.27,h-.19]:self.beam('optional','k_grey',pos(a,v),pos(b,v),.08)
                    if i%3:
                        self.beam('optional',material,pos(a,h/2),pos(b,h/2),.057,h)
                    else:
                        for t in np.arange(1,9)/9:
                            p=a*t+b*(1-t)
                            self.beam('optional',material,pos(p,.04),pos(p,h),.105)
                if s+18<l.length:
                    a,b=[frame(l,t)[0] for t in [s+14.5,s+17.9]]
                    if all(self.owns(p,.11) for p in [a,b]) and not LineString([a,b]).intersects(footprints):
                        self.beam('optional','k_rust' if i%2 else 'fence_steel',pos(a,.86),pos(b,.86),.09,1.62)
                        self.record('optional',id,'gate proxy',(a+b)/2,1.67)
                        gate=Point((a+b)/2)
                        paths=[line(k) for k in ('S1','S2','N1','N2')]
                        road=min(paths,key=gate.distance)
                        p,d,n=frame(road,road.project(gate))
                        if 6<gate.distance(road)<16:
                            self.drape(LineString([p+4*n,(a+b)/2]).buffer(1.45,cap_style='flat'),'paint_dirt',dh=.009)
    def export(self,out,inventory_dir=None):
        out.mkdir(parents=True,exist_ok=True)
        manifest=dict(quarter_id='Review' if self.review else 'Q02',mesh_version=1,name='Kirova | two blocks | draft DSM',
            bounds=dict(zip(['min_x','min_z','max_x','max_z'],self.bounds.bounds)),seam_owner_edges=['north','west'],
            strictly_static=True,unity_obj_x_negated=True,terrain='q02_ground.bytes',house_ids=[h['id'] for h in self.houses],
            walk_vertices=list(self.walk),walk_triangles=self.indices,modules=[],credit=DATA['credit']+' Mapzen Terrain Tiles. See docs/Q01/TERRAIN_ATTRIBUTION.md.')
        def put(name,blob):
            p=out/name
            p.write_bytes(blob)
            if not self.review:
                guid=uuid.uuid5(uuid.NAMESPACE_URL,'https://github.com/rullina/map/Q02/'+name).hex
                meta=Path(str(p)+'.meta')
                if not meta.exists():meta.write_text(f'fileFormatVersion: 2\nguid: {guid}\nDefaultImporter:\n  externalObjects: {{}}\n  userData:\n  assetBundleName:\n  assetBundleVariant:\n',encoding='utf8')
        for layer,parts in self.mesh.items():
            name='q02_'+layer
            # Quantize before computing normals, as in Unity.
            vertices=[]
            indices=[]
            for m,ts in sorted(parts.items()):
                v=np.array(np.asarray(ts)-O,dtype='<f4')
                ns=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0])
                mag=np.linalg.norm(ns,axis=1)
                keep=mag>1e-7
                ns=ns[keep]/mag[keep,None]
                a=np.concatenate([v[keep],np.repeat(ns[:,None,:],3,axis=1)],axis=2).reshape(-1,6)
                if len(a):
                    vertices.append(a)
                    indices.append((m,len(a)))
            blob=np.vstack(vertices).astype('<f4')
            buf=bytearray(struct.pack('<4siii',b'Q01M',1,len(blob),len(indices)))+blob.tobytes()
            start=0
            for m,num in indices:
                buf+=bytes([len(m)])+m.encode()+bytes.fromhex(PAL[m])+struct.pack('<i',num)+np.arange(start,start+num,dtype='<i4').tobytes()
                start+=num
            put(name+'.bytes',buf)
            manifest['modules'].append(dict(file=name+'.obj',cache=name+'.bytes',origin_world=list(O),static=True,vertices=len(blob),triangles=len(blob)//3))
        put('q02_override.json',(json.dumps(manifest,indent=1)+'\n').encode())
        writecsv((inventory_dir or (out if self.review else DOC))/'inventory.csv',self.inventory)
        print(manifest['quarter_id'],len(self.houses),'houses',sum(m['triangles'] for m in manifest['modules']),'triangles')



def profiles(scene):
    rows=[['side','m from west or north edge','X','Z','ground Y']]
    exits=[['edge','neighbor','way','name','x','z','lat','lon','ground Y','surface Y','outward azimuth deg','estimated width m','surface OSM']]
    dem=[rows[0]]
    def cop(x,z):
        i,j=(x+1429)/30,(z+296)/30
        c,r=int(i),int(j)
        a,b=DATA['grid'][r][c:c+2]
        m,n=DATA['grid'][r+1][c:c+2]
        return a+(i-c)*(b-a)+(j-r)*(m-a)+max(0,i-c+j-r-1)*(a+n-b-m)
    for side,edge,neighbor in [('N',[(-1369,-206),(-1069,-206)],'Q01'),('E',[(-1069,-206),(-1069,94)],'Q03'),('S',[(-1369,94),(-1069,94)],'Q11'),('W',[(-1369,-206),(-1369,94)],'Q09')]:
        L=LineString(edge)
        nodes=set(range(301))
        for p in scene.planes:
            for x,z in p.exterior.coords:
                if L.distance(Point(x,z))<1e-6:nodes.add(round(L.project(Point(x,z)),7))
        for s in sorted(nodes):
            x,z=L.interpolate(s).coords[0]
            rows.append([side,s,round(x,7),round(z,7),round(H(x,z),7)])
            if s==int(s):dem.append([side,s,x,z,round(cop(x,z),7)])
        for key,w in WAYS.items():
            path=district_line(key)
            p=L.intersection(path)
            if p.is_empty:continue
            x,z=p.coords[0]
            _,d,_=frame(path,path.project(p))
            if TILE.contains(Point(np.array([x,z])+.01*d)):d=-d
            y=round(H(x,z),7)
            exits.append([side,neighbor,w['id'],('Kirova' if key in ('N1','N2','S1','S2','N_exit','S_exit') else key),round(x,7),round(z,7),round(58.04342-z/111319.490793,9),round(65.274283+x/58918.784086,9),y,y,round(math.degrees(math.atan2(d[0],-d[1]))%360,5),w['width'],DATA['versions'][str(w['id'])][2].get('surface','unknown')])
    writecsv(DOC/'border_heights.csv',rows)
    writecsv(DOC/'copernicus_edges.csv',dem)
    writecsv(DOC/'seams.csv',exits)
    grades=[['way','section','s_m','X','Z','Y','H','grade_pct_to_here','copernicus_Y']]
    for key,w in WAYS.items():
        if w['scope']=='seam only':continue
        l=district_line(key)
        full=w['scope'] in ('east link','district link') or 'district_points' in w
        if full:l=l.intersection(TILE)
        cuts={0.,l.length}
        for plane in (scene.planes if full else planes(box(-1410,-254,-1058,-56))):
            for p in sh.get_parts(plane.intersection(l)):
                for c in p.coords:cuts.add(l.project(Point(c)))
        prev=None
        for s in sorted(cuts):
            if prev and s-prev[0]<.00001:continue
            x,z=l.interpolate(s).coords[0]
            h=H(x,z)
            grades.append([w['id'],key,round(s,6),round(x,6),round(z,6),round(h,6),round(h+44,6),round(100*(h-prev[1])/(s-prev[0]),5) if prev else '',round(cop(x,z),6)])
            prev=s,h
    writecsv(DOC/'slopes.csv',grades)
if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--review',type=Path)
    args=cli.parse_args()
    if args.review and (ROOT in args.review.resolve().parents or ROOT==args.review.resolve()):cli.error('Review requires a separate folder outside this clone')
    scene=Scene(bool(args.review))
    if not args.review:profiles(scene)
    scene.ground()
    scene.buildings()
    scene.paint()
    scene.props()
    scene.export(args.review or ASSETS)
