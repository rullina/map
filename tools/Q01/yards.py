"""Manual satellite observations. No imagery required or embedded."""
import math
from pathlib import Path
import numpy as np
from shapely.geometry import Polygon, LineString, Point
from shapely.ops import unary_union

def world(u,v):
    lon=(178587+u/256)/262144*360-180
    lat=math.degrees(math.atan(math.sinh(math.pi*(1-2*(78892+v/256)/262144))))
    return np.array([(lon-65.274283)*58918.784086,(58.04342-lat)*111319.490793])

def points(values):
    return [world(*p) for p in zip(values[::2],values[1::2])]

survey=Polygon(points([-107,-78,-7,-62,23,-85,113,-83,135,-47,260,-17,235,166,
                       209,231,109,211,32,227,-26,209,-142,149,-122,71,-112,-24]))
records=[]
for line in Path(__file__).with_name('yards.txt').read_text().splitlines():
    if not line or line.startswith('#'):continue
    kind,name,*values=line.split()
    if kind=='@':
        owner=int(name)
        label=values[0]
        continue
    values=list(map(float,values))
    xy=points(values)
    assert len(values)%2==int(kind in ('cap','crown'))
    records.append((owner,label+'_'+kind+'_'+name,kind,xy,values[-1]*.31606))
assert len(set(t[1] for t in records))==len(records)

# Access masks cover the observed approach and a small clearance at the fence.
access=unary_union([Polygon(xy).buffer(.28) for _,name,_,xy,_ in records
                    if name in ('K45_track_gate','K47_pale_apron')])

def roof_47(m,eaves):
    # Two intersecting red spans observed in 2021 and 2024. Vertical profile provisional.
    origin=world(62,137)
    u=m.unit(np.array([1.,.30]))
    v=m.left(u)
    def xy(a,b):return origin+u*a+v*b
    def p(a,b,h=0):return m.P(xy(a,b),eaves+h)
    def plane(*points):m.top('roof_red',*points)
    # A lower north ridge dies into two valleys on the south slope.
    a,b,c,d=p(0,0),p(9,0),p(9,8.55),p(16.7,8.55)
    e,f=p(16.7,20.65),p(0,20.65)
    j=p(0,8.55)
    peak=p(4.5,0,1.8)
    joint=p(4.5,13.05,1.8)
    l,r=p(0,14.6,2.42),p(16.7,14.6,2.42)
    plane(a,peak,joint,j)
    plane(peak,b,c,joint)
    plane(j,joint,l)
    plane(joint,r,l)
    plane(joint,c,d,r)
    plane(l,r,e,f)
    for pts in [(a,b,peak),(d,e,r),(f,j,l)]:m.face('fascia',*pts[::-1])
    for x,y,h in [(xy(4.5,0),xy(4.5,13.05),1.8),(xy(0,14.6),xy(16.7,14.6),2.42)]:
        m.beam('roof_red',x,y,.12,eaves+h-.04,eaves+h+.06)
    # Separable envelope below the new roof. No inferred openings in the unobserved wing.
    ring=Polygon([xy(.48,.48),xy(8.48,.48),xy(8.48,19.98),xy(.48,19.98)])
    m.perimeter('annex_siding',ring,min(m.H(pt) for pt in ring.exterior.coords)-.18,eaves-.10)
    m.solid('fascia',xy(4.5,10.325),9,20.65,eaves-.13,eaves,u,True)
    m.solid('fascia',xy(12.85,14.6),7.70,12.1,eaves-.13,eaves,u,True)
    # The original OSM shell has no surveyed rear extension.
    assert m.Q.contains(ring) and m.allBuildings.disjoint(ring)

# Allocate one surface per patch. Preserve existing paths and the original walk mesh.
materials={'pale':'yard_pale','track':'yard_track','green':'yard_green',
           'olive':'yard_olive','loam':'yard_loam','earth':'yard_earth'}
def build(m,occupied,save):
    # Reserve one imagery pixel of the shared ground until both cells confirm a continuation.
    traced=m.Q.buffer(-.32)
    for owner,name,kind,xy,size in sorted(records,key=lambda r:list(materials).index(r[2]) if r[2] in materials else -1):
        assert owner in m.buildings
        before=mark(m)
        if kind=='crown':
            m.g=7
            c=xy[0]
            r=min(size,m.allBuildings.distance(Point(c))-.26,m.Q.boundary.distance(Point(c))-.14)
            if r<.48 or not m.Q.contains(Point(c)):continue
            # A canopy footprint, not a claim about individual stems or species.
            h=m.H(c)
            m.ellipsoid(c,h+r*.52,r*.79,r*.66,'bush_green',10)
            for du,dv,scale,mat in [(-.34,.21,.61,'foliage_dark'),(.33,-.16,.63,'foliage_green'),(.02,.14,.71,'foliage_olive')]:
                m.ellipsoid(c+r*np.array([du,dv]),h+r*(1.16+du*.45),r*scale,r*scale*1.2,mat,10)
        elif kind=='cap':
            # Pale roof-like strips. Their type and height remain open.
            a,b=xy
            axis=m.unit(b-a)
            c=(a+b)/2
            w=math.dist(a,b)
            shape=m.rect(c,axis,w,size)
            if m.allBuildings.distance(shape)<.4 or not m.Q.contains(shape):continue
            ys=[m.H(p) for p in shape.exterior.coords]
            m.g=6
            h=max(ys)+min(1.9,.54*size+.36)
            m.solid('fence_grey',c,w-.14,size-.14,min(ys)-.12,h,axis)
            m.solid('roof_garden',c,w,size,h-.02,h+.08,axis,True)
            for q in (a,b):
                m.solid('fascia',q,.07,size+.04,h-.08,h+.1,axis,True)
        elif kind=='edge':
            # Dark linear signatures. No high collision wall on an ambiguous boundary.
            m.g=8
            geom=LineString(xy).buffer(.19,cap_style=2,join_style=2)
            geom=geom.intersection(traced).difference(m.allBuildings.buffer(.32)).difference(occupied)
            m.triangulate_ground('yard_edge',geom)
            occupied=occupied.union(geom)
        else:
            m.g=8
            shape=Polygon(xy)
            assert shape.is_valid,name
            geom=shape.intersection(traced).difference(m.allBuildings.buffer(.12)).difference(occupied)
            m.triangulate_ground(materials[kind],geom)
            occupied=occupied.union(geom)
        save(owner,name,kind,before)
    return occupied

def mark(m):
    return {(i,k):len(v) for i,group in enumerate(m.groups) for k,v in group.items()}

def capture(m,owner,name,kind,before):
    data={k:v[before.get((m.g,k),0):] for k,v in m.groups[m.g].items() if len(v)>before.get((m.g,k),0)}
    if not data:raise ValueError('No visible geometry for '+name)
    return dict(owner=owner,name=name,kind=kind,mesh=data)


def audit(m):
    from collections import Counter
    from shapely.geometry import MultiPoint
    review=m.review
    assert len({r['owner'] for r in review})==10
    assert len({r['name'] for r in review})==len(review)
    assert {name for _,name,*_ in records}-{r['name'] for r in review}=={
        'K43_crown_corner','K45_crown_side'}
    assert sum(r['kind']=='proxy' for r in review)==10
    counts=Counter(r['owner'] for r in review if r['kind']!='proxy')
    assert min(counts.values())>=6 and len(counts)==10
    # No generated fence across a visible gate or apron.
    interior=access.buffer(-.18)
    for mat in ('fence_wood','fence_grey','fence_steel','metal_fence_dark'):
        for tri in m.groups[6][mat]:
            assert not interior.intersects(MultiPoint([(x,z) for x,y,z in tri]).convex_hull),mat
    caps=[]
    for r in review:
        if r['kind']=='cap':
            shape=MultiPoint([(x,z) for t in r['mesh']['roof_garden'] for x,y,z in t]).convex_hull
            assert shape.disjoint(m.allBuildings) and all(shape.disjoint(s) for s in caps)
            caps.append(shape)
    assert len(caps)==13
    assert not any(survey.intersects(Point(x,z)) for _,x,z,*_ in m.plant_inventory)
    print('Yard audit:',len(counts),'sites,',sum(counts.values()),'features,',len(caps),'separate covers, two clear approaches')
