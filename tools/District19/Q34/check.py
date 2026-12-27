"""Q34 desktop replay. Pass Base, Model16/Q34, local asset and a scratch folder."""
import hashlib
import json
import struct
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image

ORIGIN = np.array([-363.86025, 26.0852, -347.55325])
S, C = np.sin(np.radians(17.8)), np.cos(np.radians(17.8))
FRAME = np.array([[S, 0, -C], [-C, 0, -S], [0, 1, 0]])
DROP = '19 | Provisional service drop'
POLE = '18 | Timber utility pole'


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def local(points):
    return (points-ORIGIN) @ FRAME.T + [0, 7.34, 0]


def world(uvh):
    return (np.array(uvh)-[0, 7.34, 0]) @ FRAME + ORIGIN


def limits(points):
    p = points.reshape(-1, 3)
    return [p.min(0).tolist(), p.max(0).tolist()]


def nodes(glb, solid):
    j = glb.j
    batches = iter(glb.meshes(collision_only=solid))
    result = {}
    for i in j['scenes'][j.get('scene', 0)]['nodes']:
        n = j['nodes'][i]
        assert not n.get('children') and n['name'] not in result
        parts = j['meshes'][n['mesh']]['primitives']
        result[n['name']] = [next(batches) for _ in parts]
    assert next(batches, None) is None and len(result) == len(j['nodes'])
    return result


def audit(path, solid, source):
    import geometry as geo
    row = geo.bake(path, path.stem, 'collision' if solid else 'building')
    assert not row['opposed'] and not row['degenerate']
    baked = geo.TARGET / row['file']
    raw = baked.read_bytes()
    magic, nv, ni, nm = struct.unpack_from('<4sIII', raw)
    assert (magic, nv, ni, nm) == (b'TVD1', row['vertices'], 3*row['triangles'], 1 if solid else 26)
    assert sha(baked) == row['sha256'] and row['source'] == sha(path)
    v = np.frombuffer(raw, geo.LAYOUT, nv, 16)
    idx = np.frombuffer(raw, '<u4', offset=16+36*nv).reshape(-1, 3)
    assert idx.size == ni == sum(m['indices'] for m in row['materials']) and idx.max() < nv
    assert np.isfinite(v['pos']).all() and np.isfinite(v['uv']).all()
    faces = v['pos'][idx].astype(float)
    import check_parcels
    check_parcels.DETAILS = geo.TARGET
    assert np.array_equal(check_parcels.payload(row, ORIGIN), faces+ORIGIN)
    cross = np.cross(faces[:, 1]-faces[:, 0], faces[:, 2]-faces[:, 0])
    norms = v['norm'].astype(float)
    assert np.max(abs(np.linalg.norm(norms, axis=1)-1)) < 1e-5
    cosine = np.einsum('ij,ikj->ik', geo.unit(cross), norms[idx])
    assert cosine.min() > .9999
    maps = {}
    if not solid:
        u, b, c = v['uv'][idx].astype(float).transpose(1, 0, 2)
        e, f = b-u, c-u
        assert np.all(e[:, 0]*f[:, 1]-e[:, 1]*f[:, 0] > 1e-12)
        assert (v['color'] == 255).all()
        specs = read(source/'maps/spec.json')
        for mat in row['materials']:
            name = mat['name'].removeprefix('34 ')
            _, rough, metallic, _, res = specs[name]
            assert not any(mat[k] for k in ('both', 'cutoff', 'leaf'))
            assert max(abs(rough-mat['rough']), abs(metallic-mat['metallic'])) < 1e-6
            for slot, role in [('albedo','color'), ('normal','normal')]:
                img = geo.TARGET/'Textures'/mat[slot]
                key = name+'_'+role+'.png'
                maps[key] = sha(img)
                assert maps[key] == sha(source/'maps'/key) and img.name == maps[key][:24]+'.bytes'
                with Image.open(img) as pic:
                    assert pic.size == (res, res) and pic.format == 'PNG'
                    pic.verify()
        assert len(maps) == 52
    parts = nodes(geo.GLB(path), solid)
    xyz, volumes, shared = {}, {}, {}
    offset, by_material = 0, {}
    for key, entries in parts.items():
        chunks = []
        for mat, vertices, indices in entries:
            assert np.array_equal(v[offset:offset+len(vertices)], vertices)
            by_material.setdefault(mat['name'], []).append(indices.astype(int)+offset)
            chunks.append(vertices['pos'][indices].astype(float))
            offset += len(vertices)
        t = np.concatenate(chunks)
        volumes[key] = float(np.einsum('ij,ij->', t[:, 0], np.cross(t[:, 1], t[:, 2]))/6)
        assert volumes[key] > 0
        # Balance oriented edges across UV and material splits within this node.
        _, ids = np.unique(t.reshape(-1, 3), axis=0, return_inverse=True)
        ids = ids.reshape(-1, 3).astype(np.int64)
        edges = ids*(ids.max()+1)+np.roll(ids, 1, 1)
        reverse = np.roll(ids, 1, 1)*(ids.max()+1)+ids
        assert np.array_equal(np.sort(edges.ravel()), np.sort(reverse.ravel()))
        count = int((np.unique(edges, return_counts=True)[1] > 1).sum())
        if count:
            shared[key] = count//2
        xyz[key] = t+ORIGIN
    assert offset == nv and np.array_equal(idx, np.concatenate([np.concatenate(p) for p in by_material.values()]))
    bounds = limits(faces+ORIGIN)
    assert np.all(np.array(bounds[0])[::2] >= [-469, -506]) and np.all(np.array(bounds[1])[::2] < [-169, -206])
    assert not shared
    return xyz, dict(nodes=len(parts), vertices=nv, triangles=ni//3, batches=nm, sha256=row['sha256'],
                     world_bounds=bounds, normal_cos_min=float(cosine.min()), min_node_signed_m3=min(volumes.values()),
                     balanced_multi_pairs=shared, maps=len(maps),
                     map_set_sha256=hashlib.sha256(json.dumps(maps, sort_keys=True).encode()).hexdigest() if maps else None)


def hits(tris, start, delta):
    a, b, c = tris.transpose(1, 0, 2)
    e, f, t = b-a, c-a, start-a
    p, q = np.cross(delta, f), np.cross(t, e)
    dot = lambda x, y: np.sum(x*y, axis=1)
    det = dot(e, p)
    det[det < 1e-12] = np.nan
    u, v, d = dot(t, p)/det, dot(q, delta)/det, dot(q, f)/det
    return d[(u >= 0) & (v >= 0) & (u+v <= 1) & (d >= 0) & (d <= 1)]


def separation(first, second):
    """Unsigned triangle distance. A vertex pair bounds the AABB search from above."""
    lo = first.min(1)[:, None]-second.max(1)
    hi = second.min(1)-first.max(1)[:, None]
    lower = np.linalg.norm(np.maximum(0, np.maximum(lo, hi)), axis=2)
    i, j = np.unravel_index(lower.argmin(), lower.shape)
    upper = np.linalg.norm(first[i, 0]-second[j, 0])
    ii, jj = np.where(lower <= upper+1e-9)
    best = float('inf')
    dot = lambda x, y: np.sum(x*y, axis=1)

    def consider(delta, valid):
        nonlocal best
        best = min(best, float(np.min(np.linalg.norm(delta[valid], axis=1), initial=np.inf)))

    for x, y in [(first[ii], second[jj]), (second[jj], first[ii])]:
        n = np.cross(y[:, 1]-y[:, 0], y[:, 2]-y[:, 0])
        n /= np.linalg.norm(n, axis=1)[:, None]

        def inside(p):
            return np.all([dot(np.cross(y[:, k]-y[:, k-1], p-y[:, k-1]), n) >= -1e-12
                           for k in range(3)], axis=0)

        for k in range(3):
            p = x[:, k]
            d = x[:, k-1]-p
            z = dot(n, p-y[:, 0])
            offset = n*z[:, None]
            consider(offset, inside(p-offset))
            den = dot(n, d)
            t = np.divide(-z, den, where=abs(den)>1e-14, out=np.full_like(z, -1))
            if np.any((t >= 0) & (t <= 1) & inside(p+d*t[:, None])):
                return 0.
            for l in range(3):
                e, w = y[:, l-1]-y[:, l], p-y[:, l]
                a, b, c = dot(d,d), dot(d,e), dot(e,e)
                f, g = dot(d,w), dot(e,w)
                consider(w-e*np.clip(g/c, 0, 1)[:, None], slice(None))
                det = a*c-b*b
                den = np.where(det > 1e-24, det, 1)
                t, u = (b*g-c*f)/den, (a*g-b*f)/den
                consider(w+d*t[:, None]-e*u[:, None],
                         (det > 1e-24) & (t >= 0) & (t <= 1) & (u >= 0) & (u <= 1))
    return best


def wire_check(visual):
    t = visual[DROP]
    u, _, h = local(t).mean(1).T
    s = np.clip((11.91-u)/6.28, 0, 1)
    upper = h > 6.227612*(1-s)+3.25*s-1.472*s*(1-s)+.0925
    assert upper.sum() == len(t)//2 == 220
    gaps = {name: separation(t[mask], visual[POLE]) for name, mask in [('lower', ~upper), ('upper', upper)]}
    return gaps, t[~upper]


def rays(visual, solid):
    probes = {}
    for key, start, end in [
        ('front', [0,-4,2.35], [0,1,2.35]), ('rear', [0,16,1.5], [0,13,1.5]),
        ('north', [7,3,1.3], [4,3,1.3]), ('south', [-7,3,1.3], [-4,3,1.3]),
        ('hip', [.22,3,9], [.22,3,2]), ('privacy', [-8,-1,.9], [-8,1,.9]),
        ('pickets', [-2.4,-4,.72], [-2.4,-1,.72]), ('mail', [6.15,-1,.78], [6.15,1,.78]),
        ('wicket', [6.69,-4,.72], [6.69,1,.72]), ('header', [6.682,-1,1.922], [6.682,1,1.922]),
        ('gate_A', [8.22,-4,.72], [8.22,1,.72]), ('gate_B', [9.52,-4,.72], [9.52,1,.72]),
        ('pole', [11.81,-4,1], [11.81,-1,1]), ('canopy_post', [8,6.51,1], [6,6.51,1])]:
        a, b = world(start), world(end)
        ray = probes[key] = dict(start=a.tolist(), end=b.tolist())
        for layer, data in [('visual', visual), ('solid', solid)]:
            candidates = []
            for name, tris in data.items():
                if np.any((tris.max((0, 1)) < np.minimum(a,b)) | (tris.min((0, 1)) > np.maximum(a,b))):
                    continue
                d = hits(tris, a, b-a)
                if len(d):
                    candidates.append((d.min(), name))
            assert candidates, (key, layer)
            alpha, node = min(candidates)
            ray[layer] = dict(node=node, m=float(alpha*np.linalg.norm(b-a)), hit=(a+alpha*(b-a)).tolist())
    assert [r['solid']['node'][4:] for r in probes.values()] == [
        'Main shell','Rear','Main shell','Main shell','Hip','Privacy','Pickets','Mailbox',
        'Wicket','Gate posts','Double gate 1','Double gate 2','Pole','Porch supports']
    assert [r['visual']['node'][:2] for r in probes.values()] == '02 10 03 03 05 12 11 13 14 13 15 15 18 09'.split()
    return probes

def apertures(solid, walk):
    result = {}
    frame = local(np.concatenate([solid['COL Gate posts'], solid['COL Mailbox']]))
    for name, u, v, expected in [('wicket', 6.682, -.349, .967), ('drive', 8.6, -.258, 3.169)]:
        # Fixed uprights only. Horizontal slice through their vertical edges at local h=.75 m.
        sides = frame[(frame[:, :, 2].min(1) < .75) & (frame[:, :, 2].max(1) > .75)]
        x = sides[:, :, 0].ravel()
        low, high = x[x < u].max(), x[x > u].min()
        assert abs(high-low-expected) < 1e-5
        foot = world([u, v, 0])
        import ground
        foot[1] = ground.height(walk, foot[::2])[0]
        hit = hits(solid['COL Gate posts'], foot, np.array([0, 3, 0]))
        assert len(hit) and 3*hit.min() > 1.8
        result[name] = dict(clear_width_m=high-low, uprights_u=[low,high], foot=foot.tolist(),
                            headroom_at_probe_m=3*hit.min())
    return result


def compare_pickets(original, solid):
    import geometry as geo
    parts = nodes(geo.GLB(original), True)
    before = {n: np.concatenate([v['pos'][i] for _, v, i in p])+ORIGIN for n, p in parts.items()}
    key = 'COL Pickets'
    assert before.keys() == solid.keys() and [n for n in before if not np.array_equal(before[n],solid[n])] == [key]
    old = before[key]
    cap = abs(local(old)[:, :, 0]-2.665).max(1) < 1e-5
    assert cap.sum() == 4
    diff = np.linalg.norm(old[~cap]-solid[key],axis=2).max()
    assert diff < 2e-8
    test = []
    for u in [2.664, 2.665, 2.666]:
        a, b = world([u,-2.4,.6]), world([u,-1.9,.6])
        distances = [hits(t, a, b-a).min()*np.linalg.norm(b-a) for t in (old,solid[key])]
        assert abs(distances[0]-distances[1]) < 1e-7
        test.append(dict(start=a.tolist(),end=b.tolist(),before_after_m=distances))
    return dict(removed_internal_faces=int(cap.sum()), max_exterior_delta_m=diff, across_joint=test)



def inventory(stream, bounds):
    tile = read(stream/'quarters/q34_override.json')
    assert not tile['house_ids'] and [m['cache'] for m in tile['modules']] == [tile['terrain']]
    manifests = {k: stream/'Details'/k for k in ['index.json','parcels.json','fire59.json']}
    assert all(b'336079959' not in p.read_bytes() for p in manifests.values())
    details = read(manifests['index.json'])
    assert all(not p['target'].startswith('Q34/') for p in details['parts'])
    # Use yaw-independent XZ bounding circles for every separately placed detail and parcel.
    rows = [(a['origin'], a['mesh']) for a in details['objects']]
    for a in read(manifests['parcels.json'])['objects']+[read(manifests['fire59.json'])]:
        rows.extend((a['world_xyz'], a[role]) for role in ['glb','collision'])
    def radius(box):
        return np.linalg.norm(np.max(np.abs(box), axis=0)[::2])
    gap = min(np.linalg.norm((np.array(o)-ORIGIN)[::2])-radius([m['low'], m['high']])
              for o, m in rows)-radius(np.asarray(bounds)-ORIGIN)
    assert gap > 0
    return dict(previous_Q34_modules=[tile['terrain']], replace=[], other_shapes=len(rows),
                min_circle_gap_m=gap, sha256={k: sha(p) for k,p in manifests.items()})


def run(base, source, asset, scratch):
    import ground
    sys.path.insert(0, str(base/'tools/District15'))
    import geometry as geo
    stream = base/'Assets/StreamingAssets'
    item, = read(asset/'placement.json')['objects']
    orig, = read(source/'placement.json')['objects']
    assert item == orig and sha(asset/'placement.json') == sha(source/'placement.json')
    assert item['id'] == 'Q34-336079959' and item['epoch'] == '2014-09' and not item['replace']
    assert item['world_xyz'] == ORIGIN.tolist() and item['yaw'] == 0 and item['status'] == 'review'
    survey = read(source/'survey.json')
    assert survey['osm_way'] == item['feature']
    np.testing.assert_allclose(np.mean(survey['osm_xz'], axis=0), ORIGIN[::2], atol=1e-10, rtol=0)
    sys.path.insert(1, str(base/'tools/District16'))
    import check_parcels
    above = check_parcels.eye_height(read(stream/'quarters/district.json'), item['front_eye'])
    assert abs(above-1.72) < .001
    geo.TARGET = scratch
    visual, vr = audit(asset/item['glb'], False, source)
    solid, sr = audit(asset/item['collision'], True, source)
    assert (vr['nodes'], vr['triangles'], sr['nodes'], sr['triangles']) == (46, 139272, 15, 348)
    before = nodes(geo.GLB(source/orig['glb']), False)
    old = {n: np.concatenate([v['pos'][i] for _, v, i in parts])+ORIGIN for n, parts in before.items()}
    assert old.keys() == visual.keys() and [n for n in old if not np.array_equal(old[n], visual[n])] == [DROP]
    pre, a = wire_check(old)
    post, b = wire_check(visual)
    assert np.array_equal(a,b) and pre['lower'] == 0 and .08732 < pre['upper'] < .08734
    assert max(post.values()) == 0
    edges = {}
    for n, t in {**visual, **solid}.items():
        if n.startswith(('02 | Provisional','09 |','10 |','11 |','12 |','19 |','22 |',
                         'COL Rear','COL Privacy','COL Pickets','COL Porch')):
            edges[n] = dict(uvh=limits(local(t)), xyz=limits(t))
    pickets = compare_pickets(source/orig['collision'], solid)
    openings = apertures(solid, ground.nearby(ground.surfaces(stream/'quarters')[1]))
    probes = rays(visual, solid)
    measurements = ground.measure(base, source, visual, solid)
    pins = {k: sha(asset/item[k]) for k in ('glb','blend','collision')}
    pins.update(placement=sha(asset/'placement.json'), terrain=measurements['sha256']['q34_ground.bytes'],
                geometry_only=True, leaf_masks=[])
    poses = read(source/'poses.json')
    hashes = {k: sha(source/k) for k in ['survey.json','build.py','maps/spec.json','provenance.md','evidence.md',
                                         orig['glb'], orig['blend'], orig['collision']]+[k+'.jpg' for k in poses]}
    hashes.update({k:sha(base/'tools/District15'/k) for k in ('geometry.py','common.py')})
    hashes['check_parcels.py'] = sha(base/'tools/District16/check_parcels.py')
    hashes.update({k:sha(asset/k) for k in ('before.png','after.png','rebuild.py')})
    return dict(base='308c627be6149702612258d82ec5e3fb83acad2b', parcel_eye_m=above, pickets=pickets, openings=openings, id=item['id'], epoch=item['epoch'], world_xyz=item['world_xyz'], target=item['target'],
                yaw=0, scale=1, pins=pins, inputs=hashes, visual=vr, solid=sr, edges=edges,
                service_drop=dict(before_gap_m=pre,after_gap_m=post,unchanged_nodes=45,lower_unchanged=True),
                inventory=inventory(stream, vr['world_bounds']), probes=probes, ground=measurements)


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run with assertions enabled')
    base, source, asset, work = map(lambda x: Path(x).resolve(), sys.argv[1:])
    assert not work.is_relative_to(base) and not work.is_relative_to(source)
    with TemporaryDirectory(dir=work) as folder:
        result = run(base, source, asset, Path(folder))
    print(json.dumps(result, sort_keys=True, separators=(',', ':'), allow_nan=False))
