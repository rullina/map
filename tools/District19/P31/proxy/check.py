"""Read-only regression test. Run python -B check.py ROOT from this folder."""
import json
import sys
from pathlib import Path

import numpy as np

from building import (Buffer, CACHE, PINS, PROBE, checked, digest, module,
                      replay, require, select, trace)


def reject(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return
    raise RuntimeError(f'{fn.__name__} accepted invalid input')


def check(root):
    raw = {p: (root / p).read_bytes() for p in PINS}
    data = {p: checked(p, b) for p, b in raw.items()}
    for path, source in raw.items():
        reject(checked, path, source + b'!')
    probe = module(root / PROBE, data[PROBE])
    v, groups = probe.load_part(Buffer(data[CACHE]))
    compact, retained, report = select(root)
    require(report == json.loads(Path(__file__).with_name('building.json').read_bytes()), 'Report drift')
    output = Buffer()
    probe.write_part(output, compact, retained)
    require(digest(output.getvalue()) == report['residual_sha256'], 'Residual changed')
    reject(checked, CACHE, output.getvalue())
    # Compare complete original face records to both residual streams at every interval boundary.
    for flat, size in [('flat_render', 1664), ('flat_collision', 704)]:
        def faces(verts, parts):
            return np.concatenate([verts[indices] for k, _, indices in parts
                                   if flat == 'flat_render' or k not in ('glass_s1', 'trim_window_white')])
        old = faces(v, groups)
        new = faces(compact, retained)
        keep = np.ones(len(old), dtype=bool)
        for first, end in report[flat].values():
            require(0 <= first < end <= len(old) and keep[first:end].all(), 'Overlap')
            keep[first:end] = False
        require(len(new) == size and old[keep].tobytes() == new.tobytes(), flat)
    records = replay(root, data)
    origin = report['origin_world']
    reject(trace, v, groups, records, np.add(origin, [0.001, 0, 0]))
    # Swap P31's final vent face with the next building's first vent face.
    name, color, idx = groups[0]
    wrong = idx.copy()
    wrong[[9, 10]] = wrong[[10, 9]]
    reject(trace, v, [(name, color, wrong)] + groups[1:], records, origin)
    wrong_v = v.copy()
    wrong_v[idx[0, 0], 4] += 0.1
    reject(trace, wrong_v, groups, records, origin)
    require(select(root)[2] == report, 'Non-deterministic selection')
    require(all((root / k).read_bytes() == b for k, b in raw.items()), 'Source changed')
    print('PASS 172/88 removed, 1664/704 preserved, replay and rollback inputs intact, 16 invalid cases rejected')


if __name__ == '__main__':
    check(Path(sys.argv[1]).resolve())
