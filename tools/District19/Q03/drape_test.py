"""Compare exported drapes and ground-contact solids with the welded walk and visible Q03 triangles."""
import argparse
import sys
from pathlib import Path

import numpy as np
import shapely as sh
import probe_test as pt


def heights(triangles, points):
    """Barycentric sample. Reject gaps and inconsistent heights on shared edges."""
    floor = sh.polygons(triangles[:, :, [0, 2]])
    i, j = sh.STRtree(floor).query(sh.points(points[:, [0, 2]]), predicate="intersects")
    assert len(np.unique(i)) == len(points)
    a, b, c = triangles[j].transpose(1, 0, 2)
    normal = np.cross(b-a, c-a)
    assert np.all(abs(normal[:, 1]) > 1e-10)
    y = a[:, 1] - ((normal*(points[i]-a))[:, [0, 2]].sum(1)/normal[:, 1])
    result = np.zeros(len(points))
    result[i] = y
    assert np.max(abs(result[i]-y)) < .001
    return result


def run(base, source):
    sys.path.insert(0, str(base/"tools/District15"))
    import geometry
    pt.geometry = geometry
    quarters = base/"Assets/StreamingAssets/quarters"
    d = pt.read(quarters/"district.json")
    walk = np.array(d["walk_vertices"], "f4").astype(float) + d["origin_world"]
    floor = walk[np.array(d["walk_triangles"]).reshape(-1, 3)]
    metadata = pt.read(quarters/"q03_override.json")
    origin, = [p["origin_world"] for p in metadata["modules"] if p["cache"] == metadata["terrain"]]
    surface = list(pt.quarter(quarters/metadata["terrain"], origin))
    ground = np.concatenate([v for _, v in surface])
    row = pt.read(pt.HERE/"probes.json")["parcel"]
    offsets = {}
    for key in ["glb", "collision"]:
        for name, tri in pt.triangles(source/Path(row[key]["file"]).with_suffix(".glb"), row["world_xyz"]):
            if key == "glb" and not name.startswith("30 Soil"):
                continue
            if key == "collision" and any(s in name for s in ("loft", "Roof", "Lean-to", "Transom")):
                continue
            p = np.unique(tri.reshape(-1, 3), axis=0)
            if key == "collision":
                p = p[p[:, 1] < p[:, 1].min()+.0001]
            offsets[name] = p
    assert len(offsets) == 21
    points = np.concatenate(list(offsets.values()))
    visible = heights(ground, points)
    welded = heights(floor, points)
    delta = abs(visible-welded).max()
    assert delta < .001
    i = 0
    for name, p in offsets.items():
        h = p[:, 1]-visible[i:i+len(p)]
        i += len(p)
        if name.startswith("30 Soil"):
            lift = .016 if name.endswith("Gate approach") else .003
            assert abs(h.max()-lift) < .00005 and abs(h.min()-lift+.043) < .00005
            assert np.minimum(abs(h-lift), abs(h-lift+.043)).max() < .00005
        else:
            assert h.min() > -.181 and h.max() <= .060
        print(name, len(p), round(float(h.min()), 6), round(float(h.max()), 6))
    print("PASS", len(points), "points, max visible/walk difference (m)", round(float(delta), 7))


if __name__ == "__main__":
    if not __debug__:
        sys.exit("Assertions required")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path)
    parser.add_argument("source", type=Path)
    args = parser.parse_args()
    run(args.base, args.source)
