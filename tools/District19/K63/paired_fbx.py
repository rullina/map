"""Read the five pinned Q03 FBX 7400 files whose published bounds reach K63.
Report XZ intersections, not 3D contact. Pinned FBX coordinates are (u, height, v).
"""
import struct
import zlib
from check import Path, json, match, np, read, sh, sys


def triangles(path):
    raw = path.read_bytes()
    assert struct.unpack_from('<I',raw,23)[0] == 7400

    def children(start):
        while start+13 < len(raw):
            end, _, length, n = struct.unpack_from('<IIIB', raw, start)
            if not end:
                return
            j = start+13+n
            assert j+length <= end <= len(raw)
            yield raw[start+13:j], raw[j:j+length], j+length
            start = end

    def array(data, code):
        assert data[:1] == code
        count, compressed, size = struct.unpack_from('<III', data, 1)
        assert len(data) == size+13 and compressed in (0,1)
        buf = zlib.decompress(data[13:]) if compressed else data[13:]
        values = np.frombuffer(buf, '<'+code.decode())
        assert len(values) == count
        return values

    for key, _, root in children(27):
        if key != b'Objects':
            continue
        for kind, _, head in children(root):
            if kind == b'Model':
                for k, _, sub in children(head):
                    if k == b'Properties70':
                        assert not any(b'Lcl' in p for _,p,_ in children(sub))
            if kind == b'Geometry':
                parts = {k:v for k,v,_ in children(head) if k in (b'Vertices',b'PolygonVertexIndex')}
                points = array(parts[b'Vertices'], b'd').reshape(-1,3)
                ids = array(parts[b'PolygonVertexIndex'], b'i').reshape(-1,3)
                assert np.all((ids < 0)==[False,False,True])
                yield points[np.where(ids<0,~ids,ids)]


def compare(base, pack, report):
    pins = read(report)
    md = base/'Assets/Q03Pairs/Models'
    sys.path.insert(0,str(base/'tools/District15'))
    from geometry import GLB
    obj, = read(pack/'placement.json')['objects']

    def load(key):
        f = pack/obj[key]
        match(f,pins['mesh'][key]['source'])
        return [v['pos'][i]+obj['world_xyz'] for _,v,i in GLB(f).meshes(collision_only=True)]

    def projected(t):
        p = sh.polygons(t[:,:,::2])
        return p[sh.area(p)>0]

    vis = load('glb')
    yard = sh.union_all(projected(vis[0]))
    sh.prepare(yard)
    rest = projected(np.vstack(vis[1:]))
    full = yard.union(sh.union_all(rest[~sh.covers(yard,rest)]))
    solid = sh.union_all(projected(np.vstack(load('collision'))))
    output = {}
    for name, digest in pins['paired']['sha256'].items():
        match(md/name, digest)
        if not name.endswith('.fbx'):
            continue
        src = read((md/name).with_suffix('.json'))
        tr = np.array(src['blenderToWorld'])[[0,2]]
        faces = np.vstack(list(triangles(md/name)))[:,:,::2]@tr[:,:2].T + tr[:,3]
        polys = sh.polygons(faces)
        assert np.allclose(sh.total_bounds(polys),src['boundsXZ'],atol=.00002,rtol=0)
        assert len(faces)==src['triangles']
        result = dict(triangles=len(faces))
        for tag, shape in [('Y01',yard),('visible',full),('solid',solid)]:
            sh.prepare(shape)
            hit = sh.intersects(shape,polys)
            row = dict(touched=int(hit.sum()),gap_m=0.0 if hit.any() else float(sh.distance(shape,polys).min()))
            if src['way']!=274846219:
                assert not hit.any()
            elif src['phase']=='garden2024':
                row['overlap_m2'] = shape.intersection(sh.union_all(polys[hit])).area
            result[tag] = row
        output[name] = result
    assert len(output)==5
    return output


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    print(json.dumps(compare(*map(Path,sys.argv[1:])),sort_keys=True,separators=(',',':')))