"""Bake the isolated Q04 exterior. OSM positions, illustrative finishes."""
from terrain import *
import hashlib,struct
from collections import defaultdict
from shapely.ops import unary_union,nearest_points
from shapely.geometry.polygon import orient

palette=dict(line.split() for line in (base.parent/'Q01/palette.txt').read_text().splitlines() if line.strip())
palette.update(q04_compacted='ac9b83',q04_glass='415e67',q04_gold='b99b49',
               q04_foliage='657b40',q04_deep='4c6938',q04_block='b77f59',q04_trim='f1e9d0')
layers=defaultdict(lambda:defaultdict(list))
def P(p,y):return [p[0],y,p[1]]
def face(module,mat,pts,normal):
    for j in range(1,len(pts)-1):
        a,b,c=pts[0],pts[j],pts[j+1]
        n=np.cross(np.subtract(b,a),np.subtract(c,a))
        if np.linalg.norm(n)<1e-9:continue
        if np.dot(n,normal)<0:b,c=c,b
        layers[module][mat].append((a,b,c))
def top(group,mat,pts):face(group,mat,pts,[0,1,0])
def tri(p):
    for t in s.get_parts(s.constrained_delaunay_triangles(p)):
        if t.area>1e-9:yield list(t.exterior.coords)[:-1]
def segments(p):
    coords=np.array(p.coords)
    return zip(coords,coords[1:])
def outward(u):return np.array([u[1],-u[0]])
def unit(d):return d/np.linalg.norm(d)
def wall(group,mat,a,b,y,h,normal):
    face(group,mat,[P(a,y),P(b,y),P(b,h),P(a,h)],P(normal,0))
def prism(group,mat,shape,y,h):
    for a,b in segments(orient(shape).exterior):
        wall(group,mat,a,b,y,h,outward(b-a))
    for t in tri(shape):top(group,mat,[P(a,h) for a in t])
def stick(group,mat,c,w,y,h):
    prism(group,mat,box(c[0]-w/2,c[1]-w/2,c[0]+w/2,c[1]+w/2),y,h)

buildings=unary_union(list(refs.values()))
def pavement():
    parts=defaultdict(list)
    for i,(line,l,w,t,mat,n) in roads.items():
        parts[mat].append(line.buffer(w/2,cap_style=2,join_style=2))
    covered=Polygon()
    tiles={}
    for m in ('sand_road','gravel_road','q04_compacted','unpaved_estimate','sidewalk_grey'):
        u=unary_union(parts[m])
        tiles[m]=(u-covered)&W
        covered=covered|u
    soft=unary_union([p for k,v in parts.items() if k!='sidewalk_grey' for p in v])
    tiles['road_shoulder']=((soft.buffer(.65,join_style=2)-covered)-buildings)&W
    available=W-unary_union(list(tiles.values()))
    yards=unary_union([Polygon(r['p']) for r in osm if r['kind']=='way' and 'landuse' in r['tags'] and r['p'][0]==r['p'][-1] and Polygon(r['p']).is_valid])
    tiles['q04_yard']=available&yards
    tiles['terrain_grass']=available-yards
    return tiles,covered
tiles,covered=pavement()
def terrain():
    # Node shared material boundaries before float32 export to prevent microscopic T cracks.
    linework=s.unary_union([f.boundary for f in facets()]+[p.boundary for p in tiles.values()],grid_size=.000001)
    for f in s.get_parts(s.polygonize(s.get_parts(linework))):
        pt=f.representative_point()
        m=next((name for name,area in tiles.items() if area.covers(pt)),None)
        assert m is not None
        for t in tri(f):top('ground','terrain_grass' if m=='q04_yard' else m,[P(v,Y(v)) for v in t])
def grade(p):
    x,z=p
    u=(x-g['x'])/g['dx']
    v=(z-g['z'])/g['dz']
    a,b=math.floor(u),math.floor(v)
    if a<0 or b<0 or a+1>=len(g['h'][0]) or b+1>=len(g['h']):raise ValueError(p)
    return Y(p)
def house(i,poly,t):
    ring=orient(poly).exterior
    levels=int(t.get('building:levels',1))
    apartment=i==128848219
    ends=np.array(ring.coords[:-1])
    sampled=[grade(ring.interpolate(j/2).coords[0]) for j in range(math.ceil(2*ring.length))]
    bottom=min(sampled)-.16
    high=max(sampled)+.32
    eave=high+levels*2.98
    mat='q04_block' if apartment else ['wall_wood_log','wall_wood_siding','wall_plaster_blue','wall_plaster_warm','wall_brick_red'][i%5]
    roof=['roof_slate_dark','roof_green','roof_galvanized','roof_steel','roof_weathered','roof_brown','roof_red'][i%7]
    openings=[]
    if apartment:
        for r in osm:
            if 'entrance' in r['tags'] and ring.distance(Point(r['p'][0]))<.001:openings.append(np.array(r['p'][0]))
    # Keep OSM entrance vertices for ownership. Combine nearly collinear wall pieces for framing.
    for a,b in segments(ring):
        u=unit(b-a)
        n=outward(u)
        length=np.linalg.norm(b-a)
        portals=sorted([np.dot(p-a,u) for p in openings if LineString([a,b]).distance(Point(p))<.002])
        cuts=[(max(0,x-.78),min(length,x+.78)) for x in portals]
        left=0
        for lo,hi in cuts+[(length,length)]:
            if lo>left:
                wall('homes','plinth_s1_grey',a+u*left,a+u*lo,bottom,high,n)
                wall('homes',mat,a+u*left,a+u*lo,high,eave,n)
            if hi>lo:
                wall('homes',mat,a+u*lo,a+u*hi,high+2.28,eave,n)
            left=hi
        for floor in range(levels):
            count=max(1,int(length/3.25))
            for c in range(count):
                mid=(c+.5)*length/count
                if length<2.4 or (floor==0 and any(abs(mid-o)<1.65 for o in portals)):continue
                center=a+u*mid
                if not apartment and floor==0 and abs(mid-length*.5)<1.42 and Point((a+b)/2).distance(covered)<=min(Point((v+w)/2).distance(covered) for v,w in segments(ring))+.0001:continue
                y=high+floor*2.98+.88
                for half,dy,offset,m in [(.73,.09,.025,'q04_trim'),(.63,0,.045,'q04_glass'),(.035,.02,.055,'q04_trim')]:
                    wall('details',m,center-u*half+n*offset,center+u*half+n*offset,y-dy,y+1.28+dy,n)
    for p in openings:
        a,b=min(segments(ring),key=lambda ab:LineString(ab).distance(Point(p)))
        u=unit(b-a)
        n=outward(u)
        y=grade(p)
        wall('homes','door_dark',p-u*.8-n*.09,p+u*.8-n*.09,y-.1,high+2.3,n)
        for sign in (-1,1):
            v=p+u*.78*sign
            wall('homes','trim_limestone',v+n*.025,v-n*.1,y-.1,high+2.29,-sign*u)
        top('homes','porch_concrete',[P(p+u*dx+n*dz,high+2.37) for dx,dz in [(-1.25,-.1),(1.25,-.1),(1.25,1.12),(-1.25,1.12)]])
    if apartment:
        for t0 in tri(poly):top('homes','roof_slate_dark',[P(p,eave) for p in t0])
    else:
        a,b,c,d=ends
        if np.linalg.norm(b-a)>np.linalg.norm(c-b):a,b,c,d=b,c,d,a
        h=eave+min(2.65,.29*np.linalg.norm(b-a))
        p,q=P((a+b)/2,h),P((c+d)/2,h)
        top('homes',roof,[P(a,eave),p,q,P(d,eave)])
        top('homes',roof,[p,P(b,eave),P(c,eave),q])
        for l,r,v in [(a,b,p),(c,d,q)]:face('homes',mat,[P(l,eave),P(r,eave),v],P(outward(r-l),0))
    return [i,*np.mean(ends,axis=0).round(5),round(poly.area,3),levels,len(openings),round(bottom,3),round(high,3),round(eave,3),t.get('construction',''),t.get('addr:housenumber','')]
def estimates():
    keep=covered.buffer(1)|buildings.buffer(.6)
    gates=[]
    for i,(p,t) in houses.items():
        if i==128848219:continue
        a,b=nearest_points(p,covered)
        # A single speculative closed entrance faces the nearest public line.
        spans=list(segments(orient(p).exterior))
        begin,end=min(spans,key=lambda ab:Point((ab[0]+ab[1])/2).distance(covered))
        u=unit(end-begin)
        n=outward(u)
        mid=(begin+end)/2
        a,b=nearest_points(Point(mid),covered)
        if a.distance(b)<32:gates.append(LineString([a,b]).buffer(1.65))
        y=Y(mid)
        for radius,offset,m in [(.64,.085,'q04_trim'),(.53,.11,'door_dark')]:
            wall('estimates',m,mid-u*radius+n*offset,mid+u*radius+n*offset,y-.05,y+2.13+radius-.53,n)
    skip=keep|unary_union(gates)
    lines=[]
    for l in fences.values():
        for seg in s.get_parts(l-skip):
            if seg.length<.4:continue
            lines.append(seg)
            for a,b in segments(s.segmentize(seg,3)):
                if np.linalg.norm(b-a)<.08:continue
                n=outward(unit(b-a))
                y1,y2=Y(a),Y(b)
                for sign in (-1,1):
                    c,d=a+n*.032*sign,b+n*.032*sign
                    face('estimates','fence_wood',[P(c,y1-.05),P(d,y2-.05),P(d,y2+1.45),P(c,y1+1.45)],P(n*sign,0))
                stick('estimates','fence_steel',a,.105,y1-.08,y1+1.54)
    avoid=keep|unary_union(lines).buffer(.5)
    p=next(r for r in osm if r['id']==14219698892)['p'][0]
    stick('estimates','plinth_s1_grey',p,1.,Y(p)-.16,Y(p)+.78)
    rng=np.random.RandomState(240920)
    trees=0
    for _ in range(340):
        p=np.array([X,Z])+rng.uniform(4,296,2)
        r=rng.uniform(1.35,3.1)
        if avoid.distance(Point(p))<r+.3:continue
        y=Y(p)
        stick('estimates','bark_trunk',p,.24,y-.16,y+3.5)
        m=['q04_gold','q04_foliage','q04_deep','q04_foliage'][trees%4]
        prev=None
        for level,f in [(0,0),(.5,.9),(1.14,1),(1.94,.7),(2.4,0)]:
            ring=[P(p+r*f*np.array([math.cos(a),math.sin(a)]),y+2+level*r) for a in np.arange(7)*math.tau/7]
            if prev:
                for j in range(7):
                    center=np.mean([ring[j],ring[j-1],prev[j],prev[j-1]],axis=0)
                    face('estimates',m,[prev[j],prev[j-1],ring[j-1],ring[j]],center-P(p,y+2+r))
            prev=ring
        trees+=1
    return trees,sum(line.length for line in lines)
def save(name,materials):
    origin=np.array([X+150,34,Z+150])
    vertices=[]
    parts=[]
    for m,faces in sorted(materials.items()):
        a=np.array(faces)-origin
        normals=np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0])
        normals/=np.linalg.norm(normals,axis=1)[:,None]
        offset=len(vertices)
        for pts,n in zip(a,normals):
            for p in pts:vertices.append([*p,*n])
        parts.append((m,offset,len(vertices)-offset))
    file='q04_'+name+'.bytes'
    with (cache/file).open('wb') as f:
        f.write(struct.pack('<4siii',b'Q01M',1,len(vertices),len(parts)))
        f.write(np.array(vertices,dtype='<f4').tobytes())
        for m,start,count in parts:
            f.write(bytes([len(m)])+m.encode()+bytes.fromhex(palette[m])+struct.pack('<i',count))
            f.write(np.arange(start,start+count,dtype='<i4').tobytes())
    return dict(file=file[:-5]+'obj',origin_world=origin.tolist(),static=True,cache=file,triangles=len(vertices)//3,vertices=len(vertices))
if __name__=='__main__':
    reports()
    terrain()
    csvout('houses','way,X,Z,area_m2,levels_used,entrances,foundation_Y,sill_Y,eave_Y,construction,number',[house(i,p,t) for i,(p,t) in houses.items()])
    count,meters=estimates()
    manifest=dict(quarter_id='Q04',name='Tavda | East of School No. 1',bounds=dict(min_x=X,min_z=Z,max_x=X+300,max_z=Z+300),
        seam_owner_edges=['north','west'],strictly_static=True,unity_obj_x_negated=True,mesh_version=1,seed=240920,terrain='q04_ground.bytes',
        house_ids=sorted(houses),modules=[save(name,materials) for name,materials in layers.items()],
        road_profiles=[dict(id=i,width_m=w,surface=t) for i,(_,l,w,t,m,n) in roads.items()],
        estimates=dict(trees=count,fence_m=round(meters,2),well=1),collider='q04_ground.bytes',preview_only=True)
    (cache/'q04_override.json').write_text(json.dumps(manifest,indent=2)+'\n')
    for p in cache.glob('q04_*'):
        if p.suffix=='.meta':continue
        meta=Path(str(p)+'.meta')
        if not meta.exists():
            guid=hashlib.sha256(('tavda/Q04/'+p.name).encode()).hexdigest()[:32]
            meta.write_text(f'fileFormatVersion: 2\nguid: {guid}\nDefaultImporter:\n  externalObjects: {{}}\n  userData:\n  assetBundleName:\n  assetBundleVariant:\n')
    print(manifest['modules'],manifest['estimates'])
