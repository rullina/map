"""Q03 source replay. Run with Python -B probe_test.py BASE MODEL16_Q03."""
import argparse
from functools import lru_cache
import hashlib
import itertools
import json
import math
from pathlib import Path
import re
import struct
import sys

import numpy as np
import shapely as sh

KEY = "Q03-274846233"
HERE = Path(__file__).resolve().parent


def read(p):
    return json.loads(p.read_bytes())


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def vec(v):
    return np.round(v, 7).tolist()


def prefab(path):
    """Bake enabled non-trigger Unity boxes in hierarchy order, including root yaw."""
    docs = {i: (k, body) for k, i, body in re.findall(
        r"^--- !u!(\d+) &(\d+)\n(.*?)(?=^---|\Z)", path.read_text("utf-8"), re.M | re.S)}

    def ref(b, k):
        return re.search("m_" + k + r": \{fileID: (\d+)", b)[1]

    def field(b, k):
        s = re.search("m_" + k + r": \{(.*?)\}", b)[1]
        return [float(t.split(":")[1]) for t in s.split(",")]

    transforms = {ref(b, "GameObject"): i for i, (k, b) in docs.items() if k == "4"}

    @lru_cache(None)
    def matrix(i):
        if i == "0":
            return np.eye(4)
        b = docs[i][1]
        assert "m_IsActive: 1" in docs[ref(b, "GameObject")][1]
        m = geometry.pose(dict(rotation=field(b, "LocalRotation"), translation=field(b, "LocalPosition"),
                               scale=field(b, "LocalScale")))
        return matrix(ref(b, "Father")) @ m

    signs = np.array(list(itertools.product([-0.5, 0.5], repeat=3)))
    faces = [[a, a ^ u, a ^ u ^ v, a ^ v] for u, v in [(1, 2), (1, 4), (2, 4)] for a in [0, 7]]
    tris = np.asarray(faces)[:, [[0, 1, 2], [2, 3, 0]]].reshape(-1, 3)
    for i, (kind, b) in docs.items():
        if kind != "65":
            continue
        assert "m_Enabled: 1" in b and "m_IsTrigger: 0" in b
        m = matrix(transforms[ref(b, "GameObject")])
        corners = signs * field(b, "Size") + field(b, "Center")
        yield path.stem + "/" + i, (corners @ m[:3, :3].T + m[:3, 3])[tris]


def quarter(path, origin):
    data = path.read_bytes()
    magic, version, count, groups = struct.unpack_from("<4siii", data)
    assert (magic, version) == (b"Q01M", 1)
    p = np.frombuffer(data, "<f4", count*6, 16).reshape(-1, 6)[:, :3] + origin
    off = 16 + 24*count
    for _ in range(groups):
        n = data[off]
        name = data[off+1:off+1+n].decode()
        off += n+4
        size, = struct.unpack_from("<i", data, off)
        f = np.frombuffer(data, "<i4", size, off+4).reshape(-1, 3)
        off += 4+size*4
        yield path.stem + "/" + name, p[f]
    assert off == len(data)


def triangles(path, xyz):
    g = geometry.GLB(path)
    for node in g.j["nodes"]:
        assert np.allclose(geometry.pose(node), np.eye(4)) and not node.get("children")
        parts = g.j["meshes"][node["mesh"]]["primitives"]
        yield node["name"], np.concatenate([
            g.array(p["attributes"]["POSITION"])[g.array(p["indices"]).reshape(-1, 3)] + xyz for p in parts])


def bake(source, item):
    """Run the baseline TVD1 writer in memory. Never invoke common.save on disk."""
    hashes = {}
    geometry.save = lambda p, b: hashes.__setitem__(p, hashlib.sha256(b).hexdigest())
    geometry.sha = lambda p: hashes[p] if p in hashes else sha(p)
    out = {k: item[k] for k in ("id", "address", "epoch", "world_xyz", "front_eye", "target")}
    out.update(cell="Q03", replaces=274846233, verticalFov=38.948)
    for key, suffix, style in [("glb", "", "building"), ("collision", "-solid", "collision")]:
        obj = geometry.bake(source/item[key], KEY+suffix, style)
        assert not obj["opposed"] and not obj["degenerate"]
        out[key] = obj
    assert len(hashes) == 46 and len(out["collision"]["materials"]) == 1
    return out


class Scene:
    def __init__(self, items):
        names, groups = zip(*items)
        self.names = names
        self.ids = np.repeat(np.arange(len(groups)), [len(g) for g in groups])
        self.t = np.concatenate(groups)
        self.low = self.t.min(axis=1)
        self.high = self.t.max(axis=1)

    def cast(self, o, d, limit=60., cull=False, skip=None):
        # Finite segment broad phase, then Moller-Trumbore on world triangles.
        end = o+d*limit
        ix = np.flatnonzero(((self.low <= np.maximum(o, end)+1e-8) &
                             (self.high >= np.minimum(o, end)-1e-8)).all(1))
        if skip is not None:
            ix = ix[self.ids[ix] != self.names.index(skip)]
        a, b, c = self.t[ix].transpose(1, 0, 2)
        e, f = b-a, c-a
        p = np.cross(d, f)
        det = (p*e).sum(1)
        ok = (det if cull else abs(det)) > 1e-10
        inv = 1/np.where(ok, det, 1.)
        s = o-a
        q = np.cross(s, e)
        u, v, t = (s*p).sum(1)*inv, (q*d).sum(1)*inv, (f*q).sum(1)*inv
        valid = ok & (u >= -1e-8) & (v >= -1e-8) & (u+v <= 1+1e-8) & (t > 1e-6) & (t <= limit)
        if not valid.any():
            return None
        j = np.argmin(np.where(valid, t, np.inf))
        return [self.names[self.ids[ix[j]]], round(float(t[j]), 6)]


def replay(base, source):
    item, = read(source/"placement.json")["objects"]
    assert item["id"] == KEY and item["yaw"] == 0 and item["epoch"] == "2024-09"
    xyz = np.array(item["world_xyz"])
    stream = base/"Assets/StreamingAssets"
    quarters = stream/"quarters"
    paired = stream/"Paired/Q03"
    sites = read(paired/"sites.json")["sites"]
    terrain = quarters/"q03_ground.bytes"
    pins = {k: sha(source/item[k]) for k in ["glb", "collision", "blend"]}
    pins.update(placement=sha(source/"placement.json"), terrain=sha(terrain),
                geometry_only=True, verticalFov=38.948)
    assert pins["placement"] in (source/"READY.txt").read_text("utf-8-sig")
    district = read(quarters/"district.json")
    walk = np.array(district["walk_vertices"], "f4").astype(float) + district["origin_world"]
    floor = walk[np.asarray(district["walk_triangles"]).reshape(-1, 3)]
    ground = Scene([("district", floor)])
    origins = {m["cache"]: m["origin_world"] for m in read(quarters/"q03_override.json")["modules"]}
    surface = Scene(quarter(terrain, origins[terrain.name]))
    retained = [(name, tri) for folder, file in [(paired, "q03_houses.bytes"),
                (paired, "q03_estimates.bytes"), (quarters, "q03_details.bytes")]
                for name, tri in quarter(folder/file, origins[file])]
    boxes, old = [], []
    for site in sites:
        path = base/"Assets/Q03Pairs/Resources"/(site["resource"]+".prefab")
        (old if site["id"] == 274846233 else boxes).extend(prefab(path))
    assert len(old) == 47 and sum("274846296" in k for k, _ in boxes) == 24
    visual = Scene(triangles(source/item["glb"], xyz))
    solids = list(triangles(source/item["collision"], xyz))
    solid = Scene(solids)
    context = Scene(boxes+retained)
    original = Scene(old)
    previous = Scene((name, t) for file in ("q03_houses.bytes", "q03_estimates.bytes", "q03_details.bytes")
                     for name, t in quarter(quarters/file, origins[file]))
    scenes = dict(visual=visual, solid=solid, context=context, legacy=original, previous=previous,
                  surface=surface, floor=ground)
    report = dict(id=KEY, epoch=item["epoch"], world_xyz=vec(xyz), source_pins={"Q03": pins},
                  district_sha256=sha(quarters/"district.json"), parcel=bake(source, item),
                  neighbor_boxes=len(boxes), cameras={}, rays={}, route=[])
    report["modes"] = {"J_previous": ["previous", "surface", "floor"],
                       "J_studied": ["legacy", "context", "surface", "floor"],
                       "J_studied_inspection": ["visual", "solid", "context", "surface", "floor"]}
    down = np.array([0., -1., 0.])

    def ground_at(p):
        o = np.array([p[0], 80., p[2]])
        a, b = ground.cast(o, down), surface.cast(o, down)
        assert a and b and abs(a[1]-b[1]) < .001, (p, a, b)
        return 80.-a[1], b[0], round(a[1]-b[1], 6)

    def hits(o, d):
        return {k: scene.cast(o, d, cull=k == "visual") for k, scene in scenes.items()}

    def hull(t):
        return sh.MultiPoint(t.reshape(-1, 3)[:, [0, 2]]).convex_hull

    # Full-height projections conservatively bound capsule clearance, including overhangs.
    obstacles = [hull(t) for k, t in solids+boxes]
    legacy = [hull(t) for k, t in old]
    extra = np.concatenate([t for k, t in retained])
    local = extra[:, :, [0, 2]]-xyz[[0, 2]]
    mask = ((local.min(1) < 50) & (local.max(1) > -50)).all(1)
    obstacles += [hull(t) for t in extra[mask]]
    for name, cam in read(source/"views/poses.json").items():
        if name == "before":
            continue
        eye, target = map(np.array, (cam["eye"], cam["target"]))
        delta = target-eye
        d = delta/np.linalg.norm(delta)
        floor_y, label, error = ground_at(eye)
        standing = name not in ("rear", "overhead")
        record = {k: cam[k] for k in ("eye", "target", "dimensions", "vertical_fov", "heading_cw_north",
                                     "pitch", "sun_ray_blender")}
        if cam["vertical_fov"]:
            yaw = math.degrees(math.atan2(d[0], -d[2])) % 360
            assert abs(yaw-cam["heading_cw_north"]) < .0002
            assert abs(math.degrees(math.asin(d[1]))-cam["pitch"]) < .0002
            record.update(unity_yaw=round((180-yaw) % 360, 5), unity_pitch=-cam["pitch"])
        else:
            record["ortho_width_m"] = cam["ortho_width_m"]
        record.update(standing=standing, walk_y=round(floor_y, 6), material=label,
                      surface_minus_walk_m=error, direction=vec(d), center_hits=hits(eye, d))
        if standing:
            assert abs(eye[1]-floor_y-1.72) < .001, (name, eye[1]-floor_y)
            hit = record["center_hits"]
            assert hit["visual"] and hit["solid"]
            assert not hit["context"] or hit["context"][1] > max(hit["solid"][1], hit["visual"][1])
            point = sh.Point(eye[[0, 2]])
            gap, prior = (float(sh.distance(point, g).min()) for g in (obstacles, legacy))
            record.update(min_plan_m=round(gap, 5), legacy_site_m=round(prior, 5))
            assert min(gap, prior) > .42, (name, gap, prior)
        report["cameras"][name] = record

    angle = math.radians(17.91)
    c, s = math.cos(angle), math.sin(angle)
    axes = np.array([[c, 0, s], [s, 0, -c], [0., 1., 0.]])
    for name, u, v, h, direction in [
            ("Main walls", 1.5, -7, 1.72, [0,1,0]), ("Side", 5, -1.36, 1.32, [-1,0,0]),
            ("Kirova pickets", 2, -12, .64, [0,1,0]), ("East pickets", 9, -4, .81, [-1,0,0]),
            ("Proletarskaya sheet", 11, 8, 1.2, [-1,0,0]), ("Drive west", -10.45, -12, 1.23, [0,1,0]),
            ("Wicket", -8.18, -12, 1.23, [0,1,0]), ("Transom", -8.18, -12, 2.59, [0,1,0]),
            ("Storage", -10.45, -1, 1.5, [-1,0,0])]:
        o, d = xyz+[u,v,h]@axes, direction@axes
        hit = hits(o, d)
        report["rays"][name] = dict(origin=vec(o), direction=vec(d), hits=hit)
        if name == "Storage":
            assert hit["context"] and "274846296" in hit["context"][0], hit
        else:
            assert hit["solid"][0].endswith("Main walls" if name == "Side" else name), hit
            assert not hit["context"] or hit["context"][1] > hit["solid"][1]
    wicket = report["rays"]["Wicket"]["hits"]["solid"][0]
    for h in [.15, .89, 1.72, 2.26]:
        for u in np.linspace(-8.71, -7.66, 15):
            o = xyz+[u,-6.2,h]@axes
            assert solid.cast(o, axes[1], 3)[0] == wicket
            assert not solid.cast(o, axes[1], 3, skip=wicket)
    for v in np.linspace(-16.4, -5.4, 23):
        p = xyz+[-9.45,v,0]@axes
        y, label, error = ground_at(p)
        p[1] = y+1.72
        report["route"].append([vec(p), label, error])
    line = sh.LineString([(p[0], p[2]) for p, _, _ in report["route"]])
    report["route_min_plan_m"] = round(float(sh.distance(line, obstacles).min()), 5)
    assert report["route_min_plan_m"] > .42
    assert report["rays"]["Storage"]["hits"]["legacy"][1] < report["rays"]["Storage"]["hits"]["context"][1]
    assert report["cameras"]["front"]["center_hits"]["previous"]
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path)
    parser.add_argument("source", type=Path)
    parser.add_argument("--print-json", action="store_true", help="Print computed observations for review")
    args = parser.parse_args()
    if not __debug__:
        sys.exit("Assertions required")
    sys.path.insert(0, str(args.base/"tools/District15"))
    import geometry
    actual = replay(args.base, args.source)
    if args.print_json:
        print(json.dumps(actual, indent=2))
    else:
        expected = read(HERE/"probes.json")
        for k in actual.keys() | expected.keys():
            assert actual.get(k) == expected.get(k), f"Review changed {k} with --print-json"
        print("PASS Q03 TVD1, 9 cameras, paired/neighbor rays, 60 wicket samples, walk and gate approach")
