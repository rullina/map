"""Deterministic Q03 exterior. No loader or shared file edits."""
import hashlib,struct
from collections import defaultdict
from survey import *

palette=dict(line.split() for line in (root/'tools/Q01/palette.txt').read_text().splitlines() if len(line.split())==2)
palette.update(paint_q3_yard='9a995d',paint_q3_drive='bca47b',q3_wood='806146',q3_post='c6bda5',q3_pole='777875',q3_gate='638d83',q3_sign='ebba47',q3_water='4988a3',q3_lime='768937',q3_sage='647d46',q3_gold='a59842',q3_leaf='45623c',q3_trunk='635042',paint_q3_hazard='917551',paint_q3_kerb='c1bba7',paint_q3_white='eee6d1')
geo=defaultdict(lambda:defaultdict(list))
def unit(v):return v/np.linalg.norm(v)
def point(p,h):return [p[0],h,p[1]]
def face(group,key,ps):
    for i in range(1,len(ps)-1):
        geo[group][key].append([ps[0],ps[i],ps[i+1]])
def panel(group,key,p,q,base,top,end=None):
    face(group,key,[point(p,base),point(p,top),point(q,top if end is None else end),point(q,base)])
def prism(group,key,p,h,r,d,n=8):
    ring=[np.array(p)+r*np.array([math.cos(i*math.tau/n),math.sin(i*math.tau/n)]) for i in range(n)]
    for i,v in enumerate(ring):panel(group,key,ring[i-1],v,h,h+d)
    face(group,key,[point(v,h+d) for v in ring[::-1]])
def triangles(poly):
    for t in s.get_parts(s.constrained_delaunay_triangles(poly)):
        if t.area>1e-8:yield list(s.orient_polygons(t,exterior_cw=True).exterior.coords)[:3]
def patches(group,mat,polygon,dy=0):
    for t in facets:
        if not polygon.intersects(t):continue
        for ps in triangles(polygon.intersection(t)):
            face(group,mat,[point(v,Y(*v)+dy) for v in ps])
facets=list(gridtri())
mats={k:('paint_q3_hazard' if k==274483442 else 'sidewalk_grey' if k==128818929 else
         {'asphalt':'paving_asphalt','unpaved':'gravel_road','unknown':'unpaved_estimate'}[surface[k]]) for k in ways}
ribbons={k:l.buffer(width[k]/2,cap_style=2,join_style=2) for k,l in ways.items()}
road=s.union_all(list(ribbons.values()))
shouldered=s.union_all([v for k,v in ribbons.items() if mats[k] in ('gravel_road','unpaved_estimate','paving_asphalt')])
houses={k:s.Polygon(e['points']) for k,e in obj.items() if 'building' in e['tags']}
built=s.union_all(list(houses.values()))
owned=[];specs=[];yards=[];drives=[];gates=[]
def architecture():
    for k,p in houses.items():
        center=np.mean(p.exterior.coords[:-1],axis=0)
        x,z=center
        own=x0<=x<x1 and z0<=z<z1
        if not own:
            specs.append((k,sector(*p.intersection(cell).centroid.coords[0]),x,z,p.area,0,'neighbor','','','','',''))
            continue
        owned.append(k)
        tags=obj[k]['tags'];levels=int(tags.get('building:levels',1))
        shape=p.intersection(cell)
        vs=np.array(s.orient_polygons(shape).exterior.coords)
        base=min(Y(*v) for v in vs)-.35
        top=max(Y(*v) for v in vs)+levels*2.85+.35
        wall=['wall_wood_log','wall_wood_siding','wall_plaster_warm','wall_plaster_blue','wall_brick_red'][k%5]
        roof=['roof_steel','roof_weathered','roof_brown','roof_slate_dark','roof_green','roof_red'][k%6]
        sideset=list(zip(vs[:-1],vs[1:]))
        options=[]
        for i,(v,w) in enumerate(sideset):
            u=unit(w-v);out=np.array([u[1],-u[0]])
            m=(v+w)/2
            if np.linalg.norm(w-v)<3 or cell.boundary.distance(s.Point(m))<.1:continue
            ray=s.LineString([m+out*.01,m+out*34])
            hit=ray.intersection(road)
            if hit.is_empty:continue
            dist=hit.distance(s.Point(m))
            path=s.LineString([m+out*.025,m+out*dist])
            if dist>2 and cell.contains(path.buffer(1)) and path.distance(built.difference(p))>1.2:
                options.append((dist,i,path))
        door=-1;doorp=['','']
        if options:
            dist,door,path=min(options)
            drives.append(path.buffer(.72,cap_style=2))
        yards.append(p.buffer(3.7,join_style=2))
        for i,(v,w) in enumerate(sideset):
            u=unit(w-v);out=np.array([u[1],-u[0]])
            mid=(v+w)/2;L=np.linalg.norm(w-v)
            if cell.boundary.distance(s.Point(mid))<1e-6:continue
            if i==door:
                doorp=list(mid)
                foot=Y(*mid);lintel=foot+2.25
                b,c=mid-u*.55,mid+u*.55
                panel('houses',wall,v,b,base,top);panel('houses',wall,c,w,base,top)
                panel('houses',wall,b,c,lintel,top)
                panel('estimates','door_dark',b,c,base,lintel)
                gate=mid+out*min(3.2,dist*.54)
                for sign in [-1,1]:
                    left=gate+sign*u*.94;right=gate+sign*u*min(3.8,L*.46)
                    if np.linalg.norm(left-right)<.32:continue
                    fence=s.LineString([left,right])
                    if not cell.contains(fence.buffer(.15)) or fence.distance(road)<.85 or fence.distance(built)<.2:continue
                    if any(fence.distance(d)<.1 for d in drives):continue
                    gates.append((k,left,right))
            else:panel('houses',wall,v,w,base,top)
            if L<3:continue
            for level in range(levels):
                for t in np.linspace(.18,.82,max(2,int(L/2.5))):
                    m=v+t*(w-v)+out*.035
                    if i==door and level==0 and abs(t-.5)*L<1.3:continue
                    if not cell.contains(s.Point(m).buffer(.7)):continue
                    h=top-(levels-level)*2.85+.52
                    for key,r,y0,y1,off in [('trim_window_white',.57,h,h+1.42,0),('glass_s1',.48,h+.09,h+1.33,.014),('trim_window_white',.025,h+.09,h+1.33,.026)]:
                        b=m+out*off
                        panel('estimates',key,b-u*r,b+u*r,y0,y1)
        # Hipped proxy roof over the owned area. Seam-cut houses are listed for integration.
        c=np.array(shape.centroid.coords[0]);apex=top+min(2.6,shape.area**.5*.24)
        for v,w in sideset:face('houses',roof,[point(v,top),point(c,apex),point(w,top)])
        specs.append((k,sector(x,z),x,z,p.area,shape.area,'cut' if not cell.covers(p) else 'full',tags.get('building:levels','unknown'),levels,apex,*doorp))
    for k,p,q in gates:
        l=s.LineString([p,q])
        if any(l.distance(d)<.1 for d in drives):continue
        h=min(Y(*p),Y(*q))
        for u in (p,q):prism('estimates','q3_post',u,Y(*u)-.2,.082,1.7,4)
        v=unit(q-p);n=np.array([v[1],-v[0]])*.035
        for a,b in [(p+n,q+n),(q-n,p-n)]:panel('estimates','q3_gate' if k%3==0 else 'q3_wood',a,b,h-.2,h+1.31)
    table('buildings.csv','osm,sector,X,Z,source_m2,owned_mesh_m2,state,tag_levels,model_levels,apex_Y,estimated_door_X,estimated_door_Z',specs)
def terrain():
    layers=[]
    for mat in ['paving_asphalt','gravel_road','unpaved_estimate','sidewalk_grey','paint_q3_hazard']:
        layers.append((mat,s.union_all([v for k,v in ribbons.items() if mats[k]==mat])))
    layers.extend([('road_shoulder',shouldered.buffer(.65,join_style=2).difference(built)),('paint_q3_drive',s.union_all(drives)),('paint_q3_yard',s.union_all(yards).intersection(cell.buffer(-.8))),('terrain_grass',cell)])
    # Node all material boundaries together before triangulating. No float32 T junctions.
    edges=[t.boundary for t in facets]+[p.intersection(cell).boundary for _,p in layers]
    network=s.union_all(edges,grid_size=.00001)
    for polygon in s.get_parts(s.polygonize(s.get_parts(network))):
        q=polygon.representative_point()
        if not cell.covers(q):continue
        key=next(key for key,p in layers if p.covers(q))
        for ps in triangles(polygon):
            face('ground',key,[point(v,Y(*v)) for v in ps])
    for k,sign in [(132733471,-1),(132737938,-1)]:
        l=lines[k]
        skip=s.union_all([ribbons[j].buffer(1) for j in (46033695,128848235,46033683,95543832)])
        stripes=[s.LineString([l.interpolate(i),l.interpolate(i+3)]).buffer(.06,cap_style=2) for i in range(4,int(l.length)-3,9)]
        patches('details','paint_q3_white',s.union_all(stripes).difference(skip),.014)
        # Median edge, visual only. No curb step in collision.
        kerb=l.offset_curve(sign*3.65).buffer(.076,cap_style=2)
        patches('details','paint_q3_kerb',kerb.difference(skip),.012)
def furnishings():
    log=[]
    for k,e in obj.items():
        if 'natural' not in e['tags']:continue
        l=s.LineString(e['points'])
        for i,t in enumerate(np.linspace(1,l.length-1,int(l.length/5.7)+1)):
            p=np.array(l.interpolate(t).coords[0]);h=Y(*p)
            if road.distance(s.Point(p))<1.25:continue
            log.append((k,'tree',*p,h))
            prism('estimates','q3_trunk',p,h-.2,.18,3.45)
            prism('estimates','paint_q3_white',p,h-.12,.19,1.33)
            key=['q3_lime','q3_sage','q3_gold','q3_leaf','q3_leaf','q3_sage','q3_leaf'][(i*3+k)%7]
            rings=[]
            for level,(r,y) in enumerate([(.48,2.1),(1.75,3.3),(1.92,5.35),(1.48,6.68),(.32,7.42)]):
                ring=[]
                for j in range(8):
                    f=(j+.22*level)*math.pi/4
                    ring.append(point(p+r*(1+.06*math.sin(k+j))*np.array([math.cos(f),math.sin(f)]),h+y*(.9+.04*(i%5))))
                if rings:
                    for j in range(8):face('estimates',key,[rings[-1][j-1],ring[j-1],ring[j],rings[-1][j]])
                rings.append(ring)
            face('estimates',key,ring[::-1])
    for t in range(18,309,42):
        p=np.array(lines[128818929].interpolate(t).coords[0])+[.64,-2.18]
        if road.distance(s.Point(p))<.5 or min(math.dist(p,r[2:4]) for r in log)<.9:continue
        h=Y(*p);prism('estimates','q3_pole',p,h-.1,.105,8.25)
        for sign in (-1,1):
            q=p+sign*np.array([.49,-1.7])
            n=unit(np.array([q[1]-p[1],p[0]-q[0]]))*.067
            # Solid sloping arm, both vertical sides and top and bottom.
            b=[point(p+n,h+8),point(p-n,h+8),point(q-n,h+8.78),point(q+n,h+8.78)]
            a=[np.array(v)+[0,.13,0] for v in b]
            if np.cross(np.subtract(b[1],b[0]),np.subtract(b[2],b[0]))[1]>0:
                b.reverse();a.reverse()
            face('estimates','q3_pole',b);face('estimates','q3_pole',a[::-1])
            for i in range(4):face('estimates','q3_pole',[b[i-1],a[i-1],a[i],b[i]])
            prism('estimates','trim_window_white',q,h+8.73,.35,.16)
        log.append(('M','lamp',*p,h))
    for k,p in [(2225813781,obj[2225813781]['points'][0]),('S1',[-936.5,-46.3])]:
        h=Y(*p)
        if k=='S1':
            prism('estimates','q3_pole',p,h-.1,.055,2.6)
            for key,r,off in [('paint_q3_white',.59,0),('q3_sign',.45,-.02)]:
                c=np.array(p)+[off-.09,-.027]
                v=np.array([.29,-.957])*r
                face('estimates',key,[point(c,h+2.48+r),point(c+v,h+2.48),point(c,h+2.48-r),point(c-v,h+2.48)])
        else:prism('estimates','q3_water',p,h-.14,.145,1.23)
        log.append((k,'sign' if k=='S1' else 'water',*p,h))
    table('furniture.csv','source,kind,X,Z,Y',log)
def meta(p):
    path=Path(str(p)+'.meta')
    if not path.exists():
        guid=hashlib.sha256(('tavda-q03/'+p.name).encode()).hexdigest()[:32]
        path.write_text(f'fileFormatVersion: 2\nguid: {guid}\nDefaultImporter:\n  externalObjects: {{}}\n  userData:\n  assetBundleName:\n  assetBundleVariant:\n',newline='\n')
def export():
    modules=[]
    for group,by in geo.items():
        name='q03_'+group
        fn=cache/(name+'.bytes')
        t=(np.concatenate(list(by.values()))-origin).astype('<f4')
        norm=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
        size=np.linalg.norm(norm,axis=1)
        assert size.min()>0,(group,t[size.argmin()])
        norm/=size[:,None]
        if group=='ground':assert norm[:,1].min()>.98
        if group=='houses':assert norm[:,1].min()>=0
        vertices=t.reshape(-1,3)
        with fn.open('wb') as f:
            f.write(struct.pack('<4siii',b'Q01M',1,len(vertices),len(by)))
            f.write(np.column_stack((vertices,norm.repeat(3,axis=0))).astype('<f4').tobytes())
            j=0
            for mat,tri in by.items():
                n=len(tri)*3
                f.write(bytes([len(mat)])+mat.encode()+bytes.fromhex(palette[mat])+struct.pack('<i',n))
                f.write(np.arange(j,j+n,dtype='<i4').tobytes());j+=n
        meta(fn)
        if group=='ground':
            v,ix=np.unique(vertices,axis=0,return_inverse=True)
            v=v.tolist();ix=ix.ravel().tolist()
        modules.append(dict(file=name+'.obj',origin_world=origin.tolist(),static=True,cache=fn.name,triangles=len(t),vertices=len(vertices)))
    m=dict(quarter_id='Q03',name='Kirova east | integration preview',bounds=dict(min_x=x0,min_z=z0,max_x=x1,max_z=z1),
        seam_owner_edges=['north','west'],strictly_static=True,unity_obj_x_negated=True,mesh_version=1,seed=0,
        terrain='q03_ground.bytes',house_ids=sorted(owned),road_profiles=[dict(id=k,width_m=width[k],surface=surface[k]) for k in ways],
        walk_vertices=v,walk_triangles=ix,modules=modules,total_triangles=sum(q['triangles'] for q in modules),
        preview_only=True,excluded_routes=[274483442],credits='OpenStreetMap contributors ODbL 1.0 | Terrain Tiles. See docs/Q03/SOURCES.md')
    path=cache/'q03_override.json'
    save(path,m);meta(path)
    print(len(owned),'owned,',len(drives),'estimated entrances,',m['total_triangles'],'triangles')
if __name__=='__main__':
    architecture();terrain();furnishings();export()
