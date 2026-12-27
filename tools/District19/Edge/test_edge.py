"""Offline regression tests. Supply the repository root as the only argument if staged."""
import contextlib
import copy
import csv
import io
import math
import sys
import unittest
from pathlib import Path

import edge as e


def frustum(site, tiles, width, height):
    """Clip the south rim to four side planes. No occlusion or depth clipping."""
    import numpy as np
    eye = np.array(site["front_eye"])
    forward = np.array(site["target"])-eye
    forward /= np.linalg.norm(forward)
    right = np.cross([0,1,0],forward)
    right /= np.linalg.norm(right)
    up = np.cross(forward,right)
    v = math.tan(math.radians(site["vertical_fov"])/2)
    h = v*width/height
    planes = np.array([forward*h+right,forward*h-right,forward*v+up,forward*v-up])
    result = {}
    for q,tile in tiles.items():
        if tile["bounds"].zmax != 94:
            continue
        spans = []
        for x0,x1,y0,y1,_ in e.mesh.cut(tile,2,94):
            a = planes @ (np.array([x0,y0,94])-eye)
            b = planes @ (np.array([x1,y1,94])-eye)
            if np.any((a < 0) & (b < 0)):
                continue
            lo = max([0.]+[p/(p-r) for p,r in zip(a,b) if p < 0])
            hi = min([1.]+[p/(p-r) for p,r in zip(a,b) if r < 0])
            if lo < hi:
                spans.append((x0+lo*(x1-x0),x0+hi*(x1-x0)))
        if spans:
            result[q] = dict(xmin=round(float(min(spans)[0]),6),xmax=round(float(max(spans)[1]),6),
                             length_m=round(float(sum(b-a for a,b in spans)),6))
    return result


class EdgeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        e.setup(ROOT)
        cls.tiles = e.assemble.validate(["Q14","Q33","Q34"])
        cls.source = e.read(e.HERE/"ways.json")
        cls.box = e.border.load_bounds(ROOT/"map/cells.csv")["Q32"]
        cls.samples = e.border.load_profiles(e.DOC/"border_heights.csv","Q32")["N"]
        cls.curve = e.border.edge_curve(cls.samples,cls.box,"N","Q32")
        with (e.DOC/"seams.csv").open(encoding="utf8",newline="") as stream:
            cls.exits = list(csv.reader(stream))[1:]
        with (e.DOC/"widths.csv").open(encoding="utf8",newline="") as stream:
            cls.runs = [(float(r["x0"]),float(r["x1"]),(r["material"],r["rgb"]))
                        for r in csv.DictReader(stream)]

    def pair(self, exits):
        ref = dict(bounds=self.box,curves={"N":self.curve},seams=exits)
        e.assemble.check_pair("Q33",self.tiles["Q33"],"Q32",ref)

    def test_repeat(self):
        with contextlib.redirect_stdout(io.StringIO()):
            first = e.build(ROOT,self.source)
            self.assertEqual(first,e.build(ROOT,self.source))
        for name,text in first.items():
            self.assertEqual(text,(e.DOC/name).read_text(encoding="utf8"),name)

    def test_profile_and_exits(self):
        self.assertEqual((len(self.samples),len(self.exits)),(331,7))
        self.pair(self.exits)
        count,peak = e.border.compare_curves(self.curve,self.tiles["Q33"]["curves"]["S"])
        self.assertEqual(count,381)
        self.assertLess(peak,1e-6)
        self.assertFalse(e.border.height_mismatches(.001))
        self.assertTrue(e.border.height_mismatches(.001001))

    def test_missing_anchors_and_endpoints(self):
        for i in [0,1,-1]:
            rows = list(self.samples)
            rows.pop(i)
            with self.assertRaises(ValueError):
                e.border.edge_curve(rows,self.box,"N","missing")

    def test_submetre_spike(self):
        curve = list(self.curve)
        i = next(i for i,(x,_) in enumerate(curve) if x % 1)
        x,y = curve[i]
        curve[i] = (x,y+.002)
        self.assertTrue(e.border.height_mismatches(e.border.compare_curves(
            curve,self.tiles["Q33"]["curves"]["S"])[1]))

    def test_bad_exits(self):
        for rows in [self.exits[:-1],self.exits+self.exits[:1]]:
            with self.assertRaises(ValueError):
                self.pair(rows)
        for i,value in [(0,"S"),(1,"Q13"),(2,"0"),(4,"nan"),(5,"94.01"),
                        (8,"0"),(9,"0"),(10,"9.85"),(11,"5.002"),(12,"sand")]:
            rows = copy.deepcopy(self.exits)
            rows[0][i] = value
            with self.subTest(field=i), self.assertRaises(ValueError):
                self.pair(rows)

    def test_missing_or_overlapping_shoulder(self):
        for rows in [self.runs[:1]+self.runs[2:],self.runs[:2]+self.runs[1:]]:
            with self.assertRaises(ValueError):
                e.compare_width(self.runs,rows,-469,-169)

    def test_color_and_cumulative_shift(self):
        rows = self.runs.copy()
        a,b,(k,c) = rows[1]
        rows[1] = (a,b,(k,"000000"))
        with self.assertRaises(ValueError):
            e.compare_width(self.runs,rows,-469,-169)
        for distance in (.0004,.0006):
            rows = self.runs.copy()
            rows[0] = (-469,a+distance,rows[0][2])
            rows[1] = (a+distance,b+distance,(k,c))
            rows[2] = (b+distance,*rows[2][1:])
            if distance < .0005:
                self.assertAlmostEqual(e.compare_width(self.runs,rows,-469,-169),.0008)
            else:
                with self.assertRaises(ValueError):
                    e.compare_width(self.runs,rows,-469,-169)

    def test_actual_north_cache(self):
        runs,_ = e.cut(self.tiles["Q34"],"S")
        e.compare_mesh(self.tiles["Q33"],self.tiles["Q34"]["curves"]["S"],runs)

    def test_camera_clip(self):
        site = e.property_metrics(ROOT)
        spans = frustum(site,self.tiles,1344,814)
        self.assertAlmostEqual(spans["Q33"]["length_m"],159.572171,places=5)
        self.assertEqual(spans["Q14"]["length_m"],300)
        self.assertNotIn("Q34",spans)

    def test_corner_without_axis(self):
        runs,_ = e.cut(self.tiles["Q14"],"S")
        info = e.corner(self.source,runs)
        self.assertAlmostEqual(info["west_with_shoulder_m"],.730274,places=5)
        self.assertFalse(any(r[0]=="S" and r[2]=="46033707" for r in self.tiles["Q14"]["seams"]))
        with self.assertRaises(ValueError):
            e.corner(self.source,runs[:-1])


if __name__ == "__main__":
    ROOT = Path(sys.argv.pop(1)).resolve() if len(sys.argv) > 1 else e.HERE.parents[2]
    unittest.main(verbosity=2)
