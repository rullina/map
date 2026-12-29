"""Offline checks for the Q17 example. Generated files stay in a temporary directory."""
from collections import Counter
from hashlib import sha256
import json
from math import dist, hypot
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from xml.etree import ElementTree

from mesh import build
from run import export, encode
from tracks import heights


def cross(p, q, r):
    return (q[0]-p[0])*(r[1]-p[1]) - (q[1]-p[1])*(r[0]-p[0])


def crossings(points, edges):
    # Fixed-point XZ for exact orientation tests at the exported precision.
    pts = [(round(x*1e8), round(z*1e8)) for x,_,z in points]
    items = []
    for a,b in edges:
        (x,z),(u,v) = pts[a],pts[b]
        items.append((min(x,u),max(x,u),min(z,v),max(z,v),a,b))
    active = []
    for item in sorted(items):
        lo,hi,z0,z1,a,b = item
        active = [old for old in active if old[1] >= lo]
        for _,_,u,v,c,d in active:
            if v < z0 or z1 < u or a in (c,d) or b in (c,d):
                continue
            p,q,r,s = pts[a],pts[b],pts[c],pts[d]
            if cross(p,q,r)*cross(p,q,s) <= 0 and cross(r,s,p)*cross(r,s,q) <= 0:
                yield a,b,c,d
        active.append(item)


def nearest(x, y, a, b, h, k):
    """Distance to a finite segment via perpendicular projection, independent of support()."""
    dx,dy = b-a,k-h
    t = max(0.,min(1.,((x-a)*dx+(y-h)*dy)/(dx*dx+dy*dy)))
    return hypot(x-a-t*dx,y-h-t*dy)


class Trial(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.out = Path(tmp.name)
        export(cls.out, depth_mm=40)
        cls.files = {p.name:p.read_bytes() for p in cls.out.iterdir()}
        cls.data = json.loads(cls.files["sections.json"])
        cls.mesh = json.loads(cls.files["mesh.json"])
        cls.probe = json.loads(cls.files["probe.json"])

    def test_export(self):
        self.assertEqual(set(self.files),{"sections.json","mesh.json","wheel.json","wheel.svg","probe.json"})
        with self.assertRaises(ValueError):
            export(self.out, depth_mm=12)
        self.assertEqual(self.files, {p.name:p.read_bytes() for p in self.out.iterdir()})
        for d in (-1, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                export(self.out/"invalid", depth_mm=d)
        self.assertFalse((self.out/"invalid").exists())
        for name in ("sections","mesh"):
            self.assertEqual(sha256(self.files[name+".json"]).hexdigest(),self.probe[name+"_sha256"])
        self.assertEqual(encode(build(self.data,depth_m=.04),"\n"),self.files["mesh.json"])
        self.assertIsNone(self.data["observed_depth_m"])
        self.assertEqual((len(self.data["sections"]),self.data["grass_sections"],self.data["eligible_sections"]),(123,108,101))
        self.assertLess(self.data["max_abs_visible_collision_m"],.000002)
        with self.assertRaises(ValueError):
            heights(self.data["sections"][0],0,depth_m=.04)

    def test_topology(self):
        pts, ids = self.mesh["xyz"], self.mesh["indices"]
        self.assertEqual((len(pts),len(ids)),(1517,8640))
        self.assertEqual(len(set((x,z) for x,_,z in pts)),1517)
        self.assertEqual(set(ids),set(range(1517)))
        edges, cells, area = Counter(), Counter(), 0.
        for face, band in zip(zip(*[iter(ids)]*3,strict=True),self.mesh["bands"],strict=True):
            i,j,k = face
            edges.update((min(u,v),max(u,v)) for u,v in ((i,j),(j,k),(k,i)))
            rows, cols = zip(*(divmod(i,41) for i in face))
            self.assertEqual((max(rows)-min(rows),max(cols)-min(cols)),(1,1))
            self.assertEqual(band,0 if min(cols)<16 else 1 if min(cols)<24 else 2)
            cells[min(rows),min(cols)] += 1
            ny = -cross(*(pts[u][::2] for u in face))
            self.assertGreater(ny,0.)
            area += ny/2
        self.assertAlmostEqual(area,160.124972,places=5)
        self.assertEqual((len(cells),set(cells.values())),(1440,{2}))
        self.assertEqual(Counter(edges.values()),{1:152,2:4244})
        self.assertEqual(list(crossings(pts,edges)),[])
        fixture = [(0,0,0),(1,0,1),(1,0,0),(0,0,1)]
        self.assertEqual(len(list(crossings(fixture,[(0,1),(2,3)]))),1)

    def test_profile(self):
        flat = build(self.data,depth_m=0)
        self.assertEqual(flat["indices"],self.mesh["indices"])
        self.assertEqual([p[1] for p in flat["xyz"]],self.mesh["base_y"])
        for row,section in enumerate(self.data["sections"][41:78]):
            t = min(1,row/6,(36-row)/6)
            x,z = section["origin_xz"]
            nx,nz = section["normal_xz"]
            for c in range(41):
                i = row*41+c
                lo,n,band = (0,16,0) if c<16 else (16,8,1) if c<24 else (24,16,2)
                a,b = section["edges_m"][band:band+2]
                f = (c-lo)/n
                off = a*(1-f)+b*f
                base = heights(section,off,depth_m=0)[1]
                drop = 0 if band==1 else .04*(3*t*t-2*t**3)*16*f*f*(1-f)**2
                expected = (x+nx*off,base-drop,z+nz*off)
                self.assertLess(dist(self.mesh["xyz"][i],expected),1e-8)

    def test_support(self):
        self.assertEqual(self.probe["radius_m"],.30)
        self.assertLess(self.probe["mesh_max_error_m"],1e-8)
        for j,(name,rows) in enumerate(self.probe["profiles"].items()):
            self.assertEqual([r[0] for r in rows],list(range(42,79)))
            self.assertEqual(rows[18][7],0 if j==1 else .04)
            # Independent nearest-segment test along each exported centreline.
            p = [s["centres"][j] for s in self.data["sections"][40:79]]
            chain = [0.]
            for a,b in zip(p,p[1:]):
                chain.append(chain[-1]+dist(a[:2],b[:2]))
            for variant in (0,1):
                y = [p[0][3]]+[r[3+variant] for r in rows]+[p[-1][3]]
                for i,r in enumerate(rows,1):
                    h = r[5+variant]
                    gap = min(nearest(chain[i],h,a,b,m,n) for a,b,m,n in zip(chain,chain[1:],y,y[1:]))
                    self.assertAlmostEqual(gap,.30,delta=2e-8)
                    self.assertAlmostEqual(hypot(r[8+variant],r[10+variant]-h),.30,delta=2e-9)

    def test_transverse(self):
        wheel = json.loads(self.files["wheel.json"])
        for name,delta in zip(("west_outer","west_inner"),(.0387693098,.0381308464)):
            self.assertAlmostEqual(wheel["contact_drop_m"][name],delta)
        lines = ElementTree.fromstring(self.files["wheel.svg"]).findall("{*}polyline")
        for poly,key in zip((lines[1],lines[-1]), ("baseline","trial")):
            pts = [tuple(map(float,p.split(","))) for p in poly.get("points").split()]
            rows = wheel[key]["section"]
            scale = (pts[-1][0]-pts[0][0])/(rows[-1][0]-rows[0][0])
            for (px,py),(x,_,y) in zip(pts,rows,strict=True):
                self.assertAlmostEqual(px-pts[0][0], scale*(x-rows[0][0]),delta=.002)
                self.assertAlmostEqual(py-pts[0][1],-scale*(y-rows[0][2]),delta=.002)


if __name__ == "__main__":
    unittest.main(verbosity=2)
