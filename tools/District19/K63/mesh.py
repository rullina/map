"""Read-only K63 checks. Use Python -B with assertions enabled."""
import hashlib
import importlib.util
import itertools
import json
import sys
from collections import defaultdict
from unittest.mock import patch

import numpy as np
import shapely as sh
from PIL import Image


def _shells(t):
    """Weld exact positions across UV seams. Test each closed connected component."""
    _, ids = np.unique(t.reshape(-1, 3), axis=0, return_inverse=True)
    f = ids.reshape(-1, 3)
    e = np.vstack((f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]))
    edges, count = np.unique(e, axis=0, return_counts=True)
    assert count.max() == 1 and np.array_equal(edges, np.unique(e[:, ::-1], axis=0))
    parent = np.arange(f.max()+1)
    def root(i):
        while parent[i] != i:
            i = parent[i]
        return i
    for i, j in edges[edges[:, 0] < edges[:, 1]]:
        parent[root(i)] = root(j)
    group = np.array([root(i) for i in f[:, 0]])
    a, b, c = t.transpose(1, 0, 2)
    signed = np.einsum("ij,ij->i", np.cross(b-a, c-a), a)/6
    volumes = np.bincount(group, weights=signed)[np.unique(group)]
    assert volumes.min() > 0
    return volumes.tolist()


def _overlaps(parts):
    # Upward triangles cover each closed projection. Test all tree foliage too.
    regions = {}
    tree = parts["T01"]
    for key, t in parts.items():
        if key != "T01":
            a, b, c = t.transpose(1, 0, 2)
            regions[key] = sh.union_all(sh.polygons(t[np.cross(b-a, c-a)[:, 1] > 0, :, ::2]))
    pairs = {i+"_"+j: a.intersection(b).area for (i, a), (j, b) in
             itertools.combinations(regions.items(), 2) if a.intersects(b)}
    gaps = {}
    tree_faces = sh.polygons(tree[:, :, ::2])
    for key, area in regions.items():
        sh.prepare(area)
        hit = sh.intersects(area, tree_faces)
        if hit.any():
            pairs[key+"_T01"] = area.intersection(sh.union_all(tree_faces[hit])).area
            gaps[key+"_T01"] = float(tree[hit, :, 1].min()-parts[key][:, :, 1].max())
            assert gaps[key+"_T01"] > 0
    return dict(projected_overlap_m2=pairs, tree_clearance_lower_bound_m=gaps)


def check(base, pack):
    """Bake both original files in memory through the selected repository importer."""
    if not __debug__:
        raise RuntimeError("K63 checks require assertions")
    root = base/"tools/District15"
    def load(name):
        spec = importlib.util.spec_from_file_location(name, root/(name+".py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod
    with patch.dict(sys.modules, common=load("common")):
        g = load("geometry")
    written = {}
    g.save = lambda path, data: written.update({path: hashlib.sha256(data).hexdigest()})
    g.sha = lambda path: written[path] if path in written else hashlib.sha256(path.read_bytes()).hexdigest()
    maps = json.loads((pack/"maps.json").read_bytes())
    obj, = json.loads((pack/"placement.json").read_bytes())["objects"]
    assert obj["yaw"] == 0 and obj["id"] == "K63-274846219"
    out = {"maps_sha256": g.sha(pack/"maps.json")}
    for slot, style, count in (("glb", "building", 138548), ("collision", "collision", 516)):
        path = pack/obj[slot]
        solid = slot == "collision"
        info = g.bake(path, path.stem, style)
        assert info["triangles"] == count and info["opposed"] == info["degenerate"] == 0
        model = g.GLB(path)
        stream = model.meshes(collision_only=solid)
        names, volumes, groups = set(), [], defaultdict(list)
        dot_min, uv_min = 1., float("inf")
        for k in model.j["scenes"][0]["nodes"]:
            node = model.j["nodes"][k]
            assert not node.get("children")
            name = node["name"].removeprefix("SOL ")
            key = name.split()[0]
            pieces = []
            for prim in model.j["meshes"][node["mesh"]]["primitives"]:
                mat, v, idx = next(stream)
                t = v["pos"][idx].astype(float)
                a, b, c = t.transpose(1, 0, 2)
                n = g.unit(np.cross(b-a, c-a))
                dot_min = min(dot_min, float(np.einsum("ij,ikj->ik", n, v["norm"][idx]).min()))
                if key == "Y01":
                    assert n[:, 1].min() > 0
                if not solid:
                    u, w, z = v["uv"][idx].astype(float).transpose(1, 0, 2)
                    d, e = w-u, z-u
                    uv_min = min(uv_min, float(abs(d[:, 0]*e[:, 1]-d[:, 1]*e[:, 0]).min()))
                    assert (v["color"] == 255).all() and not mat["cutoff"]
                    tag = mat["name"].removeprefix("K63 ")
                    assert mat["both"] == (key == "Y02" or "leaf sprays" in name)
                    assert abs(mat["rough"]-maps[tag]["roughness"]) < 1e-6
                    assert abs(mat["metallic"]-maps[tag]["metallic"]) < 1e-6
                    if tag not in names:
                        for role, suffix in (("albedo", "C"), ("normal", "N")):
                            png = pack/(tag+suffix+".png")
                            with Image.open(png) as image:
                                image.verify()
                            assert written[g.TARGET/"Textures"/mat[role]] == g.sha(png)
                        names.add(tag)
                pieces.append(t)
            t = np.vstack(pieces)
            if not key.startswith("Y"):
                groups[key].append(t)
                if "leaf sprays" not in name:
                    # Adjacent bays can share bottom edges. Each box has 12 faces.
                    for shell in t.reshape(-1, 12, 3, 3) if solid and key != "T01" else [t]:
                        volumes.extend(_shells(shell))
        assert next(stream, None) is None and dot_min > .97 and uv_min > 1e-12
        assert solid or (names == set(maps) and len(model.j["images"]) == 2*len(names))
        assert set(groups) == {"F1", "F2", "F3", "F4", "F5", "T01", "R01"}
        result = {k: info[k] for k in ("vertices", "triangles", "source", "sha256", "opposed", "degenerate")}
        result.update(style=style, min_normal_dot=dot_min, closed_shells=len(volumes),
                      min_signed_volume_m3=min(volumes), materials=len(info["materials"]),
                      matched_pngs=2*len(names), min_abs_uv_det=None if solid else uv_min,
                      **_overlaps({k: np.vstack(v) for k, v in groups.items()}))
        expected = {"F1_F2", "F1_F5", "F2_F3", "F3_F4"}
        assert set(result["projected_overlap_m2"]) == (expected if solid else expected | {"F3_T01"})
        assert len(volumes) == (41 if solid else 1805)
        out[slot] = result
    return out
