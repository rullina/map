"""Generate editable Q01 models and bake for the Unity loader. No network access."""
from pathlib import Path
from collections import defaultdict
import json,math,struct,random,hashlib
import numpy as np
import yards,sys
from PIL import Image
from shapely import constrained_delaunay_triangles, get_parts, intersection
from shapely.geometry import box,LineString,Polygon,Point
from shapely.ops import unary_union
from shapely.geometry.polygon import orient

review=[]
def record(owner,name,kind,before):
    review.append(yards.capture(sys.modules[__name__],owner,name,kind,before))

here=Path(__file__).resolve().parent
A=here.parents[1]/'Assets'
S=A/'StreamingAssets'
O=here/'models'
O.mkdir(exist_ok=True)
D=json.loads((here/'source.json').read_text(encoding='utf8'))
info=json.loads((here/'grid.json').read_text())
raw=np.asarray(Image.open(here/'height_Q01.png'),dtype='<u2')
terrain=raw.astype(float)*info['span_m']/65535
X0,Z0=info['min_x'],info['min_z']
dx,dz=info['dx'],info['dz']
def H(p):
    x,z=p
    i,j=(x-X0)/dx,(z-Z0)/dz
    m,n=math.floor(i),math.floor(j)
    a,b,c,d=terrain[n:n+2,m:m+2].flat
    u,v=i-m,j-n
    return a+(b-a)*u+(c-a)*v+max(0,u+v-1)*(a+d-b-c)

q=D['bounds']
Q=box(q['min_x'],q['min_z'],q['max_x'],q['max_z'])
buildings={int(i):Polygon(r['points']) for i,r in D['buildings'].items()}
roads={int(i):LineString(r['points']) for i,r in D['roadways'].items()}
ext={int(i):Polygon(r['points']) for i,r in D['extra'].items()}
nodes={int(i):np.array(p) for i,p in D['nodes'].items()}
allBuildings=unary_union(list(buildings.values())+[Polygon(b['points']) for b in D['other_homes'].values()])
seed=290924
rng=random.Random(seed)
groups=[defaultdict(list) for _ in range(12)]
g=0
def P(p,h):return (p[0],h,p[1])
def unit(v):return v/math.hypot(*v)
def left(v):return np.array([-v[1],v[0]])
def face(mat,*vs):
    for j in range(1,len(vs)-1):
        groups[g][mat].append((vs[0],vs[j],vs[j+1]))
def top(mat,*vs):
    # Unity mesh data uses +Y for outward normals of top surfaces.
    a,b,c=vs[:3]
    if (b[0]-a[0])*(c[2]-a[2])>(b[2]-a[2])*(c[0]-a[0]):vs=vs[::-1]
    face(mat,*vs)
def wall(mat,p,q,y0,y1,y2=None,y3=None):
    # Outward normal on the right of a counterclockwise XZ ring.
    face(mat,P(p,y0),P(p,y1),P(q,y1 if y3 is None else y3),P(q,y0 if y2 is None else y2))
def loops(r):
    pts=list(r.coords)
    for p,q in zip(pts,pts[1:]):yield np.array(p),np.array(q)
def perimeter(mat,poly,h0,h1):
    for p,q in loops(orient(poly).exterior):wall(mat,p,q,h0,h1)
def tile(mat,poly,y):
    for tri in get_parts(constrained_delaunay_triangles(poly)):
        if tri.area>1e-7:
            top(mat,*[P(p,y(p) if callable(y) else y) for p in list(tri.exterior.coords)[:3]])
# Defer the roads, fields and markings. A sole, continuous collider carries all the ground uses.
covers=defaultdict(list)
def drape(mat,poly):
    covers[mat].append(poly)
def triangulate_ground(mat,poly,lift=0.):
    # Intersect *both* half cells, so every rendered triangle follows one collider plane.
    poly=poly.intersection(Q)
    if poly.is_empty:return
    x,z,X,Z=poly.bounds
    for i in range(math.floor((x-X0)/dx),math.floor((X-X0)/dx)+1):
        for j in range(math.floor((z-Z0)/dz),math.floor((Z-Z0)/dz)+1):
            a=X0+i*dx;b=Z0+j*dz
            for corner in [(a,b),(a+dx,b+dz)]:
                t=Polygon([corner,(a+dx,b),(a,b+dz)])
                if poly.intersects(t):
                    for part in get_parts(poly.intersection(t)):
                        if part.area>1e-6: tile(mat,part,lambda p:H(p)+lift)
def rect(c,u,w,l):
    v=left(u)
    return Polygon([c+u*(a*w/2)+v*(b*l/2) for a,b in [(-1,-1),(1,-1),(1,1),(-1,1)]])
E=np.array([1.,0.])
def solid(mat,c,w,d,y0,y1,u=E,bottom=False):
    U=u*w*.5;V=left(u)*d*.5
    r=[c-U-V,c+U-V,c+U+V,c-U+V]
    for i,p in enumerate(r):wall(mat,p,r[(i+1)%4],y0,y1)
    face(mat,*[P(p,y1) for p in r[::-1]])
    if bottom:face(mat,*[P(p,y0) for p in r])
def beam(mat,a,b,w,y0,y1):
    solid(mat,(a+b)/2,math.dist(a,b),w,y0,y1,unit(b-a),True)
def trunk(mat,c,r,b,t,n=7):
    ring=[c+r*np.array([math.cos(i*math.tau/n),math.sin(i*math.tau/n)]) for i in range(n)]
    for i,p in enumerate(ring):wall(mat,p,ring[(i+1)%n],b,t)
    face(mat,*[P(p,t) for p in ring[::-1]])
def window(p,u,w,b,t,school=False):
    # Thin layers are decorative. The structural wall owns the collision.
    v=-left(u)
    a=p-u*w/2+v*.054;d=p+u*w/2+v*.054
    if school:school_finish.glaze(p,u,w,b,t)
    else:wall('glass_s1',a,d,b,t)
    for step in ([-.5,-.14,.18,.5] if school else [-.5,0,.5]):
        m=p+u*(w*step)+v*.085
        wall('trim_window_white',m-u*.034,m+u*.034,b,t)
    for y in ([b,t-.48,t] if school else [b,t]):
        wall('trim_window_white',a+v*.04,d+v*.04,y-.04,y+.04)
    if school:
        solid('trim_limestone',p+v*.12,w+.22,.26,b-.14,b-.042,u,True)
        wall('trim_limestone',a-u*.09+v*.04,d+u*.09+v*.04,t+.041,t+.14)
def hip(mat,c,u,w,d,y,h):
    v=left(u); x=u*w*.5;z=v*d*.5
    a,b,e,f=c-x-z,c+x-z,c+x+z,c-x+z
    if w<d:return hip(mat,c,v,d,w,y,h)
    peak=u*(w-d*.84)*.5
    r,s=P(c-peak,y+h),P(c+peak,y+h)
    top(mat,P(a,y),P(b,y),s,r);top(mat,P(e,y),P(f,y),r,s)
    top(mat,P(b,y),P(e,y),s);top(mat,P(f,y),P(a,y),r)
    beam('roof_ridge',c-peak,c+peak,.16,y+h-.05,y+h+.06)
def fence(a,b,material='metal_fence_dark',ht=1.7,rails=True,*,gate_start=False,gate_end=False):
    delta=b-a;length=math.hypot(*delta)
    if length<.45:return
    u=delta/length;count=math.ceil(length/2.65)
    for j in range(count+1):
        p=a+delta*(j/count)
        ground=H(p)
        solid('metal_fence_dark',p,.10,.10,ground-.27,ground+ht+.09,u)
        if j==0:continue
        other=a+delta*((j-1)/count)
        v=left(u)*.022
        first=gate_start and j==1
        last=gate_end and j==count
        def board(y0,y1):
            h0=H(other);h1=ground
            wall(material,other-v,p-v,h0+y0,h0+y1,h1+y0,h1+y1)
            wall(material,p+v,other+v,h1+y0,h1+y1,h0+y0,h0+y1)
            top(material,P(other-v,h0+y1),P(p-v,h1+y1),P(p+v,h1+y1),P(other+v,h0+y1))
            if first or last:
                # Seat the rail on the line post opposite the gate post.
                c,h=(p-u*.05,h1) if first else (other+u*.05,h0)
                solid(material,c,.022,.07,h+y0-.015,h+y1+.015,u,True)
        if rails:
            board(.24,.31);board(ht-.16,ht-.09)
            stations=np.arange(.20,length/count-.1,.31)
            for i,t in enumerate(stations):
                k=other+u*t;y=H(k)
                # Keep the gate-edge picket intact. Center the others inside both rails.
                if (first and i>0) or (last and i<len(stations)-1):
                    solid(material,k,.036,.022,y+.12,y+ht,u,True)
                    continue
                wall(material,k-u*.018,k+u*.018,y+.12,y+ht)
                wall(material,k+u*.018+v,k-u*.018+v,y+.12,y+ht)
        else:board(-.12,ht)
def fieldLine(a,b,w=.115):
    # Estimated edge wear in metres from opposite ends, clear of the circle crossings.
    length=math.dist(a,b)
    if length<1 or w<=0:
        return drape('paint_sport',LineString([a,b]).buffer(w/2,cap_style=2))
    def edge(p,q,scuffs):
        along=np.subtract(q,p)/length
        side=left(along)
        rim=p+side*(w/2)
        points=[rim]
        for start,span,depth in scuffs:
            if start+span>length-.5:break
            s=rim+along*start
            run=along*span
            loss=side*min(depth,w*.1)
            points.extend((s,s+.22*run-loss,s+.69*run-.6*loss,s+run))
        return points+[q+side*(w/2)]
    first=edge(a,b,[(1.34,.19,.009),(4.17,.08,.006),(4.32,.24,.011),(7.83,.13,.007),(15.63,.21,.009)])
    second=edge(b,a,[(2.21,.12,.006),(6.14,.23,.010),(10.92,.17,.008),(13.25,.09,.006),(17.38,.14,.010)])
    drape('paint_sport',Polygon(first+second))

# Four building parts from OSM. Preserve the complete external outline including the jog at the gym.
sid=291268462
school=buildings[sid]
origin=np.array(school.exterior.coords[20])
entrance=nodes[1754460608]
u=unit(entrance-origin);N=-left(u)
def local(x,n):return origin+x*u+n*N
def roofblock(x,n,w,d,y,dh):
    c=local(x,n)
    solid('trim_limestone',c,w+.32,d+.32,y-.18,y+.03,u,True)
    hip('roof_galvanized',c,u,w+.58,d+.58,y+.025,dh)
from runpy import run_path
school_finish=run_path(str(here.parent/'District20/SCH/school_finish.py'))['SchoolFinish'](face)
def addSchool():
    # Only exposed edges receive windows. Heights are reconstructions, in metres.
    ground=H(entrance)
    base=ground+.55; high=base+7.18; low=base+3.75; gym=base+6.55
    connector=ext[128848234]
    hall=ext[163764143]
    for p,q in loops(orient(school).exterior):
        length=math.dist(p,q);d=unit(q-p);out=-left(d)
        mid=Point((p+q)/2)
        isHall=hall.boundary.distance(mid)<.025
        isLow=connector.boundary.distance(mid)<.025
        y=gym if isHall else low if isLow else high
        wall('plinth_s1_grey',p,q,min(H(p),H(q))-1.25,base)
        wall('wall_s1_white',p,q,base,y)
        school_finish.plaster(p,q,base,y)
        wall('trim_limestone',p+out*.055,q+out*.055,y-.40,y-.25)
        if length<2.8:continue
        if not isLow and not isHall:
            wall('trim_limestone',p+out*.047,q+out*.047,base+3.46,base+3.62)
        gateNodes=[nodes[i] for i in (1754460608,1754460613,1754460614,1754460617)]
        bays=max(1,int(length/(3.35 if isHall else 3.04)))
        for n in range(bays):
            pos=p+(q-p)*((n+.5)/bays)
            if min(math.dist(pos,k) for k in gateNodes)<1.95:continue
            if isHall:
                w,b,t=1.93,base+3.27,base+5.73
                window(pos,d,w,b,t,True)
                # Render estimate. Split the lower lights midway, following the splayed beads in glaze().
                rail=(b+t-.48)/2
                v=school_finish.plane(pos,d)
                bars=(-w/2,-.14*w,.18*w,w/2)
                for x0,x1 in zip(bars,bars[1:]):
                    lo,hi=x0+.034,x1-.034
                    face('trim_window_sch_wash',v(lo,rail-.03,.085),v(lo,rail+.03,.085),
                         v(hi,rail+.03,.085),v(hi,rail-.03,.085))
                    for side in (-1,1):
                        front,back=rail+side*.03,rail+side*.043
                        strip=[v(lo,front,.085),v(hi,front,.085),
                               v(hi-.013,back,.033),v(lo+.013,back,.033)]
                        face('trim_window_sch_return',*(strip if side<0 else strip[::-1]))
            else:
                window(pos,d,1.52,base+.79,base+2.85,True)
                if not isLow:window(pos,d,1.52,base+4.30,base+6.34,True)
    # Close exposed changes in eaves height and cap exact concave outlines.
    for poly,y in [(school.difference(connector.union(hall)),high),(connector,low),(hall,gym)]:
        tile('roof_galvanized',poly,y)
    # Use exact shared edges. The taller wall faces into the low connector.
    for a,b in loops(orient(connector).exterior):
        mid=Point((a+b)/2)
        if school.boundary.distance(mid)>.001:
            upper=gym if hall.boundary.distance(mid)<.001 else high
            wall('wall_s1_white',b,a,low,upper)
            school_finish.plaster(b,a,low,upper,joint=True)
    roofblock(25.055,5.95,50.11,11.90,high,2.27)
    roofblock(4.865,16.57,9.73,16.38,high+.02,1.84)
    roofblock(45.40,16.57,9.43,16.32,high+.02,1.84)
    roofblock(37.50,15.53,6.38,7.31,high-.02,1.20)
    roofblock(45.40,28.86,9.43,8.32,low,.90)
    roofblock(52.44,38.15,23.50,10.27,low+.01,1.12)
    roofblock(71.81,43.48,15.29,22.57,gym,1.62)
    for x,n in [(4,17),(15,5.6),(34,5.6),(46.2,19),(71,41)]:
        y=gym if x>64 else high
        solid('brick_rooftop_vent',local(x,n),.8,.74,y,y+2.55,u)
        solid('plinth_s1_grey',local(x,n),1,.94,y+2.54,y+2.68,u)
    # The node is on the front facade, along the path through gate 2047562343.
    out=-N
    solid('school_door',entrance+out*.09,2.38,.22,base,base+2.69,u)
    for j in [-1,1]:
        wall('glass_s1',entrance+out*.22+u*(j*.56+.42),entrance+out*.22+u*(j*.56-.42),base+.84,base+2.30)
        solid('trim_window_white',entrance+out*.23+j*u*1.22,.11,.15,base,base+2.72,u)
    solid('trim_window_white',entrance+out*.23,2.55,.15,base+2.63,base+2.74,u)
    solid('sign_bordeaux',entrance+out*.13-u*1.94,.80,.13,base+1.12,base+1.73,u,True)
    # Official exterior photo (objects, Pushkina 29). Gabled yellow entrance.
    solid('yellow_canopy',entrance+out*1.26,3.96,2.56,base+2.84,base+2.99,u,True)
    front=entrance+out*2.55
    face('yellow_canopy',P(front+u*1.98,base+2.96),P(front,base+3.72),P(front-u*1.98,base+2.96))
    # Estimated fold. Bridge the 10 mm setback and extend the gable pitch to each eave.
    trim='trim_window_sch_return'
    header=entrance+out*2.54
    ridge=entrance+out*2.60
    chord=base+2.96
    hem=chord-(2.06-1.98)*(3.72-2.96)/1.98
    face(trim,P(front+u*1.98,chord),P(front-u*1.98,chord),P(header-u*1.98,chord),P(header+u*1.98,chord))
    for side in (-1,1):
        a=entrance+side*u*2.06
        top('roof_galvanized',P(a,base+2.97),P(a+out*2.60,base+2.97),P(entrance+out*2.60,base+3.76),P(entrance,base+3.76))
        # Rake and side folds share a mitre. Reverse the fans on the opposite slope.
        inner=side*u*1.98
        corner=P(front+inner,chord)
        tip=P(a+out*2.60,hem)
        eave=P(a+out*2.60,base+2.97)
        face(trim,tip,*(eave,P(ridge,base+3.76),P(ridge,base+3.72))[::side])
        face(trim,tip,*(P(a,hem),P(a,base+2.97),eave)[::side])
        face(trim,tip,*(P(ridge,base+3.72),P(front,base+3.72),corner)[::side])
        face(trim,tip,*(corner,P(header+inner,chord),P(entrance+inner,chord),P(a,hem))[::side])
        solid('yellow_canopy',entrance+side*u*1.64+out*.40,.38,.84,base+2.27,base+2.88,u,True)
    solid('access_button',entrance+u*1.72+out*.09,.22,.14,base+1.02,base+1.32,u)
    solid('handle',entrance+u*1.72+out*.18,.11,.045,base+1.10,base+1.21,u)
    solid('access_button',entrance+u*1.72+out*.07,.38,.05,base+1.43,base+1.65,u)
    for j in [-1,1]:
        solid('metal_fence_dark',entrance+u*1.94*j+out*2.36,.12,.12,base,base+2.95,u)
    solid('porch_concrete',entrance+out*1.26,4.14,2.52,ground-.68,base+.015,u)
    # Estimated abrasion on the risers only (centre, half-width, drop in metres).
    wear=(
        ((-.48,.21,.012),(.16,.27,.016),(.64,.08,.009)),
        ((-.31,.29,.015),(.39,.17,.011)),
        ((-.72,.09,.010),(-.19,.23,.013),(.32,.18,.017)),
        ((-.46,.16,.011),(.09,.31,.014),(.78,.12,.010)),
    )
    for i in range(4):
        c=entrance+out*(2.695+i*.35)
        tread=base-.115*(i+1)
        solid('porch_concrete',c,4.14,.35,ground-.63,tread,u)
        # Seat the perimeter on the front. The render-only centre clears it by 2 mm.
        for x,w,h in wear[i]:
            p=c+out*.175+u*x
            a=P(p-u*w,tread-.003)
            face('trim_window_sch_return',P(p+out*.002,tread-.46*h),a,
                 P(p-u*(.32*w),tread-h),P(p+u*(.53*w),tread-.69*h),
                 P(p+u*w,tread-.004),P(p+u*(.14*w),tread-.001),a)
    for sign in (-1,1):
        for j in (1.0,2.43,3.8):
            p=entrance+out*j+u*sign*2
            y=base+.90-min(1,max(0,(j-2.43)/1.37))*.38
            solid('metal_fence_dark',p,.057,.057,ground-.08,y,u)
        beam('metal_fence_dark',entrance+out+u*sign*2,entrance+out*2.45+u*sign*2,.075,base+.85,base+.92)
        for j in [-1,1]:
            a1=entrance+out*2.43+u*(sign*2+j*.03);b1=a1+out*1.37
            wall('metal_fence_dark',a1,b1,base+.85,base+.92,base+.47,base+.54)
            wall('metal_fence_dark',b1,a1,base+.47,base+.54,base+.85,base+.92)
    # Approximate other exterior doors where an entrance is tagged.
    for code,axis in [(1754460614,u),(1754460613,N),(1754460617,N)]:
        p=nodes[code]
        solid('door_dark',p,1.45,.25,H(p)-.10,base+2.18,axis)
    ring=ext[93323430]
    for a,b in loops(ring.exterior):
        gate_start=math.dist(a,nodes[2047562343])<.10
        gate_end=math.dist(b,nodes[2047562343])<.10
        if gate_start:a=a+unit(b-a)*2.23
        if gate_end:b=b+unit(a-b)*2.23
        fence(a,b,gate_start=gate_start,gate_end=gate_end)
    for s in (-1,1):
        p=nodes[2047562343]+u*s*2.24
        solid('metal_fence_dark',p,.18,.18,H(p)-.33,H(p)+2.12,u)
    # The courts and track are approximate relative proportions, not surveyed vertices.
    pitch=rect(local(1.8,48),u,39.5,20)
    court=rect(local(-27.8,48),u,15.6,25.0)
    court2=rect(local(-22.8,19.0),u,29,14.7)
    interior=rect(local(-7.25,48),u,60.4,26).buffer(1.2,quad_segs=4)
    track=interior.buffer(2.9,quad_segs=6).difference(interior)
    # The school photograph shows a red apron, a separate two-lane loop,
    # curved goal areas and striped frames. Dimensions remain estimates.
    apron=pitch.buffer(1.45,join_style=2)
    drape('stadium_track_clay',track.union(court).union(court2).union(apron.difference(pitch)))
    drape('stadium_grass',pitch)
    for delta in (.09,1.45,2.81):
        drape('paint_sport',interior.buffer(delta,quad_segs=6).boundary.buffer(.048))
    for c in (court,court2):
        drape('paint_sport',c.buffer(-.53).boundary.buffer(.054,join_style=2))
    fieldLine(local(-35.07,48),local(-20.53,48))
    drape('paint_sport',Point(local(-27.8,48)).buffer(1.77,quad_segs=16).boundary.buffer(.052))
    fieldLine(local(1.8,38.07),local(1.8,57.93))
    drape('paint_sport',Point(local(1.8,48)).buffer(2.94,quad_segs=16).boundary.buffer(.063))
    for s in (-1,1):
        x=1.8+s*19.70
        arc=LineString([local(x,46.5),local(x,49.5)]).buffer(4.75,quad_segs=16).boundary
        drape('paint_sport',arc.buffer(.06).intersection(pitch))
        a=local(x,46.5);b=local(x,49.5)
        ground=max(H(a),H(b));y=ground+2.05
        for p in (a,b):
            # A continuous post supports the alternating paint bands.
            solid('goal_white',p,.10,.10,H(p)-.1,ground+2,u)
            for j in range(0,10,2):
                solid('paint_goal',p,.104,.104,ground+.2*j,ground+.2*(j+1),u)
        for j in range(15):
            solid('goal_white' if j%2==0 else 'metal_fence_dark',local(x,46.6+.2*j),.10,.20,y-.05,y+.05,u)
    # Higher protective screens and paired light heads visible on the stadium photograph.
    for side in [-1,1]:
        x=1.8+side*20.11
        for j in range(9):
            a=local(x,37.65+j*20.70/8)
            trunk('court_screen',a,.055,H(a)-.32,H(a)+4.7,6)
        # Fine vertical threads are visual details without collision.
        for j in range(1,80):
            if j%10==0:continue
            a=local(x,37.65+j*20.70/80);b=a+N*.014
            for start,end in ((a,b),(b,a)):
                wall('court_net',start,end,H(a)+.06,H(a)+4.68)
        for j in range(18):
            a=local(x,37.65);b=local(x,58.35);k=.05+j*.27
            wall('court_screen',a,b,H(a)+k,H(a)+k+.024,H(b)+k,H(b)+k+.024)
            wall('court_screen',b,a,H(b)+k,H(b)+k+.024,H(a)+k,H(a)+k+.024)
        a=local(1.8+side*12.0,63.5);h=H(a)
        trunk('metal_pole',a,.096,h-.24,h+8.4)
        solid('metal_pole',a,2.7,.096,h+8.3,h+8.42,u)
        for sign in (-1,1):
            p=a+sign*.48*u
            for start,end,lo,hi in [(a,p,7.65,8.3),(p,a,8.3,7.65)]:
                wall('lamp_brace',start,end,h+lo,h+lo+.05,h+hi,h+hi+.05)
        for off in (-1,1):solid('goal_white',a+u*off,.75,.33,h+8.16,h+8.38,u,True)
    return track.union(interior).union(court2)
sport=addSchool()
# Q01 carries centre lines from every intersecting chunk, including both Kalinina ways.
g=5
roadLayers=defaultdict(list)
for i,line in roads.items():
    r=D['roadways'][str(i)]
    mat='sidewalk_grey' if r['highway']=='footway' else {'asphalt':'paving_asphalt','sand':'sand_road','unpaved':'gravel_road'}.get(r['surface'],'unpaved_estimate')
    roadLayers[mat].append(line.buffer(r['width_m']/2,cap_style=2,join_style=2))
# Join the mapped crossing and the junction at the end of a footway.
roadLayers['sidewalk_grey'].append(LineString([(-1197.48,-302.53),(-1187.5,-302)]).buffer(1.,cap_style=2))
roadLayers['sidewalk_grey'].append(rect(nodes[1558035944]+np.array([5.3,0]),N,8.,2.5))
roadLayers['gravel_road'].append(rect(local(47,-25.45),u,44.,10.45).buffer(.30,quad_segs=4))
area=Polygon()
for mat in ['paving_asphalt','sand_road','gravel_road','unpaved_estimate','sidewalk_grey']:
    layer=unary_union(roadLayers[mat]).intersection(Q)
    drape(mat,layer.difference(area))
    area=area.union(layer)
cross=nodes[1450316728]
d=unit(np.array([-1338.69,-353.98])-np.array([-1345.43,-330.86]))
# West-side rail, sign and alternating paint observed on Rabochaya (WEB-12).
# Keep inferred paint on asphalt. Do not emboss a speed hump from a warning sign.
asphalt=unary_union(roadLayers['paving_asphalt'])
for step in range(-4,5):
    stripe=rect(cross+left(d)*(step*.81),d,3.4,.44)
    drape('paint_crossing',stripe.intersection(asphalt))
    if step<4:
        gap=rect(cross+left(d)*((step+.5)*.81),d,3.4,.36)
        drape('paint_yellow',gap.intersection(asphalt))
axis=roads[132737931]
for sign in (-1,1):
    segment=LineString([cross+sign*d*2.2,cross+sign*d*15])
    drape('paint_crossing',axis.intersection(segment.buffer(1.6,cap_style=2)).buffer(.052,cap_style=2))
# Light shoulder bands follow soft roads and stop at every other surface.
soft=unary_union(roadLayers['gravel_road']+roadLayers['sand_road']+roadLayers['unpaved_estimate'])
# Match Q02 shoulders on the Kirova approach before clipping the skew crossing.
kirova=roads[245779802].buffer(D['roadways']['245779802']['width_m']/2,cap_style=2,join_style=2)
apron=soft.union(kirova).buffer(.65,join_style=2).difference(area).intersection(Q).difference(allBuildings)
drape('road_shoulder',apron)
# Two wheel paths, tonal variation only. No invented potholes, depths or ditch lines.
for i in (46033690,129834803,93323493,129876268,168349910):
    line=roads[i];rest=unary_union([r.buffer(D['roadways'][str(k)]['width_m']*.7) for k,r in roads.items() if k!=i])
    for sign in [-1,1]:
        mark=line.offset_curve(.92*sign,join_style=2).buffer(.23,cap_style=2,join_style=2)
        drape('road_worn',mark.difference(rest))
g=6
import crossing
crossing.build(sys.modules[__name__],cross,d)
p=nodes[1558035944]+left(d)*4.95
trunk('metal_pole',p,.063,H(p)-.32,H(p)+2.88)
solid('sign_bus_blue',p,.58,.10,H(p)+2.23,H(p)+2.96,left(d),True)
solid('trim_window_white',p,.43,.12,H(p)+2.36,H(p)+2.83,left(d),True)
solid('metal_fence_dark',p,.31,.135,H(p)+2.47,H(p)+2.68,left(d),True)

# Reuse the measured footprints, grouping and wall palette of the submitted model.
# Roof colour families and silhouettes are illustrative, not a cadastral attribute.
roofChoices=['roof_slate_dark','roof_galvanized','roof_brown','roof_steel','roof_weathered']
roofVariants={274846285:'roof_red',274846174:'roof_blue',274846130:'roof_blue',873129314:'roof_steel',
              274846134:'roof_red',873129315:'roof_galvanized',873129316:'roof_galvanized',
              1451553070:'roof_galvanized',274846211:'roof_red',274846161:'roof_weathered',
              274846157:'roof_slate_dark',274846165:'roof_red',274846171:'roof_red',
              334456645:'roof_weathered',274846283:'roof_green',873129313:'roof_brown',873129262:'roof_steel'}
def house(i,r,poly):
    industrial=i in (873129315,873129316,1451553070)
    mat=r['material'] if not industrial else 'wall_industrial'
    ring=orient(poly).exterior
    spans=list(loops(ring))
    ground=max(H(p) for p,q in spans)
    z0=ground+.42;z1=z0+(4.13 if industrial else rng.uniform(2.78,3.14))
    c=np.array(poly.centroid.coords[0])
    for a,b in spans:
        wall('plinth_s1_grey',a,b,min(H(a),H(b))-1.12,z0)
        wall(mat,a,b,z0,z1)
    a,b=max(spans,key=lambda pair: math.dist(*pair));ax=unit(b-a);w=math.dist(a,b);d=poly.area/w
    # One timber or metal roof per house, with raised ridge and fascia.
    rm=roofVariants.get(i,rng.choice(roofChoices))
    if i==274846165:
        rng.uniform(.21,.31)  # Keep the existing random stream for unrelated properties.
        yards.roof_47(sys.modules[__name__],z1+.06)
    else:solid('fascia',c,w+.39,d+.39,z1-.10,z1+.06,ax,True)
    if industrial or i%3==0:hip(rm,c,ax,w+.55,d+.55,z1+.06,d*(.11 if industrial else .195))
    elif i!=274846165:
        dep=left(ax)*(d+.51)*.5;run=ax*(w+.51)*.5;y=z1+.06
        peak=y+min(2.64,d*rng.uniform(.21,.31))
        for sign in [-1,1]:
            a0=c-run+sign*dep;b0=c+run+sign*dep
            top(rm,P(a0,y),P(b0,y),P(c+run,peak),P(c-run,peak))
            end=c+run*sign
            face(mat,P(end+dep*sign,y),P(end-dep*sign,y),P(end,peak))
        beam('roof_ridge',c-run,c+run,.15,peak-.05,peak+.045)
    if not industrial and i!=274846165:
        pt=c+ax*w*.24+left(ax)*d*.24
        solid('brick_rooftop_vent',pt,.48,.54,z1,z1+min(d*.23,2.36)+.62,ax)
    near=min(range(len(spans)),key=lambda j:area.distance(Point(sum(spans[j])*.5)))
    for j,(a,b) in enumerate(spans):
        v=unit(b-a);out=-left(v);l=math.dist(a,b)
        n=max(1,int(l/(4.0 if industrial else 3.3)))
        for k in range(n):
            pos=a+(b-a)*(k+.5)/n
            if k==0 and j==(near+1)%4 and not industrial:
                solid('door_dark',pos+out*.04,1.02,.13,z0,z0+2.18,v)
                solid('porch_concrete',pos+out*.55,1.45,1.1,H(pos)-.35,z0+.03,v)
                solid('canopy_metal',pos+out*.52,1.67,1.11,z0+2.35,z0+2.48,v,True)
            elif industrial and j==near:
                solid('garage_metal',pos+out*.05,min(3.5,l/n-.23),.13,H(pos)-.21,z0+3.14,v)
            else:window(pos,v,1.26,z0+(.85 if not industrial else 2.2),z0+(2.26 if not industrial else 3.15))
for i,r in D['buildings'].items():
    i=int(i)
    if i==sid:continue
    g=r['module']
    start=yards.mark(sys.modules[__name__])
    house(i,r,buildings[i])
    if any(owner==i for owner,*_ in yards.records):record(i,str(i)+'_house','proxy',start)

# Keep mapped perimeters only. Do not draw a box around every house across alleys.
g=6
fenceLines=[]
for i in (93323443,93323520,93323527,93323537,93323553,93323567,93323468):
    line=ext[i].boundary.intersection(Q.buffer(-.08)).difference(allBuildings.buffer(.65)).difference(area.buffer(.66))
    for part in get_parts(line):
        if part.geom_type!='LineString':continue
        for a,b in loops(part):
            if math.dist(a,b)<1.:continue
            if i==93323468:fence(a,b,ht=1.55)
            else:
                # Reconstructed yard openings, not a map of individual driveways.
                delta=unit(b-a);n=max(1,round(math.dist(a,b)/22))
                for j in range(n):
                    u0=a+(b-a)*j/n;u1=a+(b-a)*(j+1)/n
                    if math.dist(u0,u1)>9: u1=u1-delta*3.15
                    mat=rng.choice(['fence_wood','fence_steel','fence_grey'])
                    height=rng.uniform(1.18,1.59)
                    for segment in get_parts(LineString([u0,u1]).difference(yards.access)):
                        for start,end in loops(segment):fence(start,end,mat,height,False)
            fenceLines.append(LineString([a,b]))
# No synthetic outbuildings. Vegetation is a separately switchable reconstruction.
g=7
obstacles=allBuildings.buffer(.78).union(area.buffer(1.5)).union(unary_union(fenceLines).buffer(.45)).union(ext[93323430])
def ellipsoid(c,y,r,ht,mat,n=7):
    # Fixed seed and low-poly rings, no wind or animation.
    theta=rng.random()*math.tau; rings=[]
    for dy,frac in [(-.64,.73),(.02,1),(.67,.67)]:
        ring=[]
        for j in range(n):
            th=theta+j*math.tau/n+dy*.27
            pos=c+np.array([math.cos(th),math.sin(th)])*r*frac*rng.uniform(.88,1.10)
            ring.append(P(pos,y+(dy+rng.uniform(-.09,.09))*ht))
        rings.append(ring)
    for j in range(n):
        k=(j+1)%n
        for r1,r2 in zip(rings,rings[1:]):
            face(mat,r1[j],r2[j],r2[k],r1[k])
        face(mat,rings[-1][j],P(c,y+ht),rings[-1][k])
        face(mat,rings[0][k],P(c,y-ht),rings[0][j])
trees=[]
# Record accepted placements only. No random draws or changes to the mesh.
plant_inventory=[]
# Advance the original random stream and spacing checks even for suppressed previews.
suppressed=0
def plant(c,size,shrub=False):
    global suppressed
    if not yards.survey.intersects(Point(c).buffer(size)):
        return preview_plant(c,size,shrub)
    tmp=groups[7]
    groups[7]=defaultdict(list)
    n=len(plant_inventory)
    try:
        preview_plant(c,size,shrub)
        if len(plant_inventory)>n:
            suppressed+=int(plant_inventory.pop()[0]=='tree')
    finally:groups[7]=tmp

def preview_plant(c,size,shrub):
    if not Q.buffer(-size*.65).contains(Point(c)) or area.distance(Point(c))<.99:return
    if allBuildings.distance(Point(c))<size*.72 or sport.distance(Point(c))<size*.45:return
    if min([math.dist(c,p) for p in trees]+[200])<size*.75:return
    y=H(c)
    plant_inventory.append(('bush' if shrub else 'tree',*c,y,size))
    if shrub:ellipsoid(c,y+size*.40,size,size*.68,'bush_green',5)
    else:
        trees.append(c)
        hh=size*rng.uniform(2.55,3.45); trunk('bark_trunk',c,.07*size,y-.38,y+hh*.67)
        mat=rng.choice(['foliage_olive','foliage_green','foliage_dark','foliage_lime'])
        ellipsoid(c,y+hh*.69,size,hh*.39,mat)
        for side in (-1,1):
            off=np.array([side*size*.49,rng.uniform(-.34,.34)*size])
            ellipsoid(c+off,y+hh*rng.uniform(.49,.72),size*.68,hh*.22,mat,5)
# Landscape bands from the school yard. Species and individual stems are inferred.
for j in range(17):plant(local(-49+rng.uniform(-1,1),-11+4.75*j),rng.uniform(1.38,2.10))
for j in range(14):plant(local(-41+j*4.72,-9+rng.uniform(-1.3,1.3)),rng.uniform(2.3,3.68))
for j in range(18):plant(local(rng.uniform(-41,-7),rng.uniform(-8,9.5)),rng.uniform(2.5,4.38))
for j in range(34):plant(local(rng.uniform(52,70),rng.uniform(-10,10)),rng.uniform(1.24,2.46))
for j in range(32):plant(local(rng.uniform(59,79),rng.uniform(8,30)),rng.uniform(1.04,2.04),True)
for j in range(21):plant(local(-43+j*4.48,68+rng.uniform(-1,1)),rng.uniform(1.4,2.05),True)
for j in range(695):
    c=np.array([rng.uniform(-1369,-1069),rng.uniform(-506,-206)])
    if obstacles.distance(Point(c))<1.65 or ext[93323564].contains(Point(c)):continue
    if j<400:plant(c,rng.uniform(1.35,3.34))
    else:plant(c,rng.uniform(.7,1.68),True)

# Exact terrain uses the same two triangles in each DEM cell as the draped streets.
g=9
import streetscape
streetscape.decorate(sys.modules[__name__])
g=8
# Each visible material owns a disjoint area. No gap/step and no hidden duplicate surface.
occupied=Polygon()
for g,materials in [(5,['paving_asphalt','sand_road','gravel_road','unpaved_estimate','sidewalk_grey']),
                    (0,['stadium_grass','stadium_track_clay']),(5,['road_shoulder'])]:
    for mat in materials:
        poly=unary_union(covers[mat]).intersection(Q).difference(occupied)
        triangulate_ground(mat,poly)
        occupied=occupied.union(poly)
occupied=yards.build(sys.modules[__name__],occupied,record)
g=8
triangulate_ground('terrain_grass',Q.difference(occupied))
# The decals are visual only. Merge intersecting paint to avoid coplanar overlap.
for g,mat,offset in [(0,'paint_sport',.023),(5,'paint_crossing',.021),(5,'paint_yellow',.021),(5,'road_worn',.017)]:
    triangulate_ground(mat,unary_union(covers[mat]),offset)
# The uncropped interior of every DEM facet is continuous under every visible surface.
g=8
triangulate_ground('_walk',Q)
walk=groups[8].pop('_walk')
walkVertices={}
walkIndices=[]
for tri in walk:
    for x,y,z in tri:
        key=tuple(round(float(w),5) for w in (x+1219,y-35,z+356))
        walkIndices.append(walkVertices.setdefault(key,len(walkVertices)))

D['modules'].extend([dict(file='q01_vegetation.obj',origin_world=[-1219.,35.,-356.]),
                     dict(file='q01_ground.obj',origin_world=[-1219.,35.,-356.]),
                     dict(file='q01_optional.obj',origin_world=[-1219.,35.,-356.])])
import interior
studyRooms=interior.build(sys.modules[__name__])
for j in (1,2):D['modules'].append(dict(file=f'q01_floor_{j}.obj',origin_world=[-1219.,35.,-356.]))
colors={k:v for k,v in (line.split() for line in (here/'palette.txt').read_text().splitlines() if line.strip())}
colors.update(school_finish.colors)
def bake():
    out=S/'quarters'
    out.mkdir(parents=True,exist_ok=True)
    cfg={'quarter_id':'Q01','name':'Школа № 1 имени А. С. Пушкина · Пушкина, 29','bounds':q,
         'seam_owner_edges':['north','west'],'strictly_static':True,'unity_obj_x_negated':True,
         'mesh_version':1,'seed':seed,'terrain':'q01_ground.bytes','house_ids':sorted(buildings),
         'road_profiles':[{'id':int(i),'width_m':r['width_m'],'surface':r['surface']} for i,r in D['roadways'].items()],
         'walk_vertices':list(walkVertices),'walk_triangles':walkIndices,'modules':[]}
    for j,(spec,model) in enumerate(zip(D['modules'],groups)):
        name=spec['file'][:-4];obj=O/spec['file'];mtl=obj.with_suffix('.mtl')
        count=0;verts={};ranges={};faces=[]
        with mtl.open('w',encoding='ascii',newline='\n') as m:
            for key,ts in sorted(model.items()):
                kd=[q/255 for q in bytes.fromhex(colors[key])]
                m.write('newmtl '+key+'\nKd %.6f %.6f %.6f\nKa 0.1 0.1 0.1\nillum 2\n\n'%tuple(kd))
                t=np.round(np.asarray(ts)-spec['origin_world'],5)
                normals=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
                nr=np.linalg.norm(normals,axis=1)
                # Shared indexed vertices within a flat face.
                ids=[]
                for tri,n,mag in zip(t,normals,nr):
                    if mag<.000001:continue
                    face_ids=[verts.setdefault(tuple(p)+tuple(np.round(n/mag,6)),len(verts)) for p in tri]
                    ids.extend(face_ids)
                ranges[key]=ids
        with obj.open('w',encoding='ascii',newline='\n') as f:
            f.write('# Tavda Q01 | X reflected, winding reversed for OBJ | 1 m\nmtllib '+mtl.name+'\no '+name+'\n')
            for x,y,z,*_ in verts:f.write('v %.5f %.5f %.5f\n'%(-x,y,z))
            for _,_,_,x,y,z in verts:f.write('vn %.6f %.6f %.6f\n'%(-x,y,z))
            for key,ids in ranges.items():
                f.write('usemtl '+key+'\n')
                for a,b,c in np.array(ids).reshape(-1,3)+1:
                    f.write(f'f {a}//{a} {c}//{c} {b}//{b}\n')
        cache=out/(name+'.bytes')
        # No transforms or importer-dependent scale in the Unity runtime cache.
        with cache.open('wb') as f:
            f.write(b'Q01M');f.write(struct.pack('<iii',1,len(verts),len(ranges)))
            f.write(np.array(list(verts),dtype='<f4').tobytes())
            for key,ids in ranges.items():
                f.write(bytes([len(key)])+key.encode('ascii')+bytes.fromhex(colors[key]))
                f.write(struct.pack('<i',len(ids)));f.write(np.array(ids,dtype='<i4').tobytes())
        spec.update(static=True,cache=cache.name,triangles=sum(len(rr)//3 for rr in ranges.values()),vertices=len(verts))
        cfg['modules'].append(spec)
        print(name,spec['vertices'],spec['triangles'])
    (here/'rooms.json').write_text(json.dumps(dict(status='hypothesis',units='m',rooms=studyRooms),indent=2)+'\n')
    cfg['total_triangles']=sum(s['triangles'] for s in cfg['modules'])
    cfg['illustrative_trees']=len(trees)-suppressed
    with (here/'plants.csv').open('w',encoding='utf8',newline='') as inventory:
        inventory.write('kind,x,z,y,size_parameter_m\n')
        for kind,x,z,y,size in plant_inventory:
            inventory.write(f'{kind},{x:.3f},{z:.3f},{y:.3f},{size:.3f}\n')
    print('Total',cfg['total_triangles'],'trees',len(trees)-suppressed)
    (out/'q01_override.json').write_text(json.dumps(cfg,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def write_exits():
    """Measure exits on the same source axes and terrain used to bake the meshes."""
    import csv
    path=here.parents[1]/'docs/Q01/seams.csv'
    with path.open(encoding='utf-8-sig',newline='') as stream:
        rows=list(csv.reader(stream))
    lo,top,hi,bottom=Q.bounds
    sides={'N':[(lo,top),(hi,top)],'S':[(lo,bottom),(hi,bottom)],
           'W':[(lo,top),(lo,bottom)],'E':[(hi,top),(hi,bottom)]}
    seen=set()
    for row in rows[1:]:
        side,_,way=row[:3]
        line=roads[int(way)]
        point=line.intersection(LineString(sides[side]))
        if point.geom_type!='Point' or point.is_empty:
            raise ValueError(f'Expected one {side} exit for {way}')
        seen.add((side,int(way)))
        distance=line.project(point)
        tangent=np.array(line.interpolate(distance+.01).coords[0])-np.array(line.interpolate(distance-.01).coords[0])
        if Q.contains(line.interpolate(distance+.01)):
            tangent=-tangent
        x,z=point.coords[0]
        ground=round(H([x,z]),7)
        road=D['roadways'][way]
        row[4:]=[round(x,7),round(z,7),round(58.04342-z/111319.490793,9),round(65.274283+x/58918.784086,9),
                 ground,ground,round(math.degrees(math.atan2(tangent[0],-tangent[1]))%360,6),
                 road['width_m'],road['surface']]
    if len(seen)!=len(rows)-1 or seen!={(side,i) for side,segment in sides.items()
            for i,line in roads.items() if line.intersects(LineString(segment))}:
        raise ValueError('Review missing or duplicate exit IDs before baking')
    with path.open('w',encoding='utf-8-sig',newline='') as stream:
        csv.writer(stream,lineterminator='\n').writerows(rows)


if __name__=='__main__':
    yards.audit(sys.modules[__name__])
    bake()
    write_exits()
    if '--yards' in sys.argv:
        dest=Path(sys.argv[sys.argv.index('--yards')+1])
        dest.write_text(json.dumps(dict(reviews=review,colors=colors)),encoding='utf8')
