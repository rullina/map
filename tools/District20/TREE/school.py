"""SchoolCars September preview. Build a separate Q01M from immutable Q01 sources."""
import csv
import hashlib
import json
import math
from pathlib import Path
import sys

import numpy as np

ORIGIN = np.array([-1219., 35., -356.])
TARGET = 'Q01/q01_vegetation'
FILE = 'plants-school.bytes'
BARK = 'bark_trunk'
TWIG = 'foliage_school_wood'
# One-based lines in plants.csv, including the header. No spatial wildcard.
EAST = (46, 47, 49, 51, 53, 54, 55, 57, 58, 60, 64, 65, 66, 67, 68, 69, 70, 73, 74)
WEST = (21, 22, 23, 24, 25, 26, 28, 29, 30, 31, 32, 33, 38)
LINES = WEST + EAST
PINS = {
    'tools/Q01/plants.csv': 'bb298cb2e7ee8f4d5089f6c976c45b4e036242c5818df9803fa7d3f7774831f1',
    'docs/District15/plant-mask.csv': '66bbfc9a6fa2f851cba1f73b6e7bfd3d0a3079975280c9c39632606080e11f83',
    'Assets/StreamingAssets/quarters/q01_vegetation.bytes': 'b5ea636f6536c291261f0884c2c3dec88a9ba99c4e9ee2247c5e976233ade508',
    'Assets/StreamingAssets/Details/plants-strip.bytes': 'dd5eb6fe9a48eb5a7ff3a5e71baab5925e225781687eac1038265a5c3decf4c7',
    'Assets/StreamingAssets/Details/plants-gate.bytes': '2d4e511c676f06972931885bbf4a32fe97a84d715393816d057119a6c9667857',
}
UP = np.array([0., 1., 0.])


def require(ok, message):
    if not ok:
        raise ValueError(message)


def pinned(root):
    for name, expected in PINS.items():
        data = (root/name).read_bytes()
        if name.endswith('.csv'):
            data = data.replace(b'\r\n', b'\n')
        require(hashlib.sha256(data).hexdigest() == expected, 'Unexpected source ' + name)


def inventory(root, vertices, groups):
    """Identify original seven-sided stems and both center poles before taking a span."""
    from probe import load_part
    rows = (root/'tools/Q01/plants.csv').read_text().splitlines()
    masks = list(csv.DictReader((root/'docs/District15/plant-mask.csv').read_text().splitlines()))
    raw, g = load_part(root/'Assets/StreamingAssets/quarters/q01_vegetation.bytes')
    original = {k: raw[ix] for k, _, ix in g}
    live = {k: vertices[ix] for k, _, ix in groups}
    poles = {}
    for name, tris in original.items():
        if name.startswith('foliage_'):
            # Q01 emits a 42-face central hull, then two 30-face lobes.
            for start in range(0, len(tris), 102):
                center = tris[start+4, 1, [0, 2]]
                poles[name, start] = center
    for line in LINES:
        kind, *values = rows[line-1].split(',')
        x, z, y, size = map(float, values)
        base = np.array([x, y, z]) - ORIGIN
        spans = [(key, start) for (key, start), center in poles.items()
                 if np.max(abs(center-base[[0, 2]])) < .001]
        require(kind == 'tree' and len(spans) == 1, f'Cannot identify line {line}')
        key, start = spans[0]
        stem = 19*(line-2)  # all accepted school trees precede the first shrub
        expected = {(BARK, stem, stem+18), (key, start, start+101)}
        if line in EAST:
            recorded = {(m['material'], int(m['first']), int(m['last'])) for m in masks
                        if m['owner']=='T01' and int(m['line'])==line and m['kind']=='tree'}
            require(recorded == expected, f'Gate mask mismatch {line}')
        for k, first, last in expected:
            require(np.array_equal(original[k][first:last+1], live[k][first:last+1]),
                    f'Shifted strip range {line} {k}')
        bark = live[BARK][stem:stem+19, :, :3].astype(float)
        crown = live[key][start:start+102, :, :3].astype(float)
        axis = crown[4, 1, [0, 2]]
        feet = bark[:14:2, 0]
        require(np.max(abs(feet.mean(0)[[0, 2]]-axis)) < .00002 and
                abs(feet[0, 1]+.38-base[1]) < .001 and
                np.max(abs(np.linalg.norm(feet[:, [0, 2]]-axis, axis=1)-.07*size)) < .0001,
                f'Stem mismatch {line}')
        base[[0, 2]] = axis
        base[1] = feet[0, 1]+.38
        height = (bark[:, :, 1].max()-base[1])/.67
        require(abs(crown[4, 1, 1]-base[1]-1.08*height) < .0001, f'Height mismatch {line}')
        yield line, base, size, height, key, stem, start, bark


def direction(a):
    return np.array([math.cos(a), 0., math.sin(a)])


def unit(a):
    return a / np.linalg.norm(a)


def components(line, base, r, h, key, stem, start, bark):
    """Each component has one known interior point. Orient faces in native XYZ."""
    # Same axis, root depth, grade radius and stem height. The taper follows the collider.
    top = base + UP*(.67*h)
    trunk = bark.copy()
    high = trunk[:, :, 1] > base[1]
    trunk[high] = top + (trunk[high]-top)*[.49, 1., .49]
    flare = 1 + .51*.38/(.67*h)
    trunk[~high] = base + (trunk[~high]-base)*[flare, 1., flare]
    yield BARK, (top+base)/2, trunk, 0.

    # The non-solid secondary wood shares exact roots with the TVD1 leaf sprays.
    phase = (line*2.39996323 + r) % math.tau
    ends = []
    for i in range(3):
        a = phase + math.tau*i/3 + .16*math.sin(line+i)
        out = direction(a)
        rise = .46 + .071*i + .025*math.sin(line*3+i)
        tip = base + UP*(rise*h) + out*r*(.67+.06*math.cos(a))
        fork = base + UP*((rise-.19)*h)
        cross = unit(np.cross(UP, out))
        bend = unit(np.cross(tip-fork, cross))
        ring = [fork + .038*r*(cross*math.cos(t)+bend*math.sin(t))
                for t in (0, math.tau/3, -math.tau/3)]
        faces = [ring] + [[ring[j-1], ring[j], tip] for j in range(3)]
        yield TWIG, (fork*3+tip)/4, np.array(faces), 0.
        ends.append((tip, a, fork))

    # Nine closed pentagonal spurs preserve the parcel layer face count.
    # Embed their bases in the supporting fork to avoid detached tips.
    for i, (tip, azimuth, fork) in enumerate(ends):
        for j in range(3):
            angle = azimuth + (j-1)*1.09 + .17*math.sin(line+i*3+j)
            axis = direction(angle)
            root = tip + (.12+.18*j)*(fork-tip)
            end = root + axis*r*(.16+.05*math.sin(line+angle)) + UP*h*(.05+.021*j)
            u = unit(np.cross(UP, axis))
            v = unit(np.cross(end-root, u))
            center = root + .22*(end-root)
            radius = (.009+.001*j)*r
            ring = [center + radius*(u*math.cos(a) + v*math.sin(a))
                    for a in (k*math.tau/5 for k in range(5))]
            faces = [[ring[k-1], ring[k], pole] for pole in (root, end) for k in range(5)]
            yield TWIG, center, np.array(faces), 1.


def oriented(tri, center, smooth):
    xyz = tri.astype('<f4').astype(float)
    a, b, c = xyz.transpose(1, 0, 2)
    normal = np.cross(b-a, c-a)
    reverse = np.sum(normal*(a-center), axis=1) < 0
    xyz[reverse] = xyz[reverse][:, [0, 2, 1]]
    normal[reverse] *= -1
    length = np.linalg.norm(normal, axis=1, keepdims=True)
    require(np.min(length) > 1e-6, 'Collapsed face')
    normal = (normal/length)[:, None, :]
    ray = xyz-center
    blend = (1-smooth)*normal + smooth*ray/np.linalg.norm(ray, axis=2, keepdims=True)
    normals = blend/np.linalg.norm(blend, axis=2, keepdims=True)
    require(np.all((normals*normal).sum(2) > 0), 'Inward normal')
    return np.concatenate((xyz, normals), axis=2).astype('<f4')


def bake(root, output):
    pinned(root)
    from probe import load_part, write_part
    vertices, groups = load_part(root/'Assets/StreamingAssets/Details/plants-strip.bytes')
    rgb = {k: c for k, c, _ in groups}
    rgb[TWIG] = rgb[BARK]
    keep = {k: np.ones(len(idx), bool) for k, _, idx in groups}
    added = {k: [] for k in rgb}
    for record in inventory(root, vertices, groups):
        line, _, _, _, key, stem, start, _ = record
        for mat, first, count in [(key, start, 102), (BARK, stem, 19)]:
            selection = keep[mat][first:first+count]
            require(len(selection)==count and selection.all(), f'Overlapping range {line}')
            selection[:] = False
        for mat, center, faces, smooth in components(*record):
            added[mat].append(oriented(faces, center, smooth))
    # Keep original source IDs distinct even when two unrelated faces touch.
    retained = {k: ix[keep[k]] for k, _, ix in groups}
    used = np.unique(np.concatenate(list(retained.values())))
    remap = np.full(len(vertices), -1, dtype=int)
    remap[used] = np.arange(len(used))
    result, coords, offset = [], [vertices[used]], len(used)
    for k, color in rgb.items():
        parts = [remap[retained[k]]] if k in retained else []
        if added[k]:
            points = np.concatenate(added[k]).reshape(-1, 6)
            unique, ids = np.unique(points, axis=0, return_inverse=True)
            parts.append(ids.reshape(-1, 3)+offset)
            coords.append(unique)
            offset += len(unique)
        result.append((k, color, np.concatenate(parts)))
    require(sum(len(ix) for _, _, ix in result)==35732 and len(result[0][2])==4028,
            'Parcel triangle contract changed')
    require(offset <= len(vertices), 'Vertex budget exceeded')
    write_part(output, np.concatenate(coords), result)
    return dict(file=FILE, vertices=offset, triangles=35732, origin=ORIGIN.tolist(),
                target=TARGET, mode='school', solid=True)


def install(root, parts, out, metadata):
    """Add exactly one companion to the existing study index, with its own Unity GUID."""
    strip = [p for p in parts if p['target']==TARGET and p['mode']=='strip']
    require(len(strip)==1 and strip[0]['file']=='plants-strip.bytes' and strip[0]['solid']
            and strip[0]['origin']==ORIGIN.tolist() and strip[0]['triangles']==35732, 'Strip contract')
    require(not any(p['mode']=='school' or p['file']==FILE for p in parts), 'Duplicate preview')
    parts.append(bake(root, out/FILE))
    metadata(out/FILE)


if __name__ == '__main__':
    # Refresh only this preview from an existing Details bake.
    root = Path(__file__).resolve().parents[3]
    sys.path.insert(0, str(root/'tools/District15'))
    from common import metadata, save
    out = root/'Assets/StreamingAssets/Details'
    index = json.loads((out/'index.json').read_bytes())
    parts = index['parts']
    parts[:] = [p for p in parts if p['file']!=FILE]
    install(root, parts, out, metadata)
    save(out/'index.json', index)
