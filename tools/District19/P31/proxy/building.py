"""Remove only OSM 274846129 from the pinned Q01 row (OpenStreetMap contributors, ODbL 1.0).

python -B building.py ROOT [--out NEW.bytes]
Use the residual in place of the original row for both rendering and collision.
Keep the original for rollback. Never feed a residual into another selector.
"""
import argparse
import hashlib
import io
import json
from contextlib import nullcontext
from pathlib import Path
from types import ModuleType

import numpy as np

ID = 274846129
QUARTERS = 'Assets/StreamingAssets/quarters/'
ROW = 'q01_g3_ne_row'
CACHE = QUARTERS + ROW + '.bytes'
MANIFEST = QUARTERS + 'q01_override.json'
PROBE = 'tools/District15/probe.py'
PINS = {
    CACHE: '858c566f60a209442d7d4a05871b8ac93dfaafe6a4fb93e768ef3d93bf8987c0',
    MANIFEST: 'a14722b5acf443df0b8a00ebd534e3036b33cce5905e39e8a20c6bb858257043',
    PROBE: 'b0d48902755a43a3456116b67059ae14d6941e9c46513f747f7e50502dc5b007',
    'Assets/Scripts/Tavda/TavdaQuarterMesh.cs': '994bc1fce024e541b3de3d9ba0c1038ea6147f878a45b131f6e152a379184243',
    'Assets/Scripts/Tavda/TavdaWorldBootstrap.cs': '32a0fd4edaa862de766ab5f8682693c8076a090e546e588087a4bc7046b64aa8',
    'tools/Q01/source.json': '85607879d3cbe5076e5e6f1eb9de1b1c9ccdd39a9611fb3a5825573057a75127',
    'tools/Q01/generate.py': 'f615d423a8b5896ad941ba26185dd8ef9e8124aca0b5a138eac31b4bf345f528',
    'tools/Q01/yards.py': '528af5b346303f9d025ed33325db38d8ef6d5beced27f0542b231bb415a6e8c9',
    'tools/Q01/yards.txt': 'b0201b0f96b0bd41d557c798003f83ab4e1c55599dcb5938d13c3a69c9f27dab',
    'tools/Q01/crossing.py': 'a4e3ea952cb7c467715b46fde9d436067d6ebd358091a8dc78ec05fad944138d',
    'tools/Q01/grid.json': '5bb7bdd0229250b727bd20ce48052022bccfd988527d0aef80bb3d2eac79d281',
    'tools/Q01/height_Q01.png': '4898743250db4d54e7cd313cd635129840c32f8b5ebb028d23d400d090ddc62a',
}
# Pinned TavdaQuarterMesh.Solid, restricted to the 19 materials in this row.
NON_SOLID = {'glass_s1', 'trim_window_white'}
RESIDUAL = '44656b64be26bfc1f7d54afee1b6cf300f1c94149f890a69c44fb0b93616636b'
NEIGHBORS = [274846130, 274846134, 274846169, 274846178, 274846184, 274846236, 274846285, 873129262]


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def checked(path, data):
    if not path.endswith(('.bytes', '.png')):
        data = data.replace(b'\r\n', b'\n')
    require(digest(data) == PINS[path], 'Changed input ' + path)
    return data


def module(path, data):
    m = ModuleType(path.stem)
    m.__file__ = str(path)
    exec(compile(data, str(path), 'exec'), vars(m))
    return m


def replay(root, data):
    # Run the hash-pinned generator only through the house loop. Preserve RNG calls.
    # Extend its existing yard capture to all row houses and skip all disk output.
    source = 'tools/Q01/generate.py'
    code = data[source].decode().split('# Keep mapped perimeters')[0]
    code = code.replace('O.mkdir(exist_ok=True)', '').replace('import yards,sys', '')
    code = code.replace('import crossing', '').replace('sys.modules[__name__]', '_module')
    code = code.replace('if any(owner==i for owner,*_ in yards.records):', 'if g==2:')
    m = ModuleType('trace_q01')
    m.__file__ = str(root / source)
    m._module = m
    for name in ('crossing', 'yards'):
        file = 'tools/Q01/' + name + '.py'
        setattr(m, name, module(root / file, data[file]))
    exec(compile(code, m.__file__, 'exec'), vars(m))
    require([r['owner'] for r in m.review] == [ID] + NEIGHBORS, 'Unexpected Q01 row ownership')
    return m.review


class Buffer(io.BytesIO):
    """In-memory path for District15 probe.load_part and write_part."""
    def read_bytes(self):
        return self.getvalue()

    def open(self, mode):
        require(mode == 'wb', mode)
        return nullcontext(self)


def trace(vertices, groups, records, origin):
    # P31 is the first house in the pinned row. Verify every face, including neighbors.
    require({k for k, _, _ in groups} == {k for r in records for k in r['mesh']}, 'Material mismatch')
    counts = {}
    for key, _, tri in groups:
        source = [t for r in records for t in r['mesh'].get(key, [])]
        xyz = np.round(np.asarray(source) - origin, 5)
        n = np.cross(xyz[:, 1] - xyz[:, 0], xyz[:, 2] - xyz[:, 0])
        length = np.linalg.norm(n, axis=1)
        require(np.all(length >= .000001), 'Baker would skip faces ' + key)
        normals = np.round(n / length[:, None], 6).astype('<f4')
        require(np.array_equal(vertices[tri, :3], xyz.astype('<f4')), 'Wrong winding or position ' + key)
        require((vertices[tri, 3:] == normals[:, None]).all(), 'Wrong normals ' + key)
        count = len(records[0]['mesh'].get(key, []))
        require(count < len(tri), 'Unexpected empty group ' + key)
        if count:
            counts[key] = count
    return counts


def select(root):
    root = Path(root).resolve()
    data = {p: checked(p, (root / p).read_bytes()) for p in PINS}
    manifest = json.loads(data[MANIFEST])
    require(manifest['house_ids'].count(ID) == 1, 'Expected one active P31 ID')
    spec, = [s for s in manifest['modules'] if s['cache'] == ROW + '.bytes']
    origin = spec['origin_world']
    probe = module(root / PROBE, data[PROBE])
    v, groups = probe.load_part(Buffer(data[CACHE]))
    require(len(v) == spec['vertices'] and sum(len(t) for _, _, t in groups) == spec['triangles'],
            'Q01 row differs from manifest')
    records = replay(root, data)
    counts = trace(v, groups, records, origin)
    retained, removed, visual, physical = [], [], {}, {}
    nv = nc = 0
    for k, rgb, tris in groups:
        n = counts.get(k, 0)
        retained.append((k, rgb, tris[n:]))
        if n:
            removed.append(tris[:n])
            visual[k] = [nv, nv+n]
            if k not in NON_SOLID:
                physical[k] = [nc, nc+n]
        nv += len(tris)
        if k not in NON_SOLID:
            nc += len(tris)
    rv = sum(counts.values())
    rc = sum(counts[k] for k in physical)
    require((nv, nc, rv, rc) == (1836, 792, 172, 88), 'Unexpected visual or collider counts')
    drop = np.unique(np.vstack(removed))
    keep = np.unique(np.vstack([t for _, _, t in retained]))
    require(len(keep) + len(drop) == len(v) and not np.intersect1d(keep, drop).size,
            'Shared or orphaned vertices')
    compact = v[keep]
    result = [(k, rgb, np.searchsorted(keep, t).astype('<i4')) for k, rgb, t in retained]
    out = Buffer()
    probe.write_part(out, compact, result)
    actual, decoded = probe.load_part(out)
    require(actual.tobytes() == compact.tobytes(), 'Round-trip vertex mismatch')
    for (k, rgb, old), (name, color, new) in zip(retained, decoded, strict=True):
        require((k, rgb) == (name, color) and v[old].tobytes() == actual[new].tobytes(),
                'Changed retained face ' + k)
    require(digest(out.getvalue()) == RESIDUAL, 'Unexpected residual Q01M digest')
    world = v[drop, :3] + origin
    report = dict(feature=ID, target='Q01/' + ROW, origin_world=origin, solid=True,
                  inputs=PINS, sha256_text='LF', sha256_binary='raw', preserved_ids=NEIGHBORS,
                  index_rule='Zero-based half-open triangle intervals. remove is material-local. '
                             'Flat intervals use original render and filtered collider order.',
                  remove={k: [[0, n]] for k, n in counts.items()},
                  flat_render=visual, flat_collision=physical, triangles_before=nv,
                  triangles_removed=rv, triangles_after=nv-rv,
                  collision_before=nc, collision_removed=rc, collision_after=nc-rc,
                  vertices_before=len(v), vertices_after=len(compact),
                  removed_world_bounds_m=[world.min(axis=0).tolist(), world.max(axis=0).tolist()],
                  residual_sha256=digest(out.getvalue()))
    return compact, result, report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--out', type=Path, help='New Q01M file outside the source checkout')
    args = parser.parse_args()
    vertices, parts, report = select(args.root)
    if args.out:
        require(args.out.suffix == '.bytes' and not args.out.resolve().is_relative_to(args.root.resolve()),
                'Use a new .bytes path outside the source checkout')
        output = Buffer()
        module(args.root / PROBE, checked(PROBE, (args.root / PROBE).read_bytes())).write_part(output, vertices, parts)
        require(digest(output.getvalue()) == report['residual_sha256'], 'Serialization changed')
        with args.out.open('xb') as file:
            file.write(output.getvalue())
    print(json.dumps(report, separators=(',', ':')))
