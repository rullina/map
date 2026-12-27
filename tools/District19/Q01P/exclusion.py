"""Q01M masks for 52 Pushkina. Use with the original cache before combining selectors."""
from hashlib import sha256

import numpy as np

ROW = 'q01_g3_ne_row.bytes'
FENCE = 'q01_static_details.bytes'
PLANTS = ('q01_vegetation.bytes', 'plants-strip.bytes', 'plants-gate.bytes')
COUNTS = {ROW: (172, 88), FENCE: (382, 382), **dict.fromkeys(PLANTS, (30, 0))}


def solid(name):
    # TavdaQuarterMesh.Solid restricted to the five pinned caches.
    return name != 'glass_s1' and not name.startswith(('trim_window', 'bush_', 'foliage_'))


def split(name, vertices, groups, selector, origin, basis, pivot):
    """Return retained and removed groups in source order with original vertex IDs."""
    if not __debug__:
        raise RuntimeError('Assertions required')
    assert name in COUNTS and origin == selector['origin_world']
    xyz = vertices[:, :3] + origin
    out, removed, ranges = [], [], []
    physical = 0
    for key, rgb, faces in groups:
        cut = np.zeros(len(faces), bool)
        for r in selector['ranges']:
            if r['material'] != key:
                continue
            a, b = r['first'], r['stop']
            assert 0 <= a < b <= len(faces) and b-a == r['count'] and not cut[a:b].any()
            world = xyz[faces[a:b]]
            assert sha256(world.astype('<f8').tobytes()).hexdigest() == r['xyz_f64_sha256']
            cut[a:b] = True
            # Collider is one flat stream, concatenating solid submeshes in file order.
            span = [physical+a, physical+b] if solid(key) else None
            ranges.append([key, a, b, span])
        if name == ROW:
            local = (xyz[faces][:, :, ::2]-pivot[::2]) @ basis
            inside = (abs(local) < [4.6, 6.1]).all((1, 2))
            assert np.array_equal(cut, inside)
        if solid(key):
            physical += len(faces)
        if cut.any():
            removed.append((key, rgb, faces[cut]))
        if not cut.all():
            out.append((key, rgb, faces[~cut]))
        restored = np.empty_like(faces)
        if cut.any():
            restored[cut] = removed[-1][2]
        if not cut.all():
            restored[~cut] = out[-1][2]
        assert restored.tobytes() == faces.tobytes()
    assert len(ranges) == len(selector['ranges'])
    def counts(rows):
        return [sum(len(f) for _, _, f in rows), sum(len(f) for k, _, f in rows if solid(k))]
    assert tuple(counts(removed)) == COUNTS[name]
    assert np.array_equal(np.add(counts(removed), counts(out)), counts(groups))
    def collider(rows):
        return np.concatenate([f for k, _, f in rows if solid(k)] or [np.empty((0, 3), '<i4')])
    source = collider(groups)
    mask = np.zeros(len(source), bool)
    for _, _, _, span in ranges:
        if span:
            mask[slice(*span)] = True
    assert np.array_equal(source[mask], collider(removed))
    assert np.array_equal(source[~mask], collider(out))
    # Compact independently for each branch, as for a District15 residual.
    for rows in (out, removed):
        used = np.unique(np.concatenate([f.ravel() for _, _, f in rows]))
        for _, _, faces in rows:
            assert np.array_equal(vertices[used][np.searchsorted(used, faces)], vertices[faces])
    return out, removed, dict(origin=origin, ranges=ranges, cut=counts(removed), keep=counts(out))
