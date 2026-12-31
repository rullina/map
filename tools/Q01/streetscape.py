"""Q01 temporary elements and place markers. Coordinates are local to the school facade.
No photographic textures. These objects are reconstructions, not surveyed inventory."""
import math
import numpy as np

# Text, height above ground, line width and row height in metres.
ENTRANCE_LABELS = (
    ('ШКОЛА 1', 1.997, .674, .021),
    ('ПУШКИНА 29', 1.80, .686, .015),
)


# Original condensed outlines. One 50 x 90 design box per legacy five-column slot.
# Coordinates run right and up. Six numbers give cubic controls and the endpoint.
_OUTLINES = {
    'Ш': [[(0,90),(9,90),(9,9),(20.5,9),(20.5,90),(29.5,90),(29.5,9),(41,9),(41,90),(50,90),(50,0),(0,0)]],
    'К': [[(0,0),(0,90),(10,90),(10,49),(16,49),(38,90),(49,90),(24,45),(50,0),(38,0),(16,40),(10,40),(10,0)]],
    'О': [[(25,0),(7,0,0,14,0,45),(0,76,7,90,25,90),(43,90,50,76,50,45),(50,14,43,0,25,0)],
          [(25,9),(36,9,40,19,40,45),(40,71,36,81,25,81),(14,81,10,71,10,45),(10,19,14,9,25,9)]],
    'Л': [[(0,0),(0,9),(10,9,11,17,12,54),(13,90),(50,90),(50,0),(40,0),(40,81),(22,81),
           (21,51),(20,11,18,0,0,0)]],
    'А': [[(0,0),(19,90),(31,90),(50,0),(40,0),(35,24),(15,24),(10,0)],
          [(17,33),(33,33),(25,75)]],
    '1': [[(10,0),(10,9),(22,9),(22,77),(10,67),(10,79),(23,90),(32,90),(32,9),(40,9),(40,0)]],
    'П': [[(0,0),(0,90),(50,90),(50,0),(40,0),(40,81),(10,81),(10,0)]],
    'У': [[(0,90),(11,90),(27,41),(40,90),(50,90),(30,20),(26,6,21,0,9,0),(4,0),(4,9),(9,9),
           (16,9,19,14,22,26)]],
    'И': [[(0,0),(0,90),(10,90),(10,23),(39,90),(50,90),(50,0),(40,0),(40,67),(11,0)]],
    'Н': [[(0,0),(0,90),(10,90),(10,51),(40,51),(40,90),(50,90),(50,0),(40,0),(40,42),(10,42),(10,0)]],
    '2': [[(0,0),(0,9),(25,41),(36,55,39,60,39,68),(39,77,34,81,25,81),(16,81,11,76,10,64),
           (0,65),(1,82,9,90,25,90),(40,90,49,82,49,68),(49,56,44,49,33,35),(12,9),(50,9),(50,0)]],
    '9': [[(9,0),(9,9),(27,9,37,21,39,41),(35,36,30,33,22,33),(8,33,0,43,0,60),
           (0,79,9,90,25,90),(42,90,50,77,50,52),(50,18,35,0,9,0)],
          [(25,42),(34,42,39,50,39,61),(39,74,34,81,25,81),(16,81,10,74,10,61),(10,49,15,42,25,42)]],
}


def _ring(commands):
    points = [np.array(commands[0])]
    for command in commands[1:]:
        if len(command) == 2:
            points.append(np.array(command))
        else:
            a = points[-1]
            b,c,d = np.reshape(command, (3,2))
            for t in np.arange(1,9) / 8:
                s = 1-t
                points.append(s**3*a + 3*s*s*t*b + 3*s*t*t*c + t**3*d)
    return np.array(points)


def plaque_shapes():
    from shapely.geometry import Polygon
    from shapely.geometry.polygon import orient
    for text, bottom, width, row in ENTRANCE_LABELS:
        step = width / (6*len(text)-1)
        for index, char in enumerate(text):
            if char == ' ':
                continue
            start = (index*6*step-width/2, bottom)
            rings = [start + _ring(path)*(step/10, 7*row/90) for path in _OUTLINES[char]]
            yield orient(Polygon(rings[0], rings[1:]))


def plaque_letters(m, center, ground):
    from shapely import constrained_delaunay_triangles, get_parts
    from shapely.geometry.polygon import orient

    def vertex(xy, depth):
        return m.P(center + xy[0]*m.u - depth*m.N, ground + xy[1])

    for glyph in plaque_shapes():
        # CCW in displayed (+u, +Y) gives -N. Return the sides into the board
        # by 0.5 mm. No coplanar back caps or overlapping stroke rectangles.
        for tri in get_parts(constrained_delaunay_triangles(glyph)):
            m.face('print_gold', *(vertex(p,.208) for p in orient(tri).exterior.coords[:3]))
        for ring in (glyph.exterior, *glyph.interiors):
            for a,b in zip(ring.coords, ring.coords[1:]):
                m.face('print_gold', vertex(a,.208), vertex(a,.1945), vertex(b,.1945), vertex(b,.208))


def decorate(m):
    u,N,at=m.u,m.N,m.local
    H,face,solid,P=m.H,m.face,m.solid,m.P
    ground=H(m.entrance)
    c=m.entrance-N*.202-u*1.94
    for off in (-.26,.26):solid('print_gold',c,.77,.006,ground+1.975+off,ground+1.986+off,u)
    plaque_letters(m,m.entrance-u*1.94,ground)
    # Estimated tubular pulls in metres. Sweep from the lower seat up to the upper one.
    for offset in (-.67,.67):
        center=m.entrance+u*offset
        def ring(depth,y,turn,r=.0175):
            # The tangent turns from -N through +Y to +N.
            return [P(center+u*(r*math.cos(t))-N*(depth-r*math.sin(t)*math.sin(turn)),
                      ground+y+r*math.sin(t)*math.cos(turn)) for t in np.arange(8)*math.tau/8]

        # Both seats enter the red door by 2 mm. The upper one also spans the glazing.
        lo,hi=1.3475,1.7425
        rings=[ring(.198,lo,0,.0275),ring(.209,lo,0,.0275),ring(.209,lo,0)]
        for y,start in ((lo+.030,0),(hi-.030,math.pi/2)):
            for a in np.linspace(start,start+math.pi/2,4):
                rings.append(ring(.255+.030*math.sin(a),y-.030*math.cos(a),a))
        rings.extend([ring(.229,hi,math.pi),ring(.229,hi,math.pi,.0275),ring(.198,hi,math.pi,.0275)])
        face('handle',*rings[0][::-1])
        for a,b in zip(rings,rings[1:]):
            for j in range(len(a)):
                face('handle',a[j-1],a[j],b[j],b[j-1])
        face('handle',*rings[-1])
    # Shallow raised planting beds on the verges of the entrance walk, dimensions inferred.
    for sign in (-1,1):
        c=at(43.1+sign*3.85,-7.78);y=H(c)
        # Bury the skirt below the lowest sampled grade. Keep the planting plane level.
        hw,hd=1.10,2.275
        base=min(H(c+a*hw*u+b*hd*N) for a in (-1,0,1) for b in (-1,-.5,0,.5,1))-.21
        def ring(inset,h):
            return [P(c+a*(hw-inset)*u+b*(hd-inset)*N,h)
                    for a,b in ((-1,-1),(1,-1),(1,1),(-1,1))]
        edge=ring(0,base)
        face('planter',*edge[::-1])
        # One shell. Taper the cap above the original wall, then slope the soil down at the rim.
        for mat,inset,level in (('planter',0,.135),('planter',.01,.177),('planter',.02,.187),
                                ('planter',.08,.187),('planter',.09,.177),('planter',.09,.133),
                                ('mulch',.15,.157)):
            inner=ring(inset,y+level)
            for i in range(4):
                face(mat,edge[i-1],edge[i],inner[i],inner[i-1])
            edge=inner
        face('mulch',*edge)
        for j in range(7):
            for k in range(3):
                v=c+(j-3)*.57*N+(k-1)*.60*u
                # Stable phases vary the two beds without advancing the vegetation RNG.
                phase=(3*j+k)*2.4+sign*.83
                leaves=y+.268+.027*(k%2)+.012*math.sin(phase)
                # Keep the six planted corners. Three higher shoots form a sloping crown.
                bottom,top=[],[]
                for q in range(6):
                    azimuth=((q+j+k)%6)*math.tau/6
                    ray=np.array([math.cos(azimuth),math.sin(azimuth)])
                    lift=.024*(-1)**q+.008*math.sin(phase+azimuth)
                    bottom.append(P(v+.245*ray,y+.15))
                    top.append(P(v+(.19-lift)*ray,leaves+lift-.009))
                for q in range(6):
                    face('bush_green',bottom[q-1],top[q-1],top[q],bottom[q])
                for q in (1,3,5):
                    face('bush_green',top[(q+1)%6],top[q],top[q-1])
                face('bush_green',top[4],top[2],top[0])
                petals=('bloom_red','bloom_cream','bloom_gold')[(j+k)%3]
                centre='bloom_red' if petals=='bloom_gold' else 'bloom_gold'
                for i,(a,b) in enumerate(((.09,.08),(-.1,-.09))):
                    angle=phase+2.3*i
                    axis=math.cos(angle)*u+math.sin(angle)*N
                    root=v+a*u+b*N
                    tip=root+(.014+.006*math.cos(2*angle))*axis
                    h=leaves+.055+.012*math.cos(3*angle)
                    foot=P(root,leaves-.050)
                    crown=P(tip,h+.014)
                    radius=.048+.003*math.sin(3*angle)
                    # Four sectors share the stem and centre edges (32 triangles per flower).
                    across=-m.left(axis)
                    for d in (axis,across,-axis,-across):
                        side=-m.left(d)
                        rim=h+.008-.005*np.dot(d,axis)
                        s0,s1=(P(tip+.007*r,h-.012) for r in (d-side,d+side))
                        p0,p1=(P(tip+.013*r,h) for r in (d-side,d+side))
                        t0,t1=(P(tip+radius*d+w*side,rim) for w in (-.021,.021))
                        face('bush_green',foot,s1,s0)
                        face(petals,p0,t0,t1,p1)
                        face(petals,s0,s1,t1,t0)
                        face(petals,s0,t0,p0)
                        face(petals,s1,p1,t1)
                        face(centre,crown,p0,p1)
    # No number plates, manufacturer marks or driver identities. The parking snapshot is illustrative.
    def car(x,angle,paint,size):
        c=at(x,-23.50);l=math.cos(angle)*N+math.sin(angle)*u;r=m.left(l)
        h=H(c)
        def point(dx,dy):return c+r*dx+l*dy*size
        def slab(mat,xc,yc,w,d,lo,hi):
            solid(mat,point(xc,yc),w,d*size,h+lo,h+hi,r,True)
        def section(half,back,front,y):
            return [P(point(x,z),h+y) for x,z in [(-half,back),(-half+.18,back-.13),(half-.18,back-.13),(half,back),(half,front),(half-.18,front+.13),(-half+.18,front+.13),(-half,front)]]
        # The lateral/longitudinal basis reflects XZ. Reverse only the shell, not wheels or trim.
        rings=[section(.824,-1.97,1.98,.24),section(.901,-2.02,2.04,.65),section(.878,-1.94,1.95,.845),
               section(.84,-1.52,1.13,.91),section(.715,-.99,.54,1.41),section(.67,-.93,.50,1.47)]
        for i,(a,b) in enumerate(zip(rings,rings[1:])):
            for j in range(8):
                k=(j+1)%8
                face('car_window' if i==3 and j%2==1 else paint,a[j],a[k],b[k],b[j])
        face(paint,*rings[-1]);face('car_tyre',*rings[0][::-1])
        for sign in (-1,1):
            slab('car_tyre',0,sign*2.13,1.45,.10,.31,.42)
            slab('car_plate',0,sign*2.18,.46,.048,.465,.565)
            slab(paint,.946*sign,.80,.225,.135,.985,1.083)
            slab('car_tyre',.79*sign,-.25,.045,.078,.9,1.403)
            slab('car_tail',sign*.602,-2.14,.318,.045,.585,.743)
            slab('car_lamp',sign*.602,2.148,.358,.065,.59,.741)
            for y0 in (-1.337,1.34):
                p=point(.824*sign,y0);y=H(p)+.29
                def rim(ax,radius):
                    return [P(p+ax*r+radius*math.cos(a)*l,y+radius*math.sin(a)) for a in np.arange(12)*math.pi/6]
                a,b=rim(-.123,.305),rim(.123,.305)
                for j in range(12):
                    k=(j+1)%12
                    face('car_tyre',a[j],a[k],b[k],b[j])
                face('car_tyre',*a[::-1]);face('car_tyre',*b)
                face('car_hub',*rim(-.13,.18)[::-1]);face('car_hub',*rim(.13,.18))
        assert m.area.contains(m.rect(c,r,2.04,4.53*size))
    for args in [(29,.04,'car_light',.97),(33.4,-.06,'car_silver',.93),(48,.06,'car_navy',1.03),
                 (54.65,-.01,'car_silver',.98),(61.1,-.04,'car_light',1.02),(64.1,.03,'car_charcoal',.97)]:
        car(*args)
