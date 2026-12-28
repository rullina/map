"""Q01 Model16 mesh preflight. Bake the actual TVD1 payload in memory."""
import hashlib
import importlib.util
import io
import json
import math
import struct
import sys
from itertools import combinations
from pathlib import Path
from unittest.mock import patch

import numpy as np
import shapely as sh
from PIL import Image

KEY = 'Q01-274846178'
GROUND = {'G01', 'G02', 'Y01', 'Y02', 'Y03', 'Y04'}
LEAVES = {'50 Olive', '50 Moss', '50 Lime'}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def importer(folder):
    def load(name):
        spec = importlib.util.spec_from_file_location(name, folder / (name + '.py'))
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    # Isolate District15 from any other common.py on the caller's path.
    with patch.dict(sys.modules, common=load('common')):
        g = load('geometry')
    files = {}
    g.save = lambda path, data: files.__setitem__(path, data)
    sha = g.sha
    g.sha = lambda path: digest(files[path]) if path in files else sha(path)
    return g, files


def shells(t):
    # The author emits complete prisms in sequence. Split on balanced edges
    # so a small inverted part cannot hide inside a larger signed sum.
    _, flat = np.unique(t.reshape(-1, 3), axis=0, return_inverse=True)
    edges, volumes, start = set(), [], 0
    for i, (a, b, c) in enumerate(flat.reshape(-1, 3).tolist(), 1):
        for edge in ((a, b), (b, c), (c, a)):
            assert edge not in edges
            if edge[::-1] in edges:
                edges.remove(edge[::-1])
            else:
                edges.add(edge)
        if not edges:
            a, b, c = (t[start:i] - t[start, 0]).transpose(1, 0, 2)
            volumes.append(float(np.einsum('ij,ij', a, np.cross(b, c)) / 6))
            start = i
    assert not edges and min(volumes) > 0
    return volumes


def materials(mats, files, g, pack, archived):
    specs = json.loads((pack / 'materials.json').read_bytes())
    assert {m['name'] for m in mats} == {'50 ' + n for n in specs}
    assert {m['name'] for m in mats if m['both']} == LEAVES
    hashes = {}
    for m in mats:
        name = m['name'][3:]
        s = specs[name]
        assert not m['cutoff'] and not m['leaf']
        assert (m['rough'], m['metallic']) == (s['roughness'], s['metallic'])
        for field, ext, color in [('albedo', '.jpg', 'sRGB'), ('normal', '-n.png', 'Non-Color')]:
            path = name + ext
            raw = files[g.TARGET / 'Textures' / m[field]]
            assert archived['materials'][path] == color
            assert raw == (pack / 'maps' / path).read_bytes()
            hashes[path] = digest(raw)
            with Image.open(io.BytesIO(raw)) as image:
                image.load()
                assert image.mode == 'RGB' and image.size == (s['pixels'],) * 2
                if field == 'normal':
                    normals = np.asarray(image, float) / 127.5 - 1
                    assert normals[..., 2].min() > 0
                    assert np.max(abs(np.linalg.norm(normals, axis=2) - 1)) < .007
    assert len(hashes) == 44 == archived['packed_maps']
    return dict(maps=len(hashes), two_sided=sorted(LEAVES),
                map_sha256_table_digest=digest(json.dumps(hashes, sort_keys=True).encode()))

def inspect(g, files, path, solid):
    source = g.GLB(path)
    j = source.j
    assert j['scenes'] == [dict(nodes=list(range(len(j['nodes']))))]
    assert all(set(n) == {'mesh', 'name'} for n in j['nodes'])
    labels = [n['name'][:3] for n in j['nodes'] for _ in j['meshes'][n['mesh']]['primitives']]
    info = g.bake(path, path.stem, 'collision' if solid else 'building')
    assert info['degenerate'] == info['opposed'] == 0
    raw = files[g.TARGET / info['file']]
    magic, nv, ni, nm = struct.unpack_from('<4sIII', raw)
    assert (magic, nv, ni, nm) == (b'TVD1', info['vertices'], 3 * info['triangles'], len(info['materials']))
    assert len(raw) == 16 + 36 * nv + 4 * ni
    buf = np.frombuffer(raw, g.LAYOUT, nv, 16)
    assert (buf['color'] == 255).all()
    assert np.isfinite(buf['uv']).all() and np.isfinite(buf['norm']).all()
    idx = np.frombuffer(raw, '<u4', ni, 16 + 36 * nv).reshape(-1, 3)
    assert idx.max() < nv
    triangles = buf['pos'][idx].astype(float)
    a, b, c = triangles.transpose(1, 0, 2)
    cross = np.cross(b-a, c-a)
    areas = np.linalg.norm(cross, axis=1)
    dots = np.einsum('ij,ikj->ik', cross / areas[:, None], buf['norm'][idx])
    tex = buf['uv'][idx].astype(float)
    det = np.linalg.det(tex[:, 1:] - tex[:, :1])
    assert dots.min() > .999 and det.max() < 0
    _, ids = np.unique(triangles.reshape(-1, 3), axis=0, return_inverse=True)
    assert len(np.unique(np.sort(ids.reshape(-1, 3), axis=1), axis=0)) == len(idx)
    groups, volumes, batches = {}, [], {}
    offset = 0
    for name, (m, v, ix) in zip(labels, source.meshes(collision_only=solid), strict=True):
        assert v.tobytes() == buf[offset:offset+len(v)].tobytes()
        batches.setdefault(m['name'], []).append(ix.astype('u4') + offset)
        offset += len(v)
        t = v['pos'][ix].astype(float)
        groups.setdefault(name, []).append(t)
        if name in GROUND:
            assert not solid and np.all(v['norm'][:, 1] > 0)
        elif m['both']:
            assert name.startswith('V') and m['name'] in LEAVES
        else:
            volumes.extend(shells(t))
    assert np.array_equal(idx, np.concatenate([np.concatenate(batches[m['name']]) for m in info['materials']]))
    groups = {k: np.concatenate(v) for k, v in groups.items()}
    report = dict(tvd1_sha256=info['sha256'], vertices=nv, triangles=len(idx),
                  nodes=len(j['nodes']), materials=nm, duplicates=0, opposed=0, degenerate=0,
                  min_corner_dot=float(dots.min()), min_area_m2=float(areas.min()/2),
                  min_abs_uv_det=float(-det.max()), closed_solids=len(volumes),
                  min_signed_m3=min(volumes))
    return report, groups, info['materials']


def overlaps(groups):
    # Positive XZ projection overlap is a candidate, not a 3D penetration.
    footprints = {k: sh.union_all(sh.polygons(t[:, :, [0, 2]])) for k, t in groups.items()}
    return {a + '/' + b: area for a,b in combinations(footprints, 2)
            if (area := footprints[a].intersection(footprints[b]).area) > 0}


def probe(groups, origin, direction, length):
    # Moller-Trumbore, front faces only. Return the first positive hit.
    hits = []
    for name, t in groups.items():
        if name in GROUND or name.startswith('V'):
            continue
        a, b, c = t.transpose(1, 0, 2)
        e, f = b-a, c-a
        p = np.cross(direction, f)
        q = np.cross(origin-a, e)
        d = (e*p).sum(axis=1)
        u, v, h = ((origin-a)*p).sum(axis=1), q @ direction, (q*f).sum(axis=1)
        keep = (d > 1e-12) & (u >= 0) & (v >= 0) & (u+v <= d) & (h >= 0) & (h <= length*d)
        if keep.any():
            hits.append((float((h[keep]/d[keep]).min()), name))
    return min(hits) if hits else None


def rays(visual, collision, pivot):
    angle = math.radians(15.8)
    s, c = math.sin(angle), math.cos(angle)
    axes = np.array([[c,0,s], [-s,0,c], [0,1,0]])
    # X along frontage, then depth and height in metres. Compare first
    # exterior hits including intentional reveal and hardware offsets.
    out = {}
    for label, start, axis, vis, col in [
        ('front', (-1.8,-8,1.82), 2, 'H02','H01'),
        ('rear', (1.8,8,1.82), -2, 'H02','H01'),
        ('east', (7,2,1.82), -1, 'H02','H01'),
        ('west', (-7,2,1.82), 1, 'H02','H01'),
        ('door', (-7,-.74,1.61), 1, 'H03','H01'),
        ('window', (.35,-8,1.81), 2, 'H03','H01'),
        ('roof', (2.13,.18,8), -3, 'H06','H06'),
        ('step', (-6.94,-.7,1), -3, 'H04','H04'),
        ('west_cover', (-16,1,5), -3, 'Y05','Y05'),
        ('rear_cover', (-6,17,4), -3, 'G03','G03'),
        ('panel', (1.12,-12,.94), 2, 'F01','F01'),
        ('drive', (-10.9,-12,.94), 2, 'F02','F02'),
        ('wicket', (-7.45,-12,.94), 2, 'F03','F03'),
        ('post', (-8.02,-12,.94), 2, 'F04','F04'),
        ('return_rail', (10,-6,.85), -1, 'F05','F05')]:
        r = axes[abs(axis)-1] * np.sign(axis)
        p = start @ axes
        dv, v = probe(visual, p, r, 4.) or (None, None)
        dc, k = probe(collision, p, r, 4.) or (None, None)
        assert (v, k) == (vis, col), label
        if vis == 'H03':
            assert .064 < dv - dc < .067, label
        else:
            assert abs(dv - dc) < (.008 if vis.startswith('F') else 1e-6), label
        out[label] = [(pivot + p).tolist(), (pivot+p+dv*r).tolist(), (pivot+p+dc*r).tolist()]
    # F05 uses a solid panel behind spaced pickets. Check between them
    # and above both without moving the successful rail sample.
    r = -axes[0]
    for h in (.55, 1.10):
        p = [10, -6, h] @ axes
        assert probe(visual, p, r, 4.) is None
        hit = probe(collision, p, r, 4.)
        assert (hit is None if h > 1 else hit[1] == 'F05')
        out[f'return_gap_{h}'] = [(pivot+p).tolist(), None, (pivot+p+hit[0]*r).tolist() if hit else None]
    return out


def run(base, pack):
    if not __debug__:
        raise RuntimeError('Run without -O')
    folder = base / 'tools/District15'
    g, files = importer(folder)
    o, = json.loads((pack / 'placement.json').read_bytes())['objects']
    assert o['id'] == KEY and o['yaw'] == 0 and o['world_xyz'] == [-1136.19,36.,-249.92]
    archive = json.loads((pack / 'packed.json').read_bytes())
    inputs = [pack / k for k in ('placement.json', 'materials.json', 'packed.json', o['glb'], o['collision'], o['blend'])]
    hashes = {f.name: g.sha(f) for f in inputs + [folder/'geometry.py', folder/'common.py']}
    for name, sha in archive['sha256'].items():
        assert hashes[name] == sha
    a, visual, mats = inspect(g, files, pack/o['glb'], False)
    b, collision, _ = inspect(g, files, pack/o['collision'], True)
    assert a['triangles'] == archive['reopened_visible_triangles'] == 96347
    assert b['triangles'] == archive['reopened_solid_triangles'] == 1780
    maps = materials(mats, files, g, pack, archive)
    gap = float(collision['H06'][:,:,1].min() - collision['H01'][:,:,1].max())
    assert gap == 0
    ground = overlaps({k:visual[k] for k in sorted(GROUND)})
    solids = overlaps(collision)
    assert sum(ground.values()) < 1e-6
    assert set(solids) == {'H01/H06','H04/H06','F01/F04','F04/F05'}
    assert max(solids['F01/F04'], solids['F04/F05']) < .001
    return dict(inputs_sha256=hashes, visual=a, collision=b, materials=maps,
                roof_wall_gap_m=gap, collider_xz_overlap_m2=solids,
                ground_pair_overlap_m2=sum(ground.values()),
                start_visual_solid_xyz=rays(visual, collision, np.array(o['world_xyz'])))


if __name__ == '__main__':
    print(json.dumps(run(*map(Path, sys.argv[1:])), sort_keys=True, allow_nan=False))
