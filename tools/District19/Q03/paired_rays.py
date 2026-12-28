"""Read the four pinned, triangulated Blender FBX exports for matched legacy eye rays."""
import argparse
from pathlib import Path
import sys
import struct
import zlib

import numpy as np
from probe_test import HERE, Scene
from probe_test import read, sha, triangles
import shapely as sh


def nodes(buf, start):
    while start+13 <= len(buf):
        end, count, length, size = struct.unpack_from("<IIIB", buf, start)
        if not end:
            return
        key = buf[start+13:start+13+size].decode()
        offset = start+13+size
        assert offset+length <= end <= len(buf)
        yield key, buf[offset:offset+length], offset+length
        start = end


def array(blob):
    n, enc, length = struct.unpack_from("<III", blob, 1)
    assert enc in (0, 1) and len(blob) == length+13
    data = zlib.decompress(blob[13:]) if enc else blob[13:]
    assert blob[:1] in (b"d", b"i")
    result = np.frombuffer(data, "<f8" if blob[:1] == b"d" else "<i4")
    assert len(result) == n
    return result


def meshes(path):
    record = read(path.with_suffix(".json"))
    buf = path.read_bytes()
    assert buf.startswith(b"Kaydara FBX Binary") and struct.unpack_from("<I", buf, 23)[0] == 7400
    offset, = [i for k, _, i in nodes(buf, 27) if k == "Objects"]
    transform = np.array(record["blenderToWorld"])
    local, result = [], []
    for key, data, start in nodes(buf, offset):
        if key != "Geometry":
            continue
        name = data[14:].split(b"\0", 1)[0].decode()
        parts = {k: b for k, b, _ in nodes(buf, start)}
        # These exports store the baked local vertices as east, up, north.
        v = array(parts["Vertices"]).reshape(-1, 3)[:, [0, 2, 1]]
        local.append(v)
        f = array(parts["PolygonVertexIndex"]).reshape(-1, 3).copy()
        assert (f[:, :2] >= 0).all() and (f[:, 2] < 0).all()
        f[:, 2] = ~f[:, 2]
        assert f.max() < len(v)
        points = v@transform[:3, :3].T + transform[:3, 3]
        result.append((path.stem+"/"+name, points[f]))
    p = np.concatenate(local)
    np.testing.assert_allclose([p.min(0), p.max(0)], record["localBounds"], atol=2e-5)
    assert sum(len(t) for _, t in result) == record["triangles"]
    return result


def run(base, source):
    import probe_test
    sys.path.insert(0, str(base/"tools/District15"))
    import geometry
    probe_test.geometry = geometry
    plan = read(HERE/"probes.json")
    root = base/"Assets/Q03Pairs/Models"
    output = {}
    scenes = []
    for feature, counts in [(274846233, [163, 6]), (274846296, [43, 9])]:
        groups = []
        for suffix, count in zip(("reference2024", "garden2024"), counts):
            path = root/f"Q03-{feature}-{suffix}.fbx"
            data = meshes(path)
            assert len(data) == count
            groups.extend(data)
            output[path.name] = [sha(path), len(data), sum(len(t) for _, t in data)]
        scenes.append(Scene(groups))
    old, storage = scenes
    gates = [sh.MultiPoint(t.reshape(-1, 3)[:, [0, 2]]).convex_hull for name, t in
             triangles(source/(plan["id"]+".glb"), plan["parcel"]["world_xyz"])
             if name.startswith(("20 Gate", "21 Gate", "22 Gate"))]
    gate = sh.union_all(gates)
    gap, part = min((gate.distance(sh.MultiPoint(storage.t[storage.ids == i].reshape(-1, 3)[:, [0,2]]).convex_hull), k)
                    for i, k in enumerate(storage.names))
    assert gap > .13 and "shallow roof" in part, (gap, part)
    output["gate_to_storage_hulls_m"] = [round(gap, 6), part]
    for name, item in (plan["cameras"] | plan["rays"]).items():
        o = np.array(item.get("eye", item.get("origin")))
        d = np.array(item["direction"])
        a, b = old.cast(o, d), storage.cast(o, d)
        output[name] = [a, b]
        if name in plan["cameras"]:
            assert a and (not b or b[1] > item["center_hits"]["visual"][1]), (name, a, b)
    return output


if __name__ == "__main__":
    import json
    if not __debug__:
        sys.exit("Assertions required")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path)
    parser.add_argument("source", type=Path)
    parser.add_argument("--print-json", action="store_true")
    args = parser.parse_args()
    result = run(args.base, args.source)
    if args.print_json:
        print(json.dumps(result, indent=2))
    else:
        assert result == read(HERE/"paired_rays.json")
        print("PASS Q03 four FBXs, matched rays and gate-to-storage clearance")
