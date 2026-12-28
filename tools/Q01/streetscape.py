"""Q01 temporary elements and place markers. Coordinates are local to the school facade.
No photographic textures. These objects are reconstructions, not surveyed inventory."""
import math
import numpy as np

GLYPHS = {'Ш':'1515151515151f','К':'11121418141211','О':'0e11111111110e','Л':'0f090909090911',
          'А':'0e11111f111111','1':'040c140404040e','2':'0e11010204081f','9':'0e11110f01020c',
          'П':'1f111111111111','У':'11110a04040810','И':'11111315191111','Н':'1111111f111111',
          '№':'11191d15131111',' ':'00000000000000'}

# Text, height above ground, line width and row height in metres.
ENTRANCE_LABELS = (
    ('ШКОЛА 1', 1.997, .674, .021),
    ('ПУШКИНА 29', 1.80, .686, .015),
)


def decorate(m):
    u,N,at=m.u,m.N,m.local
    H,face,solid,wall,P=m.H,m.face,m.solid,m.wall,m.P
    # Game and Player show the facade in map orientation, with +u to the reader's right.
    def label(text, center, bottom, width, row_height):
        columns = len(text) * 6 - 1
        half_stroke = u * (.504 * width / columns)
        for char_index, char in enumerate(text):
            for row, mask in enumerate(bytes.fromhex(GLYPHS[char])):
                for column in range(5):
                    if not (mask & (16 >> column)):
                        continue
                    offset = width * ((char_index * 6 + column + .5) / columns - .5)
                    stroke = center + u * offset
                    low = bottom + (6 - row) * row_height
                    high = bottom + (7 - row) * row_height
                    # The vertex order keeps the front normal along -N.
                    wall('print_gold', stroke + half_stroke, stroke - half_stroke, low, high)
    ground=H(m.entrance)
    c=m.entrance-N*.202-u*1.94
    for off in (-.26,.26):solid('print_gold',c,.77,.006,ground+1.975+off,ground+1.986+off,u)
    for text, height, width, pixel in ENTRANCE_LABELS:
        label(text,c-N*.006,ground+height,width,pixel)
    for offset in (-.67,.67):
        solid('handle',m.entrance-N*.27+u*offset,.035,.065,ground+1.33,ground+1.76,u)
    # Shallow raised planting beds on the verges of the entrance walk, dimensions inferred.
    for sign in (-1,1):
        c=at(43.1+sign*3.85,-7.78);y=H(c)
        solid('planter',c,2.2,4.55,y-.21,y+.135,u)
        solid('mulch',c,2.02,4.37,y+.133,y+.157,u)
        for j in range(7):
            for k in range(3):
                v=c+(j-3)*.57*N+(k-1)*.60*u
                m.trunk('bush_green',v,.245,y+.15,y+.265+(k%2)*.05,6)
                for a,b in ((.09,.08),(-.1,-.09)):
                    m.trunk(['bloom_red','bloom_cream','bloom_gold'][(j+k)%3],v+a*u+b*N,.105,y+.254,y+.34+(k%2)*.05,6)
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
