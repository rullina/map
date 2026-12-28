"""Plan clearance regression. Run python -B geometry_test.py BASE MODEL16_Q03."""
import json
from pathlib import Path
import sys

import numpy as np
import shapely as sh
import probe_test as p


def hull(tris):
    return sh.MultiPoint(np.unique(tris.reshape(-1, 3)[:, [0, 2]], axis=0)).convex_hull


def run(base, source):
    sys.path.insert(0, str(base/"tools/District15"))
    import geometry
    p.geometry = geometry
    q = base/"Assets/StreamingAssets/quarters"
    pair = q.parent/"Paired/Q03"
    item, = p.read(source/"placement.json")["objects"]
    pins = p.read(p.HERE/"probes.json")["source_pins"]["Q03"]
    assert p.sha(source/"placement.json") == pins["placement"]
    assert p.sha(q/"q03_ground.bytes") == pins["terrain"]
    cfg = p.read(q/"q03_override.json")
    origins = {m["cache"]: m["origin_world"] for m in cfg["modules"]}
    osm = {r["id"]: r["points"] for r in p.read(base/"tools/Q03/osm.json")["objects"]
           if "points" in r}
    result = {}
    solids = {}
    for key in ("glb", "collision"):
        assert p.sha(source/item[key]) == pins[key]
        parts = dict(p.triangles(source/item[key], item["world_xyz"]))
        envelope = hull(np.concatenate(list(parts.values())))
        if key == "collision":
            solids = {name: hull(t) for name, t in parts.items()}
        roads = {r["id"]: envelope.distance(sh.LineString(osm[r["id"]])) - r["width_m"]/2
                 for r in cfg["road_profiles"]}
        assert len(roads) == 11 and min(roads.values()) > (.649 if key == "glb" else 8.30)
        out = result[key] = {"axis_less_half_width_m": round(min(roads.values()), 6),
                             "nearest_way": min(roads, key=roads.get)}
        for path in [pair/"q03_houses.bytes", pair/"q03_estimates.bytes", q/"q03_details.bytes",
                     q/"q03_ground.bytes"]:
            gaps = {}
            for group, t in p.quarter(path, origins[path.name]):
                label = group.split("/")[-1]
                if path.stem == "q03_ground" and label not in (
                        "road_shoulder", "paving_asphalt", "gravel_road"):
                    continue
                if len(t):
                    # Project each triangle independently, including vertical edges.
                    shapes = sh.convex_hull(sh.multipoints(t[:, :, [0, 2]]))
                    gaps[label] = float(sh.distance(envelope, shapes).min())
                    if key == "glb" and label == "road_shoulder":
                        near = sh.union_all(shapes[sh.distance(envelope, shapes) < .01])
                        overlap = {}
                        for name, part in parts.items():
                            if hull(part).distance(near) < .01:
                                faces = sh.convex_hull(sh.multipoints(part[:, :, [0, 2]]))
                                overlap[name] = sh.union_all(faces).intersection(near).area
                        out["shoulder_contact_m2"] = overlap
                        assert sum(overlap.values()) < .001
            if path.stem == "q03_ground":
                assert "paving_asphalt" in gaps and "road_shoulder" in gaps
                out["surfaces_m"] = {k: round(v, 6) for k, v in gaps.items()}
                assert gaps["paving_asphalt"] > 0 and (key == "glb" or min(gaps.values()) > 0)
            else:
                assert min(gaps.values()) > 0
                out[path.stem+"_m"] = round(min(gaps.values()), 6)
    boxes = [(name, hull(t)) for site in p.read(pair/"sites.json")["sites"] if site["id"] != 274846233
             for name, t in p.prefab(base/"Assets/Q03Pairs/Resources"/(site["resource"]+".prefab"))]
    gap, solid, box = min((s.distance(b), name, tag) for name, s in solids.items() for tag, b in boxes)
    assert sum("274846296" in tag for tag, _ in boxes) == 24
    assert "274846296" in box and gap > .31, (gap, solid, box)
    result["nearest_box"] = [round(gap, 6), solid, box]
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    if not __debug__:
        sys.exit("Enable assertions")
    run(*map(Path, sys.argv[1:]))
