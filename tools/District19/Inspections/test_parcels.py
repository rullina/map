"""Desktop-only regression checks for synthetic failures and the dated parcel set."""
import copy
import hashlib
from pathlib import Path
import sys
import unittest
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'District16'))
from check_parcels import check_editions, road_clearance, DETAILS, read
from pushkina import filter_groups, counts


class TestDates(unittest.TestCase):

    def setUp(self):
        self.lots = read(DETAILS/'parcels.json')['objects']

    def test_edition(self):
        check_editions(self.lots)
        groups = [p for p in self.lots if p.get('edition')]
        self.assertEqual(len(groups),3)
        check_editions(self.lots[::-1])
        for k,v in {'frame':2,'epoch':'2019-06','cell':'Q02','replaces':0,'edition':'other'}.items():
            with self.subTest(field=k):
                changed=copy.deepcopy(groups)
                changed[0][k]=v
                with self.assertRaises(AssertionError):
                    check_editions(changed)
        for wrong in (groups[1:],groups+[groups[0]],groups[:2]+[groups[0]],[]):
            with self.assertRaises(AssertionError):
                check_editions(wrong)

    def test_first_six_are_stable(self):
        self.assertEqual([p['id'].split('-')[0] for p in self.lots[:6]],
                         ['Q18','Q36','Q16','Q33','Q35','Q02'])


class TestClearance(unittest.TestCase):

    def test_vertical_and_tangent(self):
        ground = np.array([[[0,10,0],[1,10,0],[0,10,1]]],float)
        wall = np.array([[[.1,12,.8],[.1,14,.8],[.8,12,.1]]],float)
        self.assertEqual(road_clearance(wall,[ground]),2.)
        wall[0,0,1]=11.875
        self.assertEqual(road_clearance(wall,[ground]),1.875)
        corner = np.array([[[1,11,0],[1,13,0],[2,11,0]]],float)
        self.assertEqual(road_clearance(corner,[ground]),1.)
        corner[:,:,0]+=.0001
        self.assertIsNone(road_clearance(corner,[ground]))
        self.assertIsNone(road_clearance(np.array([[[.8,13,.8],[.8,12,.9],[.9,14,.8]]]),[ground]))


class TestCuts(unittest.TestCase):

    def setUp(self):
        self.vertices = np.arange(72,dtype='<f4').reshape(-1,6)
        self.groups = [('wall',b'abc',np.arange(9).reshape(-1,3)),
                       ('bush_green',b'xyz',np.arange(9,12).reshape(1,3))]
        xyz=self.vertices[3:6,:3].astype('<f8')
        self.span=dict(material='wall',first=1,stop=2,count=1,id='99',
                       xyz_f64_sha256=hashlib.sha256(xyz.tobytes()).hexdigest())

    def cut(self,ranges):
        return filter_groups(self.vertices,self.groups,dict(ranges=ranges,origin_world=[0.,0.,0.]),99,True)

    def test_boundary(self):
        before=copy.deepcopy(self.groups)
        rest=self.cut([self.span])
        self.assertEqual(counts(before),[4,3])
        self.assertEqual(counts(rest),[3,2])
        self.assertEqual(rest[0][1],before[0][1])
        np.testing.assert_array_equal(rest[0][2],[[0,1,2],[6,7,8]])
        np.testing.assert_array_equal(rest[1][2],self.groups[1][2])
        np.testing.assert_array_equal(self.groups[0][2],before[0][2])

    def test_bad_range(self):
        for bad in ({'first':-1},{'stop':8},{'count':0},{'material':'absent'},{'id':'77'},
                    {'first':0,'stop':1},{'xyz_f64_sha256':'0'*64}):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.cut([self.span|bad])
        for ranges in ([],[self.span,self.span]):
            with self.assertRaises(ValueError):
                self.cut(ranges)


if __name__=='__main__':
    unittest.main()
