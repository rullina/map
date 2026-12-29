"""Read-only evidence checks for the 0 and 40 mm cases. Run with Python -B."""
from collections import Counter
from math import dist
import json
from hashlib import sha256
from run import ROOT
import unittest
import drainage as d

from mesh import build
from tracks import baseline


def reaches(start, adj, exits, y, limit, inclusive):
    """Independent threshold connectivity check without the spill solver."""
    seen, pending = set(), [start]
    while pending:
        i = pending.pop()
        if i in seen or y[i] > limit or (not inclusive and y[i] == limit):
            continue
        if i in exits:
            return True
        seen.add(i)
        pending.extend(adj[i] - seen)
    return False


class Evidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mesh = d.read_trial("mesh.json", d.MESH_SHA)
        cls.sections = d.read_trial("sections.json", d.SECTIONS_SHA)
        cls.adj, cls.rim = d.topology(cls.mesh)
        cls.cases = list(d.cases(cls.mesh))

    def test_sources_and_unchanged_boundary(self):
        m = self.mesh
        self.assertIsNone(m["observed_depth_m"])
        encoded = json.dumps(baseline(ROOT), separators=(",", ":"), allow_nan=False)
        self.assertEqual(d.sha256((encoded+"\r\n").encode()).hexdigest(), d.SECTIONS_SHA)
        self.assertEqual(m, build(self.sections, depth_m=.04))
        control = build(self.sections, depth_m=0)
        self.assertEqual(m["indices"], control["indices"])
        self.assertEqual(m["base_y"], [p[1] for p in control["xyz"]])
        self.assertEqual([p[::2] for p in m["xyz"]], [p[::2] for p in control["xyz"]])
        self.assertEqual(m["stations_m"], list(range(42, 79)))
        self.assertEqual((m["columns"], m["centre_columns"]), (41, [8, 20, 32]))
        self.assertEqual(list(zip(m["band_names"], m["centre_columns"]))[::2], list(d.TRACKS))
        self.assertEqual((len(self.adj), len(m["indices"])//3), (1517, 2880))
        self.assertEqual(self.rim, {i for i in range(1517) if i//41 in (0, 36) or i%41 in (0, 40)})
        for i in self.rim:
            self.assertEqual(m["xyz"][i], control["xyz"][i])

    def test_continuous_centre_edges_and_existing_turn(self):
        for k, (_, col) in enumerate(d.TRACKS):
            ids = list(range(col, 1517, 41))
            for a, b in zip(ids, ids[1:]):
                self.assertIn(b, self.adj[a])
            for mm, y, _, _ in self.cases:
                line = [y[i] for i in ids]
                self.assertEqual([a > b for a,b in zip(line,line[1:])], [True]*5+[False]*31)
                self.assertTrue(all(a < b for a,b in zip(line[5:],line[6:])))
                expected = {0: (16.52413,17.53446), 40: (53.56116,54.57150)}
                self.assertAlmostEqual(1000*d.line_depths(line)[5], expected[mm][k])
                self.assertGreater(line[-1], line[0])
                for i in ids[6:31]:
                    self.assertAlmostEqual(y[i], self.mesh["base_y"][i] - mm/1000, delta=1e-8)
            self.assertAlmostEqual(1000*(self.mesh["base_y"][ids[5]] - self.mesh["xyz"][ids[5]][1]),37.03704,delta=1e-5)
            self.assertGreater(self.sections["sections"][40]["centres"][2*k][3], self.mesh["base_y"][ids[0]])
            self.assertGreater(self.sections["sections"][78]["centres"][2*k][3], self.mesh["base_y"][ids[-1]])

    def test_new_interior_minima_and_spill_saddles(self):
        row = 5*41  # station 47
        for mm, y, level, _ in self.cases:
            lows = {i for i, nbr in enumerate(self.adj) if i not in self.rim and all(y[j] > y[i] for j in nbr)}
            self.assertEqual(lows, set() if mm == 0 else {row+10, row+34})
            depths = Counter(h for h,b in zip(level,y) if h>b)
            self.assertEqual(depths, {} if mm == 0 else {17.36972810:11, 17.23121492:11})
            if mm == 0:
                self.assertEqual(level,y)
                continue
            for col, saddle, axis_mm, low_mm in [(8,15,.39627,5.79882), (32,39,1.49645,6.58466)]:
                axis, bottom, lip = row+col, row+col+2, row+saddle
                self.assertAlmostEqual(1000*(level[axis]-y[axis]), axis_mm)
                self.assertAlmostEqual(1000*(level[bottom]-y[bottom]), low_mm)
                self.assertEqual(max(y[bottom:row+41]), y[lip])
                self.assertTrue(all(i+1 in self.adj[i] for i in range(axis,row+40)))
                self.assertAlmostEqual(dist(self.mesh["xyz"][axis][::2], self.mesh["xyz"][bottom][::2]),
                                       .20096 if col==8 else .19457, delta=1e-6)
                for start in (axis,bottom):
                    self.assertEqual(level[start],y[lip])
                    self.assertFalse(reaches(start,self.adj,self.rim,y,y[lip],False))
                    self.assertTrue(reaches(start,self.adj,self.rim,y,y[lip],True))

    def test_outlet_sensitivity_and_short_apron(self):
        exits = {i for i in self.rim if i//41 in (0,36)}
        for mm, y, rim, ends in self.cases:
            self.assertTrue(all(a <= b for a,b in zip(rim,ends)))
            self.assertEqual([i//41+42 for i in range(32,1517,41) if ends[i]>y[i]],
                             [] if mm==0 else [46,47,48,49])
            self.assertEqual([i//41+42 for i in range(8,1517,41) if ends[i]>y[i]], [] if mm==0 else [47])
            self.assertAlmostEqual(1000*max(h-v for h,v in zip(ends,y)),16.92338 if mm==0 else 20.75596)
            if mm:
                for c, depth in ((8,.39627),(32,15.66775),(34,20.75596)):
                    i = 5*41+c
                    self.assertAlmostEqual(1000*(ends[i]-y[i]),depth)
                    self.assertFalse(reaches(i,self.adj,exits,y,ends[i],False))
                    self.assertTrue(reaches(i,self.adj,exits,y,ends[i],True))
                self.assertEqual(ends[5*41+34],y[40])
        s = self.sections["sections"][46]
        x = s["edges_m"][-1]
        tail = [(p[0],p[2]) for p in s["profile"] if p[0]>=x]
        self.assertEqual(tail[0][0], x)
        self.assertAlmostEqual(tail[-1][0]-x,.6)
        self.assertTrue(all(a[1] > b[1] for a,b in zip(tail,tail[1:])))
        self.assertAlmostEqual(1000*(tail[0][1]-tail[-1][1]),29.52086,delta=1e-5)

    def test_open_rim_extent_along_actual_edges(self):
        _, y, level, _ = self.cases[1]
        for col, start, end, length in [(8,46.95885,47.29723,.23042), (32,46.86289,47.59792,.94257)]:
            i = 5*41+col
            self.assertEqual([j for j in range(col,1517,41) if level[j] > y[j]], [i])
            # Interpolate the spill plane on each adjoining centre edge.
            neighbours = [i-41, i+41]
            f = [(level[i]-y[i])/(y[j]-y[i]) for j in neighbours]
            self.assertAlmostEqual(47-f[0],start,places=5)
            self.assertAlmostEqual(47+f[1],end,places=5)
            v = self.mesh["xyz"]
            plan = sum(t*dist(v[i][::2],v[j][::2]) for t,j in zip(f,neighbours))
            self.assertAlmostEqual(plan,length,places=5)

    def test_csv(self):
        csv = d.report(self.mesh)
        self.assertEqual(sha256(csv).hexdigest(), "aadef5df6587ae6bc888196dfcaf830e4ab223f4312b4aebf004bfbe125ec4e2")
        self.assertEqual(len(csv.splitlines()),75)


if __name__ == "__main__":
    unittest.main(verbosity=2)
