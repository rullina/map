"""Compare rendered terrain layers at every breakpoint of each shared border."""
from itertools import combinations
import struct

import numpy as np

import assemble


def ground(tile):
    for part in tile['manifest']['modules']:
        name = part['cache']
        if not (name.endswith('_ground.bytes') or name == 'q01_roads_seams_nw.bytes'):
            continue
        with (assemble.QUARTERS / name).open('rb') as f:
            tag, version, n, groups = struct.unpack('<4siii', f.read(16))
            if (tag, version, n) != (b'Q01M', 1, part['vertices']):
                raise ValueError(name)
            vs = np.fromfile(f,'<f4',n*6).reshape(n,6)[:,:3].astype(float) + part['origin_world']
            for _ in range(groups):
                key = f.read(f.read(1)[0]).decode()
                rgb = f.read(3).hex()
                ids = np.fromfile(f,'<u4',struct.unpack('<i',f.read(4))[0]).reshape(-1,3)
                if name.startswith('q01_') and key in ('road_worn','paint_crossing','paint_yellow'):
                    continue
                yield (key,rgb), vs[ids]


def cut(tile, axis, value):
    sections = []
    for material, faces in ground(tile):
        hits = abs(faces[:,:,axis] - value) < 1e-6
        mask = hits.sum(axis=1) == 2
        for edge in faces[mask][hits[mask]].reshape(-1,2,3):
            a,b = sorted(edge, key=lambda v:v[2-axis])
            sections.append((a[2-axis],b[2-axis],a[1],b[1],material))
    return sections


def sample(rows, lo, hi):
    found = [(a,b,y,z,m) for a,b,y,z,m in rows if a < (lo+hi)/2 < b]
    if len(found) != 1:
        raise ValueError(f'Border gap or overlap at {lo}..{hi}: {found}')
    a,b,y,z,m = found[0]
    return m, y + (z-y)*(np.array([lo,hi])-a)/(b-a)


def check(tiles):
    for left,right in combinations(tiles,2):
        a,b = (tiles[q]['bounds'] for q in (left,right))
        for axis, low, high, start, end in [(0,'xmin','xmax','zmin','zmax'),(2,'zmin','zmax','xmin','xmax')]:
            lo = max(getattr(t,start) for t in (a,b))
            hi = min(getattr(t,end) for t in (a,b))
            boundary = max(getattr(t,low) for t in (a,b))
            if hi <= lo or boundary != min(getattr(t,high) for t in (a,b)):
                continue
            cuts = [cut(tiles[q],axis,boundary) for q in (left,right)]
            knots = sorted({lo,hi} | {v for side in cuts for row in side for v in row[:2] if lo < v < hi})
            peak = mismatch = 0
            for u,v in zip(knots,knots[1:]):
                (m,y),(n,z) = [sample(side,u,v) for side in cuts]
                peak = max(peak, abs(y-z).max())
                if m != n:
                    mismatch += v-u
            print(f'{left}/{right} {hi-lo:g} m, {len(knots)} knots, max height gap {peak*1000:.4f} mm, differing material length {mismatch*1000:.4f} mm')
            if max(peak,mismatch) > .001:
                raise ValueError(f'Invalid terrain join {left}/{right}')
