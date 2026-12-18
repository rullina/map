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
        piece('desk',x,z,1.22,.47,.69,.755)
        for a in (-.51,.51):piece('leg',x+a,z,.06,.394,.01,.69)
        for dx in ((0,) if computer else (-.309,.309)):
            piece('leg',x+dx,z-.51,.22,.24,0,.435)
            piece('chair',x+dx,z-.51,.395,.37,.429,.477)
            piece('chair',x+dx,z-.69,.395,.045,.45,.86)
        if computer:
            piece('leg',x,z+.135,.095,.062,.754,.917)
            piece('monitor',x,z+.139,.54,.062,.906,1.24)
            piece('screen',x,z+.105,.49,.014,.93,1.214)
            piece('leg',x,z-.08,.4,.128,.756,.779)
    def display(x,z):
        piece('frame',x,z,3.24,.11,.82,2.18)
        piece('blackboard',x,z-.064,3.11,.033,.875,2.123)
        piece('chalk',x,z-.128,3.30,.16,.803,.856)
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
                        for w1 in range(6):
                            piece(['book','chair','cap'][(w1+j1)%3],x,2.71+w1*.63,.465,.59,.396+j1*.408,.724+j1*.408)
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
                piece('frame',mx,n+side*9.8,1.74,.09,2.1,3.09)
                piece('notice',mx,n+side*9.52,.56,.45,2.39,2.44)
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
