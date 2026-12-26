"""Rabochaya, A2. WEB-12 documents the observed side and approximate placement."""
import math


def build(m, center, north):
    east = m.left(north)
    # Leave the crossing and Pushkina junction open. Anchor each post to the DEM.
    for start, end in ((-12., -2.5), (2.5, 20.)):
        m.fence(center-east*5.85+north*start, center-east*5.85+north*end, ht=.96)

    pole = center-east*5.05+north*2.45
    h = m.H(pole)
    m.trunk('metal_pole',pole,.062,h-.22,h+4.97,8)
    def box(material,x,y,z,w,height,depth):
        m.solid(material,pole+east*x+north*z,w,depth,h+y-height/2,h+y+height/2,east,True)
    box('metal_pole',0,4.86,-.08,1.26,.54,.075)
    box('glass_s1',0,4.86,-.125,1.20,.49,.02)
    box('metal_pole',.14,3.55,0,.36,.04,.035)
    box('metal_fence_dark',.28,3.55,.04,.26,.29,.16)
    box('sign_lime',0,2.59,.09,.94,.94,.052)
    box('sign_bus_blue',0,2.59,.12,.73,.73,.02)
    def panel(material,depth,points):
        # Clockwise winding in the sign plane faces approaching southbound traffic.
        m.face(material,*(m.P(pole+east*x+north*depth,h+y) for x,y in reversed(points)))
    def disk(material,x,y,r,z):
        panel(material,z,[(x+r*math.cos(i*math.pi/8),y+r*math.sin(i*math.pi/8)) for i in range(16)])
    disk('beacon_amber',.28,3.55,.094,.123)
    panel('goal_white',.134,[(-.333,2.32),(.333,2.32),(0,2.90)])
    disk('metal_fence_dark',-.028,2.705,.038,.138)
    for (x,y),(a,b) in [((-.02,2.65),(.02,2.52)),((.02,2.52),(-.07,2.39)),
                         ((.02,2.52),(.11,2.39)),((-.015,2.64),(-.10,2.55)),
                         ((-.015,2.64),(.105,2.565))]:
        w=.016/math.hypot(b-y,a-x)
        dx,dy=(y-b)*w,(a-x)*w
        panel('metal_fence_dark',.139,[(x-dx,y-dy),(a-dx,b-dy),(a+dx,b+dy),(x+dx,y+dy)])
    for i in range(-2,3):
        box('metal_fence_dark',i*.096,2.354,.14,.065,.022,.006)
