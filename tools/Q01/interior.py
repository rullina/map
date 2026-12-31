"""Inspectable, non-surveyed teaching model. Coordinates of rooms and furniture are hypothetical.
Only overall programme, areas and selected uses by floor have documentary support.
No assignment of official room numbers to invented locations.
"""
from shapely.geometry import box
from shapely.ops import unary_union

def build(m):
    base=m.H(m.entrance)+.55
    rooms=[]
    def piece(mat,x,z,w,d,lo,hi):
        m.solid('in_'+mat,m.local(x,z),w,d,y+lo,y+hi,m.u,True)
    def border(x,z,w,d):
        piece('wall',x,z,w,d,0,2.98)
        piece('cap',x,z,w+.008,d+.008,2.98,3.045)
    def desk(x,z,computer=False):
        # Recessed edge, cross rail and two T-frames with floor pads (illustrative).
        piece('desk',x,z,1.22,.47,.731,.755)
        piece('leg',x,z,1.208,.458,.722,.731)
        piece('leg',x,z+.042,.96,.036,.694,.722)
        for a in (-.51,.51):
            piece('leg',x+a,z,.06,.348,.69,.722)
            piece('leg',x+a,z+.042,.044,.056,.076,.69)
            piece('leg',x+a,z,.05,.378,.044,.076)
            for b in (-.164,.164):
                piece('leg',x+a,z+b,.06,.066,.01,.044)
        for dx in ((0,) if computer else (-.309,.309)):
            cx=x+dx
            for side in (-.155,.155):
                sx=cx+side
                for end in (-.68,-.37):
                    piece('leg',sx,z+end,.024,.024,0,.435)
                piece('leg',sx,z-.525,.018,.31,.402,.432)
                piece('leg',sx,z-.68,.022,.022,.45,.70)
            piece('leg',cx,z-.68,.31,.018,.285,.307)
            piece('chair',cx,z-.51,.395,.37,.429,.477)
            piece('chair',cx,z-.69,.395,.045,.68,.86)
        if computer:
            # Illustrative hardware. Match the desk top and face the seat at -z.
            piece('monitor',x,z+.12,.232,.156,.755,.769)
            piece('leg',x,z+.133,.066,.036,.769,.906)

            # Closed shell from back to front, with a bevel around the blank panel.
            def rim(depth,half,lo,hi):
                return [m.P(m.local(x+dx,z+depth),y+h)
                        for dx,h in ((-half,lo),(half,lo),(half,hi),(-half,hi))]
            rings=[rim(.17,.255,.921,1.225),rim(.155,.27,.906,1.24),
                   rim(.111,.27,.906,1.24),rim(.105,.264,.912,1.234),
                   rim(.105,.249,.926,1.218),rim(.109,.245,.93,1.214)]
            m.face('in_monitor',*rings[0][::-1])
            for a,b in zip(rings,rings[1:]):
                for i in range(4):
                    m.face('in_monitor',a[i-1],a[i],b[i],b[i-1])
            m.face('in_screen',*rings[-1])

            # Key widths in 20 mm units, starting at the space bar. Share the sides of each row.
            piece('monitor',x,z-.08,.4,.128,.755,.766)
            rows=([1.25]*3+[6.25]+[1.25]*4,[2.25]+[1]*10+[2.75],
                  [1.75]+[1]*11+[2.25],[1.5]+[1]*12+[1.5],[1]*13+[2],[1]*15)
            for row,keys in enumerate(rows):
                center=z-.13+.02*row
                high=y+.772+.001*row
                pad=[2,1,1] if row==0 else [1]*4
                for start,widths in ((-.195,keys),(.115,pad)):
                    cuts=[]
                    for width in widths:
                        cuts.extend((start+.001,start+.02*width-.001))
                        start+=.02*width
                    ends=[(m.local(x+t,center+.008),m.local(x+t,center-.008)) for t in cuts]
                    outline=(ends[0][0],ends[-1][0],ends[-1][1],ends[0][1])
                    for i in range(4):
                        m.wall('in_leg',outline[i-1],outline[i],y+.766,high)
                    for i,((a,b),(c,d)) in enumerate(zip(ends,ends[1:])):
                        mat='in_monitor' if i%2 else 'in_cap'
                        m.face(mat,m.P(a,high),m.P(b,high),m.P(d,high),m.P(c,high))
    def display(x,z):
        piece('frame',x,z,3.24,.11,.82,2.18)
        piece('blackboard',x,z-.064,3.11,.033,.875,2.123)
        # Shallow tray with a raised front lip and closed ends.
        piece('chalk',x,z-.1315,3.30,.153,.82,.834)
        piece('wood',x,z-.202,3.30,.012,.834,.846)
        for dx in (-1.635,1.635):
            piece('wood',x+dx,z-.1255,.03,.141,.834,.846)
        # L-brackets extend 5-12 mm into the wall, depending on room type.
        for dx in (-1.46,0,1.46):
            piece('leg',x+dx,z+.0975,.046,.085,.803,2.17)
            piece('leg',x+dx,z-.06,.046,.23,.803,.82)
            for h in (.855,2.151):
                piece('handle',x+dx,z-.058,.016,.006,h-.008,h+.008)
        # Off-white chalk and a wooden eraser with a felt pad.
        piece('line',x+.47,z-.148,.078,.012,.834,.846)
        piece('line',x+.51,z-.117,.044,.012,.834,.846)
        piece('handle',x+.81,z-.135,.144,.06,.834,.846)
        piece('wood',x+.81,z-.135,.136,.052,.846,.867)
    def panel(x,z):
        piece('back',x,z,1.40,.075,.83,2.56)
        for q in (-.66,-.2,.21,.66):piece('frame',x+q,z+.065,.046,.07,.82,2.57)
        piece('frame',x,z+.066,1.4,.07,2.17,2.23)
        piece('frame',x,z+.058,1.54,.18,.77,.84)
    def add(kind,x,z,w,d):
        rooms.append(dict(floor=level,kind=kind,x=round(x,5),n=round(z,5),width=w,depth=d,net_m2=round(w*d,4)))
    for level in (1,2):
        m.g=9+level
        y=base+(level-1)*3.59
        # Each floor is an independent cutaway with a continuous corridor and open doorways.
        piece('hall',25.055,5.95,50.11,11.90,-.19,0)
        border(.095,5.95,.19,11.9);border(50.015,5.95,.19,11.9)
        for a,b in [(.19,6.9),(8.6,47.59),(49.29,49.92)]:border((a+b)/2,11.80,b-a,.20)
        border(20.90,.095,41.42,.19);border(47.15,.095,5.54,.19)
        if level==2:border(43.09,.095,2.58,.19)
        # Clear teaching area 11 x (6.45 m x 7.49824 m), 532 m² in total.
        depth=532/11/6.45
        for j in range(6):
            library=level==1 and j==5
            width=55/depth if library else 6.45
            l=.28+j*6.61;mid=l+width/2
            zc=.19+depth/2
            it=level==2 and j==3
            add('library' if library else 'class',mid,zc,width,depth)
            piece('redfloor' if it else 'oak',mid,zc,width,depth,0,.022)
            if j>0:border(l-.08,zc,.16,depth)
            if j==5:border(l+width+.08,zc,.16,depth)
            border(l+(width-1.26)/2,.27+depth,width-1.26,.16)
            piece('frame',l+width-1.26,.27+depth,.08,.219,0,2.22)
            piece('wood',l+width-.62,.27+depth,1.26,.18,2.2,2.96)
            piece('notice',l+width-1.78,.38+depth,.51,.03,1.25,1.58)
            for off in (-1.68,1.68):panel(mid+off,.26)
            if library:
                for k in range(4):
                    x=mid-2.97+k*1.16
                    piece('wood',x,4.32,.36,4.14,.03,1.74)
                    for j1 in range(4):
                        piece('frame',x,4.32,.51,4.18,.35+j1*.408,.392+j1*.408)
                        # Estimated spine relief on both 75 mm ledges. Wide strips represent sets.
                        from random import Random
                        books=Random(4*k+j1)
                        shelf=.392+j1*.408
                        for side in (-1,1):
                            counts=[3,4,5]*2  # 24 strips per face
                            books.shuffle(counts)
                            for w1,n in enumerate(counts):
                                widths=books.sample((.032,.048,.056,.112,.132,.168),n)
                                z=2.415+w1*.63+books.uniform(0,.59-sum(widths)-(n-1)*.005)
                                colors=books.sample(('book','chair','cap','desk','blackboard'),n)
                                for t,mat in zip(widths,colors):
                                    h=books.choice((.208,.226,.245,.268,.284,.305))
                                    d=books.choice((.038,.044,.050))
                                    piece(mat,x+side*(.182+d/2),z+t/2,d,t,shelf,shelf+h)
                                    z+=t+.005
                for k in range(2):desk(mid+2.12,2+k*2.4)
                piece('chair',mid+3.18,4.4,.51,.51,0,.47)
            else:
                display(mid-.45,7.56)
                if it:
                    for k in range(5):
                        for a in [-1.69,0,1.69]:
                            if a==1.69 and k==4:continue
                            desk(mid+a,1.2+k*1.14,True)
                else:
                    for k in range(5):
                        for a in (-1.92,0,1.92):desk(mid+a,1.17+1.028*k)
                    piece('wood',mid-1.31,6.54,1.42,.58,.035,.78)
                    piece('desk',mid-1.31,6.54,1.55,.65,.78,.85)
        # Practical rooms in the two wider wings. The arrangement is schematic.
        for start in [0,40.69]:
            piece('hall',start+4.66,18.32,9.32,12.84,-.19,0)
            border(start+.1,18.32,.2,12.84);border(start+9.22,18.32,.2,12.84)
            if level==1 and start>1:border(start+3.65,24.63,6.98,.20)
            else:border(start+4.66,24.63,9,.20)
            mid=start+4.66;z=17.63;w=7.96;dep=48.25/w
            add('practice',mid,z,w,dep)
            piece('redfloor',mid,z,w,dep,0,.019)
            for side in (-1,1):border(mid+side*(w/2+.08),z,.16,dep)
            border(mid,z+dep/2+.08,w,.16)
            border(mid-.7,z-dep/2-.08,w-1.4,.16)
            for side in (-1,1):
                piece('desk',mid+.41*side,z,.81,3.36,.71,.78)
                for k in (-1.26,-.42,.42,1.26):
                    piece('leg',mid+side*.63,z+k,.086,.22,.019,.71)
                    piece('chair',mid+side*1.16,z+k,.43,.51,.035,.47)
                    piece('monitor',mid+side*1.38,z+k,.06,.48,.47,.86)
            display(mid,z+dep/2-.135)
            for i in range(3):piece('wood',mid-3.46,z-1.5+i*1.5,.68,1.31,.02,1.84)
            for i in range(3):panel(mid-2.68+i*2.68,12.08)
        for j in range(17):
            if j in (1,2):continue
            piece('locker',5+j*1.72,10.88,1.64,.43,0,1.69)
            piece('handle',5.63+j*1.72,10.65,.05,.08,.95,1.27)
        if level==1:
            # Single tall volume. No upper storey over the gym.
            w=13.8;d=280/w;mx=71.81;n=43.48
            add('gym',mx,n,w,d)
            piece('gym',mx,n,w,d,-.18,.01)
            for side in (-1,1):
                border(mx,n+side*d/2,w,.18)
                for off in (-1,1):
                    piece('line',mx+6.11*off,n+side*4.48,.074,8.96,.012,.021)
                piece('line',mx,n+side*8.96,12.25,.08,.012,.021)
                # Illustrative backboard, target and wall brackets within the original outline.
                piece('leg',mx,n+side*9.81,1.74,.07,2.1,3.09)
                piece('frame',mx,n+side*9.769,1.65,.012,2.145,3.045)
                for off in (-1,1):
                    x=mx+off*.55
                    for h in (2.24,2.88):
                        m.beam('in_leg',m.local(x,n+side*9.845),m.local(x,n+side*(d/2-.09)),.07,y+h,y+h+.07)
                    piece('leg',mx+off*.28,n+side*9.759,.04,.008,2.48,2.85)
                for h in (2.44,2.85):
                    piece('leg',mx,n+side*9.759,.60,.008,h,h+.04)
                piece('leg',mx,n+side*9.754,.18,.018,2.30,2.44)
                # Flat at the mount. Use -N for counterclockwise XZ winding.
                from math import cos,pi,sin
                centre=m.local(mx,n+side*9.52)
                rim=[]
                for i in range(20):
                    angle=(2*i+1)*pi/20
                    radial=(m.u*cos(angle)-m.N*sin(angle))/cos(pi/20)
                    rim.append((centre+.225*radial,centre+.20*radial))
                mat,lo,hi='in_redfloor',y+2.39,y+2.44
                for (outer,inner),(outer2,inner2) in zip(rim,rim[1:]+rim[:1]):
                    m.wall(mat,outer,outer2,lo,hi)
                    m.wall(mat,inner2,inner,lo,hi)
                    sector=(outer,outer2,inner2,inner)
                    m.face(mat,*(m.P(p,lo) for p in sector))
                    m.face(mat,*(m.P(p,hi) for p in reversed(sector)))
            piece('line',mx,n,12.24,.076,.012,.021)
            border(mx+w/2,n,.18,d)
            for dz in (-5.78,5.78):border(mx-w/2,n+dz,.18,d-11.56)
            # Schematic covered link. No claim about the real route between rooms.
            piece('hall',48.19,34.85,3.02,20.22,-.18,0)
            piece('hall',57.305,43.48,15.21,2.96,-.18,0)
            border(46.75,34.81,.14,20.14);border(49.63,33.37,.14,17.26)
            border(57.3,42.07,15.20,.14);border(55.8,44.89,18.16,.14)
            border(mx-w/2,n-2.96,.18,2.95);border(mx-w/2,n+2.96,.18,2.95)
            for a in range(10):
                piece('back',mx+6.8,n-8.77+a*1.95,.04,1.32,1.44,2.71)
                piece('frame',mx+6.77,n-8.77+a*1.95,.045,.067,1.42,2.73)
            import math
            for a in range(32):
                v=a*math.pi/16
                m.solid('in_line',m.local(mx+1.69*math.cos(v),n+1.69*math.sin(v)),.34,.08,y+.012,y+.021,-m.u*math.sin(v)+m.N*math.cos(v))
            for i in range(3):
                piece('wood',mx+6.42,n-5.4+i*5.4,.52,3.95,.025,.36)
    for lv in (1,2):
        footprints=[]
        for r in rooms:
            if r['floor']!=lv:continue
            a,b=r['x'],r['n'];dx,dz=r['width']/2,r['depth']/2
            footprints.append(box(a-dx,b-dz,a+dx,b+dz))
        assert abs(sum(p.area for p in footprints)-unary_union(footprints).area)<.001
    m.g=8
    return rooms
