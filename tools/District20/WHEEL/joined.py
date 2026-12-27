"""Offline 25-cell TVD1 checks. Called only by check_wheels.py in joined mode."""
from hashlib import sha256
import json
import struct

import numpy as np


def inventory(objects, expected):
    # Restore the seven original records in memory, then compare their entire
    # canonical representation to the pinned 24-cell V01 register.
    original = []
    for item in sorted((o for o in objects if o['owner'] == 'V01'), key=lambda o: o['key']):
        row = item.copy()
        if row['key'] in expected['cars']:
            assert row['mesh']['file'] == row['key']+'-visual.bytes'
            assert row['mesh']['sha256'] == expected['cars'][row['key']]
            assert not row['mesh'].get('lower') and 'collision' in row
            row['mesh'] = row.pop('collision')
        original.append(row)
    encoded = json.dumps(original, sort_keys=True, separators=(',', ':')).encode()
    assert sha256(encoded).hexdigest() == expected['legacy'], 'V01 placement or collider drift'


def unpack(raw, spec):
    from geometry import LAYOUT
    assert sha256(raw).hexdigest() == spec['sha256'], spec['file']
    magic, count, length, groups = struct.unpack_from('<4sIII', raw)
    assert (magic, count, length, groups) == (
        b'TVD1', spec['vertices'], 3*spec['triangles'], len(spec['materials']))
    assert len(raw) == 16+count*LAYOUT.itemsize+4*length
    vertices = np.frombuffer(raw, LAYOUT, count, 16)
    indices = np.frombuffer(raw, '<u4', length, 16+vertices.nbytes)
    batches = []
    offset = 0
    for mat in spec['materials']:
        n = mat['indices']
        assert n > 0 and n % 3 == 0 and len(indices) >= n
        idx, indices = indices[:n], indices[n:]
        end = int(idx.max())+1
        assert idx.min() == offset and end <= count
        batches.append((mat, vertices[offset:end], (idx-offset).reshape(-1, 3)))
        offset = end
    assert not len(indices) and offset == count
    assert [m['name'] for m, _, _ in batches[-2:]] == ['V01_rubber', 'V01_unresolved_disc']
    return batches[-2:]


def installed(details, item, generated, reject):
    visual, legacy = item['mesh'], item['collision']
    raw = (details/visual['file']).read_bytes()
    solid = (details/legacy['file']).read_bytes()
    actual = unpack(raw, visual)
    collider = unpack(solid, legacy)
    if item['key'] == 'V01-01':
        reject(unpack, solid, visual)
        reject(unpack, raw, legacy)
        reject(unpack, raw[:-1]+bytes([raw[-1]^1]), visual)
    for (saved, v, idx), (mat, src, faces) in zip(actual, generated, strict=True):
        assert saved == dict(mat, leaf=False, indices=faces.size)
        assert v.tobytes() == src.tobytes(), item['key']+' wheel vertices'
        assert np.array_equal(idx, faces), item['key']+' wheel indices'
    # Compare actual indexed triangles, including both old wheel materials.
    solid_tri = np.vstack([v['pos'][i] for _, v, i in collider]).astype(float)
    assert len(solid_tri) == 1904
    return actual, solid_tri


def solid_patch(tri, station, visual_tire, rotation, origin):
    # Old OBJ batches are grouped by material. Select the axle and side in
    # car space instead of assuming triangle order agrees with the new mesh.
    center = tri.mean(1)
    sel = (center[:, 0]*station['x'] > 0) & (center[:, 2]*station['y'] < 0)
    assert sel.sum() == 476
    points = np.unique(tri[sel].reshape(-1, 3), axis=0)
    tire = visual_tire.reshape(-1, 3)
    assert np.max(abs(points.min(0)-tire.min(0))) < 2e-6
    assert np.max(abs(points.max(0)-tire.max(0))) < 2e-6
    patch = points[points[:, 1] < points[:, 1].min()+2e-6]
    assert len(patch) == 2
    return points@rotation+origin, patch@rotation+origin
