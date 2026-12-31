"""Run with python -B test_audit.py BASE. Uses read-only input and in-memory mutations."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

import numpy as np

from audit import KEYS, REFERENCE, audit, check_inventory, check_selection, read, sample

ROOT = Path(sys.argv.pop(1))


class T12(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = read(ROOT / 'Assets/StreamingAssets/Details/index.json')['objects']
        cls.placements = read(ROOT / 'docs/District15/Sources/T12/placement.json')

    def test_baseline(self):
        report, _ = audit(ROOT)
        self.assertEqual(report, read(REFERENCE))
        self.assertEqual([r['id'] for r in report['crowns'] if r['q02_vertices']], ['T12-S3'])

    def test_frame_selection(self):
        base = ('"Aerial study only  /  Unsupported crowns and western shrub"\n'
                'case "outline": return Current==6;\n'
                'foreach (var (obj,mode) in additions) obj.SetActive(enabled && Matches(mode));')
        current = base.replace('Matches(mode)', '(Matches(mode) || (SchoolLook.Active && Current==2 &&\n'
                               '    mode=="parking" && obj.name=="parking-clear"))')
        for code, school in ((base, False), (current, True)):
            check_selection(code, school)
            with self.assertRaisesRegex(ValueError, 'frame selection'):
                check_selection(code, not school)
            for old, new in (('Current==6', 'Current==5 || Current==6'),
                             ('enabled &&', 'enabled ||'), ('Unsupported crowns', 'Supported crowns')):
                with self.subTest(old=old, school=school), self.assertRaisesRegex(ValueError, 'frame selection'):
                    check_selection(code.replace(old, new) + '/*' + code + '*/', school)
        for old, new in (('SchoolLook.Active && ', ''), ('Current==2', 'Current==5'),
                         ('mode=="parking"', 'mode=="outline"'), ('obj.name=="parking-clear"', 'true'),
                         ('"parking-clear"', '"parking-clear "'), ('&& obj.name', '|| obj.name')):
            with self.subTest(old=old), self.assertRaisesRegex(ValueError, 'frame selection'):
                check_selection(current.replace(old, new) + '/*' + current + '*/', True)

    def test_inventory(self):
        check_inventory(self.rows, self.placements)
        for change in (dict(key=KEYS[1]), dict(mode='strip'), dict(epoch='2019-06'),
                       dict(owner='T02'), dict(solid=True), dict(yaw=180),
                       dict(origin=[0, 0, 0]), dict(parent='274846205')):
            with self.subTest(change=change), self.assertRaises(ValueError):
                rows = deepcopy(self.rows)
                next(r for r in rows if r['key'] == KEYS[0]).update(change)
                check_inventory(rows, self.placements)
        with self.assertRaises(ValueError):
            check_inventory(self.rows, self.placements[:-1])
        with self.assertRaises(ValueError):
            check_inventory(self.rows + [next(r for r in self.rows if r['key'] == KEYS[0])],
                            self.placements)

    def test_seam(self):
        tris = np.array([[[0, 0, -207], [1, 1, -206], [0, 1, -206]],
                         [[1, 1, -206], [0, 1, -206], [1, 2, -205]]], dtype=float)
        xz = np.array([[.25, -206.25], [.5, -206], [.75, -205.75]])
        h, top = sample(tris, xz)
        np.testing.assert_allclose(h, [.75, 1, 1.25])
        self.assertAlmostEqual(top, 1.25)
        with self.assertRaisesRegex(ValueError, 'coverage'):
            sample(tris[:1], xz)
        tris[1, :, 1] += .002
        with self.assertRaisesRegex(ValueError, 'conflicting'):
            sample(tris, xz)


if __name__ == '__main__':
    unittest.main(verbosity=2)
