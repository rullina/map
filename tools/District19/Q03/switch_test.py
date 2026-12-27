"""Read-only Q03 preflight. Run with Python 3.10+ and arguments BASE MODEL16_Q03.

Check the 308c627 baseline and simulate an opt-in inspection against actual Unity
prefab component IDs. This neither executes C# nor validates a cooked collider.
"""
import argparse
from collections import Counter
from hashlib import sha256
import json
import math
from pathlib import Path
import re
import struct


TARGET, ADJOINING = 274846233, 274846296
KEY = f"Q03-{TARGET}"
OLD = (KEY + "-reference2024", KEY + "-garden2024")
NEW = KEY + "-Model16"
PREVIOUS, STUDIED = "Q03 previous", "Q03 studied"
PREFABS = {
    TARGET: ("4eec7a8a8c7aeaa47af5090551084772",
             "d121a84e3e9ad7b6014b85f5f42a7246d8ecb60221701fad954777c64420e393"),
    ADJOINING: ("34a16c817e80cd3499ded099a6fc08bd",
                "d774c2212909c3f0eb1cb82d27ac88525c7f768bfafc2cb11fe37b63b0cac160"),
}
CACHES = {
    "Paired/Q03/q03_estimates.bytes": "4fc32b8078551db17109653e6e4d87cf8791b652827604e996f8a116a6ffd931",
    "Paired/Q03/q03_houses.bytes": "7367fb9d3df3e65bf1cebff5d81a5b94cae176ea9b374c86383c410cde014ffb",
    "quarters/q03_details.bytes": "eddfe0c508d57b82356eb415a725442b87998373502a3bf53b59889429deba6c",
    "quarters/q03_estimates.bytes": "bab5409babe7a1d1b80771da67c0e13543f5384ab971618a4102dd0795b65bc7",
    "quarters/q03_ground.bytes": "132d5c4498ab2c7a27b3d4b3d640d2db295025729985c3d9438c4cb17d715da9",
    "quarters/q03_houses.bytes": "17ca13b7f3ad4bf57e7db0c5b330be38e757385d9fe41ee6b506d1a6dd5ad6ec",
}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def read(path):
    return json.loads(path.read_bytes())


def scripts(folder):
    # Static contract checks bind the simulation to the baseline J path.
    for name, fragments in {
        "TavdaWorldBootstrap": [
            "if(Input.GetKeyDown(KeyCode.J))ShowNeighborhoods(!NeighborhoodDetail);",
            "NeighborhoodDetail=enabled;foreach(varareainNeighborhoods)area.Show(enabled);Physics.SyncTransforms();",
            "area!=null&&area.Replaces(file)?area.Original.transform:",
        ],
        "TavdaNeighborhood": [
            "Instantiate(source,Current.transform,false);", "Sites.Add(s.id,go);",
            "(detailed?Original:Current).SetActive(false);(detailed?Current:Original).SetActive(true);",
            "go.activeInHierarchy!=detailed", "finally{Show(active);Physics.SyncTransforms();}",
        ],
        "TavdaStudies": ["if(collisionOnly){part.AddComponent<MeshCollider>().sharedMesh=mesh;returnnull;}"],
    }.items():
        source = (folder / (name + ".cs")).read_text("utf-8-sig")
        code = re.sub(r"\s+", "", re.sub(r"//[^\n]*|/\*.*?\*/", "", source, flags=re.S))
        for fragment in fragments:
            require(fragment in code, f"{name} changed. Recheck the switch contract for {fragment}")


def candidate(source, site):
    placement = (source / "placement.json").read_bytes()
    require(sha256(placement).hexdigest() ==
            "aae13a2387c1f5a9ef7e429ac9f892232362b2bba09003603eafaf60b58c87f8", "Placement drift")
    doc = json.loads(placement)
    item, = doc["objects"]
    require((doc["cell"], item["id"], item["replace"], item["epoch"], item["yaw"], item["world_xyz"]) ==
            ("Q03", KEY, [str(TARGET)], "2024-09", 0, site["position"]), "Wrong replacement or transform")
    require(site["yaw"] == 162.09, "Original yaw changed")
    for field, pin, count in (
        ("glb", "ceb01471220e46a8662860118ee5ebb850d53205439dfed49eddfd243d127682", 115172),
        ("collision", "6f35c8fcd7dc4cdb50f5ae4e716c07b81806b3c2e0385e03bac49535ae47325f", 248),
    ):
        data = (source / item[field]).read_bytes()
        require(sha256(data).hexdigest() == pin, field + " changed")
        size, = struct.unpack_from("<I", data, 12)
        glb = json.loads(data[20:20 + size])
        indices = sum(glb["accessors"][p["indices"]]["count"]
                      for m in glb["meshes"] for p in m["primitives"])
        require(indices == count * 3, "Triangle count changed for " + field)
    return item


def prefab(folder, site):
    """Resolve component -> GameObject -> Transform -> direct site child."""
    ident = site["id"]
    path = folder / (site["resource"] + ".prefab")
    guid, pin = PREFABS[ident]
    require("guid: " + guid in path.with_suffix(".prefab.meta").read_text("utf-8"), str(path))
    text = path.read_text("utf-8")  # Normalize checkout line endings for YAML only.
    require(sha256(text.encode()).hexdigest() == pin, "Prefab drift " + str(path))
    docs = {key: (int(kind), body) for kind, key, body in
            re.findall(r"^--- !u!(\d+) &(\d+)\n(.*?)(?=^---|\Z)", text, re.M | re.S)}

    def ref(body, name):
        return re.search(name + r": \{fileID: (\d+)\}", body)[1]

    def name(t):
        return re.search(r"  m_Name: (.*)", docs[owner[t]][1])[1]

    def vector(body, field):
        line = re.search(field + r": \{(.*?)\}", body)[1]
        return [float(piece.split(":")[1]) for piece in line.split(",")]

    father = {k: ref(d, "m_Father") for k, (kind, d) in docs.items() if kind == 4}
    owner = {k: ref(docs[k][1], "m_GameObject") for k in father}
    transform = {g: t for t, g in owner.items()}
    root, = [k for k, p in father.items() if p == "0"]
    pose = docs[root][1]
    x, y, z, w = vector(pose, "m_LocalRotation")
    require(x == z == 0 and abs(2 * math.degrees(math.atan2(y, w)) - site["yaw"]) < .1
            and math.dist(vector(pose, "m_LocalPosition"), site["position"]) <= .001
            and vector(pose, "m_LocalScale") == [1, 1, 1], "Site transform " + name(root))
    require(name(root) == f"Q03-{ident}" and site["resource"] == "Q03/" + name(root), "Wrong prefab")
    children = {name(t): t for t, p in father.items() if p == root}
    require(set(children) == {name(root) + suffix for suffix in ("-reference2024", "-garden2024")},
            "Branch mismatch " + name(root))
    groups = {child: set() for child in children}
    for k, (kind, body) in docs.items():
        if kind == 1:
            require("m_IsActive: 1" in body, "Inactive object " + k)
            continue
        if kind in (4, 33):
            continue
        require(kind in (23, 65) and "m_Enabled: 1" in body, "Unexpected component " + k)
        if kind == 65:
            require("m_IsTrigger: 0" in body and min(vector(body, "m_Size")) > 0, "Invalid box " + k)
        t = transform[ref(body, "m_GameObject")]
        require(t != root, "Unmanaged root component " + k)
        while father[t] != root:
            t = father[t]
        groups[name(t)].add((kind, k))
    return groups


def exercise(groups, item):
    """Component-ID oracle for an inactive, preloaded review child and two older branches."""
    neighbor = set(groups) - set(OLD)
    groups = {**groups, NEW: {(23, item["glb"]), (64, item["collision"])}}
    counts = {}
    for branch, entries in groups.items():
        c = Counter(kind for kind, key in entries)
        counts[branch] = [c[23], c[65], c[64]]
    require([counts[k] for k in (*OLD, *sorted(neighbor), NEW)] ==
            [[163, 47, 0], [6, 0, 0], [9, 6, 0], [43, 18, 0], [1, 0, 1]], "Component inventory")

    def show(detailed):
        active[PREVIOUS if detailed else STUDIED] = False
        active[STUDIED if detailed else PREVIOUS] = True

    def check(detailed, selected):
        require(active[STUDIED] == detailed and active[PREVIOUS] != detailed, "J branch")
        require(active[KEY] and active[NEW] == selected, "Lost registration or replacement")
        expected = neighbor | ({NEW} if selected else set(OLD))
        visible = {(branch, entry) for branch in groups if active[branch] and active[STUDIED]
                   for entry in instances[branch]}
        require(visible == {(b, e) for b in expected if detailed for e in groups[b]}, "Active components")
        require(all(active[b] == (b in expected) for b in groups), "Hidden state")

    def restore(saved):
        active[NEW] = False
        active.update(saved)

    def inspect(fail_at=None):
        require(active[STUDIED] and not active[NEW], "Require detailed mode and a single selection")
        saved = {b: active[b] for b in OLD}
        try:
            for b in OLD:
                active[b] = False
                if b == fail_at:
                    raise RuntimeError("Injected interruption")
            active[NEW] = True
            if fail_at == NEW:
                raise RuntimeError("Injected interruption")
            return saved
        except Exception:
            restore(saved)
            raise

    def reject(action):
        try:
            action()
        except ValueError:
            return
        raise ValueError("Bad state passed")

    instances = {b: set(entries) for b, entries in groups.items()}
    active = {b: b != NEW for b in groups}
    active[KEY] = True
    show(True)
    initial = active.copy()
    check(True, False)
    show(False)
    check(False, False)
    reject(inspect)
    show(True)
    for fail in (*OLD, NEW):
        try:
            inspect(fail)
        except RuntimeError:
            pass
        require(active == initial, "Interrupted rollback")
    for detailed in (True, False):
        saved = inspect()
        check(True, True)
        reject(inspect)
        for b in (*OLD, KEY, NEW, *sorted(neighbor)):
            active[b] = not active[b]
            reject(lambda: check(True, True))
            active[b] = not active[b]
        for entry in groups[OLD[0]]:
            if entry[0] == 65:
                instances[NEW].add(entry)
                reject(lambda: check(True, True))
                instances[NEW].remove(entry)
        for state in (False, True, detailed):
            show(state)
            check(state, True)
        restore(saved)
        check(detailed, False)
        show(True)
        check(True, False)
        require(active == initial and instances == groups, "Rollback drift")
    return counts


def run(base, source):
    assets = base / "Assets"
    scripts(assets / "Scripts/Tavda")
    stream = assets / "StreamingAssets"
    for path, pin in CACHES.items():
        require(sha256((stream / path).read_bytes()).hexdigest() == pin, "Cache drift " + path)
    manifest = read(stream / "quarters/q03_override.json")
    ids = list(map(int, manifest["house_ids"]))
    paired = stream / "Paired/Q03"
    index = read(paired / "sites.json")
    sites = {s["id"]: s for s in index["sites"]}
    require(index["cell"] == manifest["quarter_id"] == "Q03" and len(sites) == len(index["sites"]) == 36
            and len(index["held"]) == 17 and len(set(ids)) == len(ids) == 53
            and set(ids) == set(sites) | set(index["held"]), "Coverage or duplicate site")
    require([part["cache"] for part in read(paired / "parts.json")["parts"]] ==
            ["q03_houses.bytes", "q03_estimates.bytes"], "Unexpected J replacements")
    item = candidate(source, sites[TARGET])
    groups = {}
    for ident in PREFABS:
        groups.update(prefab(assets / "Q03Pairs/Resources", sites[ident]))
    counts = exercise(groups, item)
    print(json.dumps({"result": "PASS", "scope": "baseline static checks and proposed switch simulation",
                      "columns": ["MeshRenderer", "BoxCollider", "MeshCollider"], "branches": counts,
                      "legacy_boxes_tested_for_leaks": 47, "interrupted_switches": 3,
                      "rollback_with_J_detailed": [True, False], "unity_run": False}, sort_keys=True))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path, metavar="BASE")
    parser.add_argument("source", type=Path, metavar="MODEL16_Q03")
    args = parser.parse_args()
    run(args.base, args.source)
