"""Offline Q06 exterior. No loader changes. Rebuild from the repository root."""
from collections import defaultdict
import struct,hashlib,random
from shapely import constrained_delaunay_triangles as cdt,unary_union
from shapely.geometry.polygon import orient
from terrain import *

colors=dict(line.split() for line in (here.parent/'Q01/palette.txt').read_text().splitlines() if line.strip())
colors.update(dict(q6_slab='aaa8a0',q6_plinth='797673',q6_glass='436174',q6_frame='eee8d8',
    q6_ochre='d3bb90',q6_panel='c3bdb2',q6_brick='bc805e',q6_sage='a7b59a',q6_wood='9f8262',
    q6_door='38474a',q6_rust='906447',q6_fence='726e60',q6_bark='66513c',q6_leaf='628046',
    q6_gold='b9a13b',q6_light='fff5d0',q6_waste='49756a',q6_trim='e4ded0'))
groups=defaultdict(lambda:defaultdict(list))
rng=random.Random(60240920)
def pt(p,y):return p[0],y,p[1]
def face(mat,*v):
    for j in range(1,len(v)-1):groups[layer][mat].append((v[0],v[j],v[j+1]))
def tile(mat,p,y,reverse=False):
    for t in get_parts(cdt(p)):
        if t.area<1e-8:continue
        a,b,c=list(orient(t,sign=1 if reverse else -1).exterior.coords)[:3]
        face(mat,*[pt(v,y(v) if callable(y) else y) for v in (a,b,c)])
def wall(m,a,b,low,high):
    def at(y,p):return pt(p,y(p) if callable(y) else y)
    face(m,at(low,a),at(high,a),at(high,b),at(low,b))
def sides(p):
    for ring in [orient(p).exterior,*orient(p).interiors]:
        r=np.asarray(ring.coords)
        yield from zip(r,r[1:])
def prism(m,p,l,h):
    for a,b in sides(p):wall(m,a,b,l,h)
    tile(m,p,h)
def rect(p,u,w,d):
    a=u*w/2;b=np.array([-u[1],u[0]])*d/2
    return Polygon([p-a-b,p+a-b,p+a+b,p-a+b])
def slab(m,p,u,w,d,l,h):
    r=rect(p,u,w,d)
    prism(m,r,l,h)
    tile(m,r,l,True)
def unit(v):return v/np.linalg.norm(v)
def position(v):return np.asarray(v.coords[0])
def material_areas():
    bands=defaultdict(list)
    for i,l in lines.items():
        bands[material(i)].append(l.buffer(width(i)/2,cap_style=2,join_style=2))
    soft=unary_union(bands['gravel_road']+bands['unpaved_estimate'])
    all_homes=unary_union([Polygon(r['p']) for r in data['buildings'].values()])
    bands['road_shoulder']=[soft.buffer(.65,join_style=2).difference(all_homes)]
    areas={};taken=Polygon()
    for m in ['paving_asphalt','q6_slab','gravel_road','unpaved_estimate','sidewalk_grey','road_shoulder']:
        p=unary_union(bands[m]).intersection(Q).difference(taken)
        areas[m]=p
        taken=taken.union(p)
    areas['terrain_grass']=Q.difference(taken)
    return areas
def drape(m,p,h=0):
    for t in facets:
        if p.intersects(t):
            for part in get_parts(p.intersection(t)):
                if part.area>1e-8:tile(m,part,lambda v:H(v)+h)

def buildings():
    global layer
    rows=[];entries=[]
    for i,r in houses.items():
        b=data['buildings'][str(i)]
        levels=int(b['levels'] or 1)
        garage=b['kind']=='garages'
        col=['q6_panel','q6_ochre','q6_brick','q6_sage'][i%4]
        if levels>=5:col='q6_panel'
        if garage:col='q6_wood'
        roof={243743668:'roof_red',274900710:'roof_blue',274900712:'roof_blue'}.get(i,'roof_slate_dark' if levels>=3 else ['roof_brown','roof_steel','roof_weathered'][i%3])
        hs=[H(v) for v in r.segmentize(1).exterior.coords]
        base=max(hs)+.24
        top=base+levels*2.94
        low=min(hs)-.20
        # The mapped pedestrian tunnel cuts both facades of 25, 9 January.
        hole=lines[151499959].buffer(1.65,cap_style=3) if i==291269847 else Polygon()
        tunnel=r.intersection(hole)
        shell=r.difference(hole)
        soffit=max([H(v) for v in tunnel.exterior.coords]+[0])+3.25
        layer='buildings'
        if tunnel.area:
            tile('q6_plinth',tunnel,soffit,True)
            for a,c in sides(r):wall(col,a,c,soffit,top)
        # Split facade at levels below the tunnel head. Door markers are separate.
        for part in get_parts(shell):
            for a,c in sides(part):
                wall(col,a,c,low,soffit if tunnel.area else top)
        for a,c in sides(r):wall('q6_trim',a,c,top,top+.23)
        tile(roof,r,top+.23)
        doors=[(n,np.asarray(data['nodes'][str(n)]['p'])) for n in b['doors']]
        rows.append([sector(r.centroid.coords[0]),i,b['kind'],int(b['v']),b['date'],b['levels'] or 'estimate 1',len(doors),round(r.area,3),round(min(hs)+44,3),round(max(hs)+44,3),round(top+44+.23,3),round(r.difference(Q).area,3)])
        layer='details'
        for n,p in doors:
            assert r.boundary.distance(Point(p))<.001
            # Entrance nodes split the original ring. Average adjacent wall tangents.
            u=unit(sum((c-a)/np.linalg.norm(c-a) for a,c in sides(r) if min(np.linalg.norm(a-p),np.linalg.norm(c-p))<.001))
            f=np.array([u[1],-u[0]])
            y=H(p)
            wall('q6_frame',p-u*.78+f*.03,p+u*.78+f*.03,y-.05,y+2.32)
            wall('q6_door',p-u*.66+f*.05,p+u*.66+f*.05,y-.05,y+2.19)
            wall('q6_glass',p-u*.47+f*.07,p+u*.47+f*.07,y+1.22,y+1.99)
            slab('roof_steel',p+f*.64,u,2.15,1.36,y+2.4,y+2.54)
            entries.append([sector(p),i,n,*p,round(y,4),round(math.degrees(math.atan2(f[0],-f[1]))%360,2)])
        for a,c in sides(r):
            u=unit(c-a);f=np.array([u[1],-u[0]])
            L=np.linalg.norm(c-a)
            if L<2.55:continue
            count=max(1,int(L/3.2))
            for j in range(count):
                p=a+(j+.5)*(c-a)/count
                if garage:
                    wall('q6_door',p-u*1.19+f*.03,p+u*1.19+f*.03,H(p)-.05,H(p)+2.36)
                    continue
                for k in range(levels):
                    y=base+.82+2.94*k
                    if not k and (any(np.linalg.norm(p-v)<2.1 for _,v in doors) or (not hole.is_empty and hole.distance(Point(p))<1)):continue
                    for m,w,o,h in [('q6_frame',.79,.023,1.49),('q6_glass',.70,.041,1.34),('q6_frame',.035,.056,1.36)]:
                        wall(m,p-u*w+f*o,p+u*w+f*o,y+(1.49-h)/2,y+(1.49+h)/2)
                    if k and levels==5 and j%4==1 and L>8:
                        slab('q6_trim',p+f*.43,u,2.4,.95,y-.87,y-.73)
                        slab('q6_sage',p+f*.86,u,2.4,.09,y-.73,y+.18)
        if levels>=3:
            for p in [r.representative_point(),r.centroid]:
                if r.contains(p.buffer(1.25)) and (p==r.centroid or p.distance(r.centroid)>3):
                    prism('q6_plinth',rect(position(p),np.array([1,0]),1.45,.8),top+.2,top+1.12)
    write('buildings.csv','sector,osm,kind,version,edited,levels,entries,area,low_H,high_H,roof_H,outside_m2',rows)
    write('entries.csv','sector,building,osm,X,Z,Y,outward_deg',entries)

def streetscape(areas):
    global layer
    layer='details'
    route_area=Q.difference(areas['terrain_grass'])
    homes=unary_union([Polygon(b['p']) for b in data['buildings'].values()])
    # Keep open cuts where mapped routes meet a fence. No assumed gates.
    exclusion=route_area.buffer(.8).union(homes.buffer(.8))
    obstacles=[];items=[]
    for i,b in data['yards'].items():
        if b['kind']=='fence':
            g=LineString(b['p']).intersection(Q.buffer(-.08)).difference(exclusion)
            for l in get_parts(g):
                if l.length<.6:continue
                obstacles.append(l)
                pp=np.asarray(l.segmentize(2.5).coords)
                for a,c in zip(pp,pp[1:]):
                    for v,w in [(a,c),(c,a)]:wall('q6_fence',v,w,lambda p:H(p)+.1,lambda p:H(p)+1.25)
                for p in pp:prism('metal_fence_dark',Point(p).buffer(.061,quad_segs=1),H(p)-.15,H(p)+1.38)
        else:
            p=Polygon(b['p'])
            if b['kind']=='transformer':
                prism('q6_plinth',p,min(map(H,b['p']))-.12,max(map(H,b['p']))+2.65)
                obstacles.append(p)
            else:
                for j in [-1,0,1]:
                    c=position(p.centroid)+np.array([-.29,.957])*j*1.22
                    prism('q6_waste',rect(c,np.array([.957,.29]),1.4,1),H(c)-.06,H(c)+1.1)
                obstacles.append(p)
    # Mark crossing and estimated wheel tracks. No raised collision geometry.
    cross=np.array(data['nodes']['1754460619']['p'])
    u=unit(np.array([3.6,-11.7]));f=np.array([-u[1],u[0]])
    for j in range(-4,5):drape('q6_frame',rect(cross+f*.82*j,u,3.4,.42),.021)
    for i in [93323493,168349910,128971244,231316186]:
        rest=unary_union([l.buffer(width(k)*.7) for k,l in lines.items() if k!=i])
        for side in [-1,1]:
            w=lines[i].offset_curve(side*.92,join_style=2).buffer(.23,cap_style=2,join_style=2)
            drape('road_worn',w.difference(rest).intersection(areas[material(i)]),.017)
    for i in [274900720,273447668]:
        l=lines[i];u=unit(position(l.interpolate(1))-position(l.interpolate(0)))
        for j in np.arange(.4,l.length,.56):
            drape('q6_trim',rect(position(l.interpolate(j)),u,.08,1.56),.012)
    layer='optional'
    clear=exclusion.union(unary_union(obstacles)).union(unary_union([Point(b['p']).buffer(3.2) for b in data['nodes'].values() if b['kind']=='entrance']))
    for d in range(19,310,37):
        p=position(route('Rabochaya').interpolate(d))+f*5.25
        if clear.distance(Point(p))<.35:continue
        h=H(p)
        prism('metal_pole',Point(p).buffer(.115,quad_segs=2),h-.2,h+7.4)
        slab('q6_light',p-f*.52,f,1.23,.33,h+7.28,h+7.48)
        items.append(['lamp',*p,7.48])
    for j in range(850):
        p=np.array([rng.uniform(-1364,-1074),rng.uniform(-801,-511)])
        if clear.distance(Point(p))<3.4 or any(np.linalg.norm(p-v[1:3])<5 for v in items):continue
        h=H(p);s=rng.uniform(4.2,9.2)
        prism('q6_bark',Point(p).buffer(.16,quad_segs=2),h-.25,h+s*.63)
        m='q6_gold' if j%5==0 else 'q6_leaf'
        for a,b in sides(Point(p).buffer(s*.29,quad_segs=2)):
            face(m,pt(a,h+.68*s),pt(p,h+1.06*s),pt(b,h+.68*s))
            face(m,pt(b,h+.68*s),pt(p,h+.32*s),pt(a,h+.68*s))
        items.append(['tree',*p,s*1.06])
    write('estimates.csv','kind,X,Z,height',items)
    for p in obstacles:assert p.intersection(route_area).area==0 and p.intersection(route_area).length==0

def meta(file):
    path=Path(str(file)+'.meta')
    if not path.exists():
        guid=hashlib.sha256(('Tavda/'+file.name).encode()).hexdigest()[:32]
        path.write_text(f'fileFormatVersion: 2\nguid: {guid}\nDefaultImporter:\n  externalObjects: {{}}\n  userData:\n  assetBundleName:\n  assetBundleVariant:\n')
def bake():
    specs=[]
    cfg=dict(quarter_id='Q06',name='Rabochaya and 9 January | terrain preview',bounds=dict(zip(['min_x','min_z','max_x','max_z'],map(int,Q.bounds))),
        terrain='q06_ground.bytes',mesh_version=1,seam_owner_edges=['north','west'],strictly_static=True,unity_obj_x_negated=True,
        seed=60240920,house_ids=sorted(houses),modules=specs,road_profiles=[dict(id=i,width_m=width(i),surface=ways[i]['surface']) for i,l in lines.items() if l.intersects(Q)])
    walk={};indices=[]
    for key,group in groups.items():
        verts={};parts={}
        for m,tris in sorted(group.items()):
            t=(np.asarray(tris)-O).astype('<f4')
            ns=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
            idx=[]
            for tri,n in zip(t,ns):
                mag=np.linalg.norm(n)
                if mag<1e-7:continue
                ids=[verts.setdefault(tuple(v)+tuple(n/mag),len(verts)) for v in tri]
                idx.extend(ids)
                if key=='ground':
                    indices.extend(walk.setdefault(tuple(v),len(walk)) for v in tri)
            if idx:parts[m]=idx
        file=out/('q06_'+key+'.bytes')
        with file.open('wb') as fd:
            fd.write(struct.pack('<4siii',b'Q01M',1,len(verts),len(parts)))
            fd.write(np.asarray(list(verts),dtype='<f4').tobytes())
            for m,ids in parts.items():
                fd.write(bytes([len(m)])+m.encode('ascii')+bytes.fromhex(colors[m])+struct.pack('<i',len(ids)))
                fd.write(np.array(ids,dtype='<i4').tobytes())
        meta(file)
        specs.append(dict(file=file.stem+'.obj',cache=file.name,origin_world=O.tolist(),static=True,vertices=len(verts),triangles=sum(map(len,parts.values()))//3))
    cfg.update(total_triangles=sum(s['triangles'] for s in specs),walk_vertices=np.array(list(walk),float).tolist(),walk_triangles=indices)
    file=out/'q06_override.json'
    file.write_text(json.dumps(cfg,separators=(',',':'))+'\n')
    meta(file)
    print('Mesh',cfg['total_triangles'],'triangles. Walk',len(indices)//3)
if __name__=='__main__':
    profiles()
    facets=list(native())
    layer='ground'
    areas=material_areas()
    for m,p in areas.items():drape(m,p)
    buildings()
    streetscape(areas)
    bake()
