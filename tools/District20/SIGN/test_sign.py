"""Negative controls against the actual Q01M geometry. Read-only."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import numpy as np
import check_sign as sign


class PlaqueTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sys.path.insert(0,str(sign.ROOT/"tools/District15"))
        from probe import load_part
        v,groups = load_part(sign.ROOT/"Assets/StreamingAssets/quarters/q01_optional.bytes")
        ids, = [t for n,r,t in groups if n=="print_gold"]
        cls.xyz = v[ids,:3].astype(float) + sign.ORIGIN
        cls.normals = v[ids,3:]
        depth = sign.local(cls.xyz)[...,2]
        cls.front = np.all(abs(depth-.208)<sign.EPS,axis=1)
        cls.side = np.any(depth<.195,axis=1)

    def test_cache(self):
        sign.check_gold(self.xyz,self.normals)

    def test_camera_without_reflection(self):
        project = sign.project
        with patch.object(sign,"project",lambda points:[1600.,0.] + project(points)*[-1.,1.]):
            with self.assertRaisesRegex(ValueError,"reflection"):
                sign.check_gold(self.xyz,self.normals)

    def test_reversed_winding(self):
        wrong = self.xyz.copy()
        wrong[self.front] = wrong[self.front,::-1]
        with self.assertRaisesRegex(ValueError,"normals"):
            sign.check_gold(wrong,self.normals)

    def test_missing_returns(self):
        with self.assertRaisesRegex(ValueError,"return"):
            sign.check_gold(self.xyz[~self.side],self.normals[~self.side])

    def test_duplicate_face(self):
        first = np.flatnonzero(self.front)[:1]
        with self.assertRaisesRegex(ValueError,"overlapping"):
            sign.check_gold(np.vstack([self.xyz,self.xyz[first]]),
                            np.vstack([self.normals,self.normals[first]]))

    def test_coplanar_letters(self):
        wrong = self.xyz.copy()
        points = abs(sign.local(wrong)[...,2]-.208)<sign.EPS
        wrong[points] -= .013 * np.array([sign.OUT[0],0.,sign.OUT[1]])
        with self.assertRaisesRegex(ValueError,"plane"):
            sign.check_gold(wrong,self.normals)


if __name__=="__main__":
    if len(sys.argv)==2 and Path(sys.argv[1]).is_dir():
        sign.ROOT = Path(sys.argv.pop()).resolve()
    unittest.main()
