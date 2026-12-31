"""Build the visual ГПКиО entrance study. World metres, X east, Z south."""
import argparse
import hashlib
import json
import math
import struct
import sys

import numpy as np
import shapely as geo
from shapely import LineString, Point, Polygon

from ground import HERE, PLAN, height, native
from trees import DATA, LAYOUT, UP, encode, require, unit
from crossing import paint
import kerb
from grit import grit
from bench_bolts import add_bolts

NAME = "Park-entrance"
ORIGIN = np.array([-628., 20., -750.])
RING = np.array(json.loads((HERE/"observations.json").read_bytes())["park_xz"])
# Follow way 129389421 into both recesses, including the return on each side.
WEST, EAST = RING[16:18]
MID = (WEST+EAST)/2
ALONG = unit(EAST-WEST)
IN = np.array([ALONG[1], -ALONG[0]])
ARM = np.insert(ALONG, 1, 0)
BACK = np.insert(IN, 1, 0)
ROAD = next(np.array(w["xz"]) for w in PLAN["Q16"] if w["id"] == 172869995)
WALK = next(np.array(w["xz"]) for w in PLAN["Q16"] if w["id"] == 275868778)
CURB = np.array([-631.811250622, -741.313972338])
IRON, LIGHT, STONE, PAINT, TRIM = range(5)
MATERIALS = [
    dict(name="Park enamel", metallic=.13, rough=.42,
         albedo="261d0d778b323a4fdd2c7424.bytes", normal="083dce7f34f9d1479b830a4e.bytes"),
    dict(name="Galvanized rail", metallic=.55, rough=.52),
    dict(name="Entrance concrete", rough=.83,
         albedo="233724ba0e8f00e1c75d1317.bytes", normal="51cffeaf45c09af9cc9543ab.bytes"),
    dict(name="Street paint", rough=.81),
    dict(name="Park trim", rough=.46)]
BLACK = (63, 65, 68)
GREY = (155, 156, 149)
CREAM = (224, 221, 204)
BENCHES = ((-5.63,(115,90,66)), (5.64,(59,99,72)))


def base(xz):
    return np.array([xz[0], height(*xz, "Q16"), xz[1]])


def station(t, s=0.):
    return base(MID + ALONG*t + IN*s)


class Mesh:
    """Collect oriented prisms, swept ornament and grade-clipped sheets."""
    def __init__(self):
        self.bars, self.parts = [], []
        self.lower_rims = {}  # Optional tint at endpoint a, keyed by bar index.
        self.groups = [[] for _ in MATERIALS]
        self.n = 0

    def add(self, mat, xyz, rgb, uv, faces, normals):
        xyz = np.asarray(xyz).reshape(-1, 3)
        v = np.empty(len(xyz), LAYOUT)
        v["pos"] = xyz-ORIGIN
        v["normal"] = normals
        v["color"][:, :3] = np.clip(rgb, 0, 255)
        v["color"][:, 3] = 255
        v["uv"] = uv
        self.parts.append(v)
        self.groups[mat].append(np.asarray(faces).reshape(-1, 3)+self.n)
        self.n += len(v)

    def bar(self, a, b, width, mat=IRON, color=BLACK, depth=None, face=BACK, taper=1.):
        self.bars.append((a, b, width, depth or width, face, color, mat, taper))

    def boxes(self):
        # Six independent faces give sharp edges and metric UVs on sloping bars.
        a, b, w, d, f, tint, mat, taper = map(np.asarray, zip(*self.bars))
        direction = unit(b-a)
        right = unit(np.cross(direction, f))
        outer = np.cross(right, direction)
        offset = (right[:, None, :]*w[:, None, None]*np.array([1,-1,-1,1])[:, None] +
                  outer[:, None, :]*d[:, None, None]*np.array([1,1,-1,-1])[:, None])*.5
        pts = np.concatenate([a[:, None]+offset, b[:, None]+offset*taper[:, None,None]], axis=1)
        corners = np.array([[0,1,2,3],[7,6,5,4],[1,0,4,5],[2,1,5,6],[3,2,6,7],[0,3,7,4]])
        quads = pts[:, corners]
        lower = corners.ravel() < 4  # All face copies of the four corners at a.
        normal = unit(np.cross(quads[:,:,1]-quads[:,:,0], quads[:,:,2]-quads[:,:,0]))
        require(np.all((normal*(quads.mean(2)-(a+b)[:,None]/2)).sum(2)>0), "prism orientation")
        u = unit(quads[:,:,1]-quads[:,:,0])
        axes = np.stack([u, np.cross(normal,u)], axis=2)
        uv = np.einsum("nfij,nfkj->nfik", quads-quads[:,:,:1], axes)
        for k in np.unique(mat):
            ids = np.flatnonzero(mat == k)
            rgb = np.repeat(tint[ids, None], corners.size, axis=1)
            for row, index in enumerate(ids):
                if index in self.lower_rims:
                    rgb[row, lower] = self.lower_rims[index]
            faces = np.arange(6*len(ids))[:, None, None]*4+np.array([[0,1,2],[0,2,3]])
            scale = 1.6 if k == STONE else .89
            self.add(k, quads[ids], rgb.reshape(-1,3), uv[ids].reshape(-1,2)/scale,
                     faces, np.repeat(normal[ids].reshape(-1,3), 4, 0))

    def loop(self, center, side, rx, ry, radius, color, count=20):
        # Closed round stock, elliptical centreline in a vertical plane.
        t = np.arange(count)[:,None]*math.tau/count
        v = np.arange(5)[:,None]*math.tau/5
        line = center + rx*np.cos(t)*side + ry*np.sin(t)*UP
        out = unit(np.cos(t)*ry*side + np.sin(t)*rx*UP)
        n = out[:,None]*np.cos(v) + np.cross(side,UP)*np.sin(v)
        grid = np.arange(5*count).reshape(count,5)
        i = grid.ravel()
        j = np.roll(grid,-1,0).ravel()
        k = np.roll(grid,-1,1).ravel()
        q = np.roll(grid,(-1,-1),(0,1)).ravel()
        faces = np.array([[i,j,k],[k,j,q]]).transpose(2,0,1)
        self.add(TRIM, line[:,None]+n*radius, color, (0,0), faces, n.reshape(-1,3))

    def sheet(self, mat, xyz, rgb, faces):
        a,b,c = xyz[faces].transpose(1,0,2)
        n = unit(np.cross(b-a,c-a))
        require(np.all(n[:,1]>.97), "sheet grade")
        p = xyz[faces].reshape(-1,3)
        self.add(mat, p, rgb[faces].reshape(-1,3), (p-ORIGIN)[:,[0,2]]/1.6,
                 np.arange(len(p)), np.repeat(n,3,axis=0))

    def finish(self):
        self.boxes()
        v = np.concatenate(self.parts)
        info = []
        payload = []
        for m, group in zip(MATERIALS, self.groups, strict=True):
            faces = np.concatenate(group).astype("<u4")
            validate(v, faces, bool(m.get("normal")))
            payload.append(faces.tobytes())
            defaults = dict(leaf=False, both=False, metallic=0., normal="", albedo="", cutoff=0.)
            info.append(defaults | m | dict(indices=faces.size))
        count = sum(m["indices"] for m in info)
        raw = struct.pack("<4sIII",b"TVD1",len(v),count,len(info))+v.tobytes()+b"".join(payload)
        return raw, dict(file=NAME+".bytes", vertices=len(v), triangles=count//3,
                         low=v["pos"].min(0).tolist(), high=v["pos"].max(0).tolist(),
                         sha256=hashlib.sha256(raw).hexdigest(), opposed=0,
                         origin=ORIGIN.tolist(), materials=info)


def validate(v, faces, textured):
    require(faces.max() < len(v), "invalid index")
    a,b,c = v["pos"][faces].astype(float).transpose(1,0,2)
    area = np.cross(b-a,c-a)
    dot = (area*v["normal"][faces].sum(1)).sum(1)
    require(np.all(dot > 1e-12), "degenerate or reversed face")
    if textured:
        a,b,c = v["uv"][faces].astype(float).transpose(1,0,2)
        u,w = (b-a).T
        s,t = (c-a).T
        require(np.all(np.abs(u*t-w*s)>1e-12), "collapsed texture")

def lantern(mesh, p, *, gate=False):
    mesh.bar(p-UP*.12,p+UP*3.62,.126)
    collars = ((.05,.21),(.22,.156),(2.43,.156),(3.40,.16),(3.52,.205))
    if gate:
        # Seat only the two gate feet 10 mm below grade. The enamel tones are estimates.
        mesh.lower_rims[len(mesh.bars)] = (49,50,51)
        mesh.bar(p-UP*.010,p+UP*(.05+.036),.21,color=(66,68,71))
        mesh.lower_rims[len(mesh.bars)] = (55,57,60)
        mesh.bar(p+UP*(.22-.036),p+UP*(.22+.036),.156,color=(73,75,78))
        collars = collars[2:]
    for h,r in collars:
        mesh.bar(p+UP*(h-.036),p+UP*(h+.036),r)
    top = p+UP*3.56
    mesh.bar(top-UP*.012,top+UP*.016,.20,taper=1.19)
    if gate:
        mesh.lower_rims[len(mesh.bars)] = (197,202,204)
    mesh.bar(top,top+UP*.41,.185,TRIM,(205,210,212),taper=1.65)
    for s in (-1,1):
        for t in (-1,1):
            d = ARM*s+BACK*t
            mesh.bar(top+d*.10,top+d*.155+UP*.41,.026,color=(68,70,73))
    # Estimated enamel tones. Keep the 418 mm eave and 5 mm cap overlap.
    mesh.bar(top+UP*.41,top+UP*.447,.394,IRON,(55,57,60),taper=.418/.394)
    mesh.bar(top+UP*.447,top+UP*.595,.37,IRON,(66,69,72),taper=.13)
    mesh.bar(top+UP*.59,top+UP*.68,.053,IRON,(76,77,79),taper=.4)


def grille(mesh, a, b):
    # Adapt the panel to the grade. Recess returns are shorter than street spans.
    side = unit((b-a)*[1.,0.,1.])
    face = np.cross(side,UP)
    length = np.linalg.norm((b-a)[[0,2]])
    for h in (.155,.41,1.39,2.08):
        mesh.bar(a+UP*h,b+UP*h,.045,face=face)
    for p in np.linspace(a,b,max(5,round(length/.145))+1)[1:-1]:
        mesh.bar(p+UP*.15,p+UP*1.39,.021,face=face)
        mesh.bar(p+UP*2.05,p+UP*2.20,.02,face=face)
        mesh.bar(p+UP*2.18,p+UP*2.29,.055,face=face,taper=.07)
    n = max(1,round(length/.865))
    for i in range(n):
        p = a+(b-a)*(i+.5)/n
        mid = p+UP*1.735
        mesh.loop(mid,side,.333,.343,.025,BLACK,24)
        mesh.loop(mid,side,.232,.232,.018,CREAM,24)
        # Tie each rosette to its surrounding ring, including both returns.
        mesh.bar(mid+.243*side,mid+.317*side,.012,face=face)
        # Balance four slight enamel shifts per flower, keyed to XZ in millimetres.
        seed = np.rint(mid[::2]*1000).astype(np.int32).view(np.uint32)
        offsets = iter(np.random.default_rng(seed).permutation((-3,-1,1,3)))
        for axis in (side,UP):
            for sign in (-1,1):
                at = mid+sign*axis*.119
                rx,ry = (.096,.055) if axis is side else (.055,.096)
                color = np.add(CREAM, next(offsets))
                mesh.loop(at,side,rx,ry,.014,color,12)
        # Curves at knee height connect the folded pickets.
        mesh.loop(p+UP*.40,side,length/(2*n),.13,.014,(54,55,53),16)
    for i in range(1,n):
        p = a+(b-a)*i/n
        mesh.bar(p+UP*1.39,p+UP*2.08,.035,face=face)


def entrance(mesh):
    # No centre support. The real leaf positions and access hours are unknown.
    posts = [station(t) for t in (-3.54,3.54)]
    for p in posts:
        lantern(mesh,p,gate=True)
    for post,start,corner,end in [(posts[0],15,14,13),(posts[1],18,19,20)]:
        edge = RING[corner]
        tip = edge+unit(RING[end]-edge)*28.8
        path = [post,base(RING[start]),base(edge)]
        path += [base(x) for x in np.linspace(edge,tip,13)[1:]]
        for i,(a,b) in enumerate(zip(path,path[1:])):
            if i in (1,6):
                lantern(mesh,b)
            else:
                mesh.bar(b-UP*.12,b+UP*2.31,.095)
                mesh.bar(b+UP*2.30,b+UP*2.35,.15)
                mesh.bar(b+UP*2.35,b+UP*2.42,.14,taper=.24)
            grille(mesh,a,b)
        # Coloured summer ornaments were visible in 2019. The current open
        # truss is the persistent silhouette; do not bake a festival into it.
        # Extend each sloping return 6 mm into its gate post (estimate).
        seat = post+UP*3.18-unit(path[1]-post)*.006
        mesh.bar(seat,path[1]+UP*3.18,.06)
        mesh.bar(path[1]+UP*3.18,path[2]+UP*3.18,.06,face=ARM)
        mesh.bar(path[1]+UP*2.28,path[1]+UP*3.18,.06)
    t = np.linspace(-1.,1.,17)
    line = np.linspace(*posts,len(t))
    lower = line+UP*(3.23+.18*(1-t*t))[:,None]
    # Close the lower chord's outer edges with half-width × tan(half the turn).
    # Both ends stay fixed at the lanterns.
    stock = .057
    tangent = unit(np.diff(lower,axis=0))
    u, v = tangent[:-1], tangent[1:]
    run = np.zeros(len(lower))
    run[1:-1] = stock/2*np.linalg.norm(u-v,axis=1)/np.linalg.norm(u+v,axis=1)
    upper = line+UP*(3.55+.53*(1-t*t))[:,None]
    for i,(a,b) in enumerate(zip(lower,upper)):
        mesh.bar(a,b,.031)
        if i:
            axis = tangent[i-1]
            mesh.bar(lower[i-1]-axis*run[i-1],a+axis*run[i],stock)
            # Keep the exposed upper edge just above the black web.
            width = .05
            mesh.bar(upper[i-1],b,width,color=tuple(c+3 for c in BLACK))
            left, right = (lower[i-1],b) if i%2 else (upper[i-1],a)
            # One tint per bar. Average a half-strength contact shadow over
            # the diagonal using the upper half-section projected along it.
            rise = np.linalg.norm(np.cross(right-left, unit(b-upper[i-1])))
            shade = round(.5*np.mean(BLACK)*(width/2)/rise)
            mesh.bar(left,right,.029,color=tuple(c-shade for c in BLACK))


def verge(mesh):
    # Continuous contact strips under the detailed kerb, clear at the crossing.
    kerb.visual(mesh, sys.modules[__name__])
    for sign in (-1,1):
        p = unit(ROAD[2+sign]-ROAD[2])
        inward = np.array([p[1],-p[0]])*sign
        stations = np.linspace(2.4, 17.4 if sign==1 else 31.4,16 if sign==1 else 30)
        stations[0] = 2.95  # Keep both rectangular end posts off the flared apron.
        def curb(s, d):
            return base(CURB+p*s+inward*d)
        rail = [curb(s,.72) for s in stations[::2]]
        for point in rail:
            # Estimated zinc tones. Let the warmer foot fade to the stock grey.
            mesh.lower_rims[len(mesh.bars)] = (146,146,139)
            mesh.bar(point-.09*UP,point+.855*UP,.052,LIGHT,GREY)
            mesh.lower_rims[len(mesh.bars)] = (149,152,148)
            mesh.bar(point+.85*UP,point+.89*UP,.067,LIGHT,(164,167,163),taper=.7)
        for a,b in zip(rail,rail[1:]):
            for h in (.18,.81):
                mesh.bar(a+h*UP,b+h*UP,.037,LIGHT,GREY)
            for pos in np.linspace(a,b,13)[1:-1]:
                mesh.bar(pos+.18*UP,pos+.81*UP,.016,LIGHT,(132,136,133))


def crossing_sign(mesh):
    # Seen from the east in the 2026 approach. All sizes below are estimates.
    pole = base(CURB+3.14*ALONG+1.07*IN)
    # Seat the panel on a short bracket behind the rim.
    at = pole+UP*3.99
    axis = unit(.84*UP-.54*ARM)
    front = unit(.54*UP+.84*ARM)
    top = at-UP*((.041*front.dot(ARM)+.023+.006)/front.dot(UP))
    mesh.bar(pole-UP*.16,top,.082,LIGHT,GREY)
    a = top-.023*ARM-.0115*UP
    mesh.bar(a,a+((at-a)@front-.022)*front,.046,LIGHT,GREY,.023,axis)
    def panel(center, w, h, depth, rgb, mat=TRIM):
        mesh.bar(center-h/2*UP,center+h/2*UP,w,mat,rgb,depth,ARM)

    # Estimated folded clamps. Measure both faces along ARM from the post axis.
    def plate(center, rear, front, w, h, rgb):
        panel(center+ARM*((rear+front)/2),w,h,front-rear,rgb,LIGHT)

    strap, rail = (149,154,153), (138,144,143)
    for y in (2.52,3.02,3.47):
        p = pole+UP*y
        # Wrap the 82 mm square post with 4 mm stock, seated 0.5 mm per side.
        plate(p,-.0445,-.0405,.091,.036,strap)
        for side in (-1,1):
            plate(p+BACK*(side*.0425),-.042,.042,.004,.034,strap)
        if y < 3.47:
            plate(p,.0405,.069,.48,.047,rail)
        else:
            # Recess the centre behind the beacon. Retain the full depth of each
            # exposed end and fold it back behind the housing for oblique views.
            plate(p,.0405,.047,.29,.045,rail)
            edge = .143-.0005
            for side in (-1,1):
                along = side*BACK
                plate(p+along*((.24+edge)/2),-.020,.076,.24-edge,.047,GREY)
                plate(p+along*(edge-.047/2),-.020,.043,.047,.047,GREY)

    sign = pole+UP*2.78
    # A 2 mm pressed relief stops 12 mm short of the unchanged rim.
    plate(sign,.0685,.0715,.906,.906,(166,169,165))
    panel(sign+ARM*.096,.93,.93,.051,GREY,LIGHT)
    panel(sign+ARM*.129,.918,.918,.02,(224,236,48))
    panel(sign+ARM*.149,.716,.716,.024,(36,82,168))
    # Triangle, four tread marks and an articulated walking silhouette.
    panel_plane = sign+ARM*.17
    mesh.bar(panel_plane-.262*UP,panel_plane+.309*UP,.641,TRIM,(246,246,237),.012,ARM,.028)
    def pen(x,y,x2,y2,d):
        at = panel_plane+ARM*.015
        mesh.bar(at+BACK*x+UP*y,at+BACK*x2+UP*y2,d,TRIM,(34,38,41),.012,ARM)
    for k in range(-2,3):
        pen(k*.099,-.245,k*.09,-.212,.066)
    pen(.036,.102,.036,.177,.075)
    pen(.022,.092,-.041,-.054,.068)
    pen(-.042,-.031,-.152,-.185,.045)
    pen(-.038,-.035,.035,-.084,.042)
    pen(.032,-.068,.10,-.195,.042)
    pen(.014,.064,.109,-.049,.032)
    pen(.012,.072,-.084,.036,.033)
    pen(-.076,.042,-.115,-.038,.03)
    # Match the pictogram black and keep the unlit lens a dark amber.
    panel(pole+ARM*.106+UP*3.48,.286,.29,.119,(34,38,41))
    panel(pole+ARM*.173+UP*3.48,.202,.20,.026,(82,62,32))
    # Tilted solar panel. Keep the bracket seat and inset the cells 1 mm into the rim.
    rim_depth, cell_depth, strip_depth = .046, .005, .002
    mesh.bar(at-axis*.22,at+axis*.22,.63,LIGHT,GREY,rim_depth,front)
    cells = at+front*((rim_depth+cell_depth)/2-.001)
    half_height, strip_width = .20, .003
    mesh.bar(cells-axis*half_height,cells+axis*half_height,.594,TRIM,(30,46,65),cell_depth,front)
    # Seat five dividers 0.5 mm into the face and leave six equal clear rows.
    strips = cells+front*((cell_depth+strip_depth)/2-.0005)
    pitch = (2*half_height+strip_width)/6
    for j in range(-2,3):
        v = strips+axis*(j*pitch)
        mesh.bar(v-.295*BACK,v+.295*BACK,strip_width,LIGHT,(107,124,140),strip_depth,front)


def apron(mesh):
    # Keep the sloped plaza on the existing DEM. Clip at every native grid
    # diagonal so that no long triangle bridges a change of gradient.
    outline = [(-2.52,-17.06),(-3.13,-15.72),(-3.67,-8.),(-4.32,-5.5),
               (-4.36,-2.5),(-3.37,.14),(-2.87,1.31),(2.92,1.31),
               (3.36,.16),(4.29,-2.4),(4.33,-5.45),(3.56,-7.9),
               (2.76,-15.67),(2.04,-17.04)]
    plot = Polygon([MID+ALONG*t+IN*s for t,s in outline])
    for row in json.loads((HERE/"crowns.json").read_bytes())["frontage"]:
        require(plot.distance(Point(row[1:3])) > row[6]*1.65, "trunk in apron")
    polygons = []
    for cell in native(plot):
        cut = plot.intersection(cell)
        if cut.area > 1e-7:
            polygons.extend(geo.constrained_delaunay_triangles(cut).geoms)
    require(abs(sum(p.area for p in polygons)-plot.area)<1e-5, "apron coverage")
    points = np.array([base(pt)+.004*UP for shape in polygons
                       for pt in geo.orient_polygons(shape,exterior_cw=True).exterior.coords[:-1]])
    # Keep fine detail in the stone map. Vary the rim by at most four sRGB
    # steps per channel, using the same XZ field on both sides of each cut.
    edge = geo.distance(plot.boundary, geo.points(points[:, ::2])) < .005
    x, z = (points[edge, ::2] - MID).T
    shade = np.rint(2.5*np.sin(.5*x + .3*z) + 1.5*np.sin(.25*x - .6*z))
    colors = np.tile([229,226,225], (len(points), 1))
    colors[edge] = shade[:, None] + [193,189,187]
    mesh.sheet(STONE,points,colors,np.arange(len(points)).reshape(-1,3))


def bench(mesh, t, color):
    # Both seats face the footway and stand off its edge on the grass.
    xz = MID+t*ALONG-6.23*IN
    mid = base(xz)
    upright = unit(UP-.196*BACK)
    front = unit(BACK+.196*UP)
    for d in (-.713,.713):
        a = mid+d*ARM
        mesh.bar(a-.291*BACK+.413*UP,a+.289*BACK+.413*UP,.055,face=ARM)
        for offset in (-.211,.211):
            b = a+offset*BACK
            mesh.bar(base(b[[0,2]])-.075*UP,b+.415*UP,.052)
        start = a-.274*BACK+.40*UP
        mesh.bar(start,start+.576*upright,.046)
    # Stagger the illustrative wood tones while keeping each seat's mean RGB.
    shifts = (-3, 1, 3, -1) if t < 0 else (1, -3, -1, 3)
    for i, shift in enumerate(shifts):
        q = mid+BACK*(i-1.5)*.125+UP*.459
        tint = tuple(int(c) + shift for c in color)
        mesh.bar(q-.926*ARM,q+.926*ARM,.115,TRIM,tint,.04,UP)
    # Illustrative finish, bottom to top. The exposed plank is slightly lighter.
    for i, lift in enumerate((1, -2, 6)):
        q = mid-.274*BACK+.40*UP+(.186+.128*i)*upright+.040*front
        tint = tuple(c+lift for c in color)
        mesh.bar(q-.926*ARM,q+.926*ARM,.115,TRIM,tint,.036,front)


def check_clearance(mesh):
    # Reserve both existing branches and the crossing. Check the entire
    # projected prism below head height, not just its support centre.
    paths = [LineString(w["xz"]) for w in PLAN["Q16"] if w["id"] in (145117955,129401812,275868778)]
    require(len(paths)==3 and np.linalg.norm(WALK[1]-ROAD[2])<1e-6,"way alignment")
    for a,b,w,d,_,_,_,_ in mesh.bars:
        if min(q[1]-height(*q[[0,2]],"Q16") for q in (a,b)) > 2.3:
            continue
        line = LineString([a[[0,2]],b[[0,2]]])
        for path in paths:
            require(path.distance(line)>1.2+math.hypot(w,d)/2, "approach obstruction")


def bake():
    mesh = Mesh()
    entrance(mesh)
    verge(mesh)
    crossing_sign(mesh)
    for t,color in BENCHES:
        first = len(mesh.bars)
        bench(mesh,t,color)
        add_bolts(mesh,mesh.bars[first:],LIGHT,preview=True)
    check_clearance(mesh)
    apron(mesh)
    mesh.sheet(PAINT,*paint())
    mesh.sheet(PAINT,*grit())
    raw, shape = mesh.finish()
    positions, faces = kerb.collider(sys.modules[__name__])
    shape["kerbVertices"] = [dict(zip("xyz",row)) for row in (positions-ORIGIN).round(6).tolist()]
    shape["kerbFaces"] = faces.ravel().tolist()
    return raw, shape


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--write",action="store_true")
    args = cli.parse_args()
    raw, shape = bake()
    for suffix, data in ((".bytes",raw),(".json",encode(shape))):
        path = DATA/(NAME+suffix)
        if args.write:
            path.write_bytes(data)
        else:
            require(path.read_bytes()==data,"stale "+path.name)
    print(NAME, shape["vertices"], shape["triangles"], len(raw), shape["sha256"])
