"""Replay the five exact cuts and reject shifted, repeated, incomplete or misplaced selections."""
import copy
from pathlib import Path
import sys

import numpy as np

def main():
    from exclusion import COUNTS, split

    base, pack = map(Path, sys.argv[1:])
    sys.path.insert(0, str(base/'tools/District15'))
    from common import read, sha
    from probe import load_part

    report = read(Path(__file__).resolve().parents[3]/'docs/District19/Q01P/findings.json')
    rules = read(pack/'suppression.json')['selection']
    pivot = np.array(report['world_xyz'])
    c, s = np.array([6.21, 1.91])/np.linalg.norm([6.21, 1.91])
    basis = np.array([[c, s], [s, -c]])
    for name in COUNTS:
        folder = 'Details' if name.startswith('plants-') else 'quarters'
        path = base/'Assets/StreamingAssets'/folder/name
        assert sha(path) == rules[name]['sha256'] == report['sha256'][path.relative_to(base).as_posix()]
        v, groups = load_part(path)
        origin = report['masks'][name]['origin']
        _, _, result = split(name, v, groups, rules[name], origin, basis, pivot)
        assert result == report['masks'][name]
        for mode in ('shift', 'repeat', 'misplace', 'omit'):
            trial = copy.deepcopy(rules[name])
            first = trial['ranges'][0]
            if mode == 'shift':
                first['first'] -= 1
                first['stop'] -= 1
            elif mode == 'repeat':
                trial['ranges'].append(first)
            elif mode == 'misplace':
                trial['origin_world'][1] += .05
            else:
                trial['ranges'].pop()
            try:
                split(name, v, groups, trial, origin, basis, pivot)
            except AssertionError:
                continue
            raise ValueError((name, mode))
        print(name, 'matched and rejected four mutations')


if __name__ == '__main__':
    main()
