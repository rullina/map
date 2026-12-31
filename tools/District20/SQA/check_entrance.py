"""Check the exported Q01 school entrance against the District 20 baseline."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
from types import ModuleType

import numpy as np

HERE = Path(__file__).resolve()
QUARTERS = Path("Assets/StreamingAssets/quarters")
SCHOOL = "q01_g1_school1"
LEGACY = Path("tools/District19/School")
RUNTIME = Path("Assets/Scripts/Tavda")
ROUTE = "Path Gate Apron Tread1 Tread2 Tread3 Tread4 Landing Porch".split()
SOLID = {"school_door", "porch_concrete", "metal_fence_dark", "yellow_canopy"}
VISUAL = {"glass_s1", "trim_window_white", "sidewalk_grey", "print_school"}
TOLERANCE = .001
RADIUS = .36


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def source_span(source, start, end):
    start_at = source.index(start)
    return source[start_at:source.index(end, start_at + len(start))]


def physics_contract(root):
    loader = (root / RUNTIME / "TavdaQuarterMesh.cs").read_text(encoding="utf-8-sig")
    bootstrap = (root / RUNTIME / "TavdaWorldBootstrap.cs").read_text(encoding="utf-8-sig")
    spans = {
        "floor_reader": source_span(loader, "internal static void ReadFloor", "static bool Solid"),
        "solid_filter": source_span(loader, "static bool Solid", "// Only the private collider"),
        "collision_indices": source_span(loader, "static void SetCollision", "internal static GameObject InstantiatePart"),
        "part_placement": source_span(loader, "var go = new GameObject(name)", "owned.Add(mesh);"),
        "collision_indices_source": source_span(loader, "mesh.SetTriangles(data.indices[i]", "bool ground = name.EndsWith"),
        "collider_assignment": source_span(loader, "if (physical.Count > 0)", "return go;"),
        "bootstrap_origin": source_span(bootstrap, "static Vector3 Origin(Row item)", "foreach (string id in ids)"),
        "bootstrap_floor_and_shell": source_span(bootstrap, "var pos = Origin(item);", 'if (file == prefix + "optional.bytes"'),
    }
    return {name: digest("\n".join(line.strip() for line in source.splitlines()).encode()) for name, source in spans.items()}


def study_contract(root):
    study = (root / RUNTIME / "TavdaStudies.cs").read_text(encoding="utf-8-sig")
    spans = {
        "replacement_collider": source_span(study, "var child=TavdaQuarterMesh.InstantiatePart(data,original", "additions.Add((child,p.mode))"),
        "vehicle_mesh_loader": source_span(study, "MeshRenderer Attach(", "void Model("),
        "vehicle_collider_selection": source_span(study, "void Model(", "SourceTriangles+=s.mesh.triangles;"),
    }
    return {name: digest("\n".join(line.strip() for line in source.splitlines()).encode()) for name, source in spans.items()}


def load_helper(root, baseline):
    files = [
        (root / LEGACY / name).read_text(encoding="utf-8-sig").encode()
        for name in ("check_school.py", "TavdaSchoolProbe.cs")
    ]
    require(digest(files[1]) == baseline["district19_route_sha256"], "District 19 route changed. Review the pin.")
    profile = baseline["input_profiles"].get(digest(files[0]))
    require(profile is not None, "District 19 helper changed. Review the pin.")
    require(study_contract(root) == profile["study_sha256"], "Study collider source does not match the pinned helper.")
    helper = ModuleType("district19_school")
    exec(compile(files[0], str(root / LEGACY / "check_school.py"), "exec"), helper.__dict__)
    q01_solid = helper.solid
    q14_solids = {"paint_q14_" + suffix for suffix in ("Plinth", "Siding", "GateFrame", "Panel", "Paling", "Blue")}
    visual_only = {"q07_canopy", "q07_leaves", "q07_reed", "q07_moss", "q08_leaf", "q08_hedge", "q08_olive"}

    def solid(key):
        return key in q14_solids or (key not in visual_only and q01_solid(key))

    read_mesh = helper.q01

    def q01(path, part):
        names = set()
        for name, triangles in read_mesh(path, part):
            require(name not in names and np.isfinite(triangles).all(),
                    f"{path.name}: duplicate material or invalid coordinates in {name}")
            names.add(name)
            yield name, triangles

    helper.solid = solid
    helper.q01 = q01
    return helper, files[1].decode(), profile["split_vehicle_collision"]


def local_faces(triangles, center, tangent, out, across, along):
    delta = triangles[:, :, ::2] - center[::2]
    side, depth = delta @ tangent[::2], delta @ out[::2]
    keep = ((side.min(1) <= across) & (side.max(1) >= -across)
            & (depth.min(1) <= along[1]) & (depth.max(1) >= along[0]))
    return triangles[keep]


def geometry_pin(triangles):
    require(len(triangles) and np.isfinite(triangles).all(), "Missing or invalid protected geometry")
    # Sort faces and rotate each triangle cyclically. Preserve winding and duplicates.
    coords = np.rint(triangles * 100000).astype("<i8").tolist()
    rows = sorted(min(points[i:] + points[:i] for i in range(3)) for points in coords)
    return digest(np.array(rows, dtype="<i8").tobytes())


def measurements(helper, marks, faces, out, school):
    tangent = np.cross([0, 1, 0], out)
    gate = marks["Gate"][0].copy()
    gate[1] = 37.92
    fence = school["metal_fence_dark"]
    half_widths = [helper.ray(fence, gate, sign * tangent) for sign in (-1, 1)]
    require(max(abs(side - 2.15) for side in half_widths) <= TOLERANCE, "Gate width at Y 37.92 m")
    for name in ("EastPost", "WestPost", "PorchRail", "Door"):
        helper.face_check(school, name, faces[name][0], out)

    porch = school["porch_concrete"]
    door = school["school_door"]
    treads = marks["Tread1"][0]
    geometry = {
        "gate_posts_and_edges": local_faces(fence, gate, tangent, out, 2.5, (-.6, .6)),
        "porch_rails_and_posts": local_faces(fence, treads, tangent, out, 2.2, (-4, .5)),
        "door": door,
        "porch_and_steps": porch,
    }
    pins = {name: geometry_pin(triangles) for name, triangles in geometry.items()}
    return pins, half_widths


def check_walk(helper, marks, floors, school, obstacles, surfaces):
    bounds = {name: (tri, tri.min(1), tri.max(1)) for name, tri in obstacles.items()}
    for name in ROUTE:
        p, porch = marks[name]
        y = helper.below(floors[0], *p[::2])
        helper.support(school, p, porch, y)
        require(abs(helper.below(surfaces["sidewalk_grey"], *p[::2]) - y) <= TOLERANCE,
                f"{name}: sidewalk differs from walk floor")

    samples = 0
    for a_name, b_name in zip(ROUTE, ROUTE[1:]):
        a, _ = marks[a_name]
        b, on_porch = marks[b_name]
        delta = (b - a)[::2]
        length = np.linalg.norm(delta)
        normal = np.array([-delta[1], delta[0]]) / length
        axis = np.linspace(a[::2], b[::2], int(np.ceil(length / .04)) + 1)
        traces = np.concatenate([axis + normal * offset for offset in (0, -RADIUS, RADIUS)])
        floor, _ = helper.compare_floors(floors, traces)
        porch = helper.heights(school["porch_concrete"], traces)
        walk = np.maximum(floor, porch).reshape(3, -1)
        changes = np.abs(np.diff(walk, axis=1))
        leg = f"{a_name} -> {b_name}"
        if on_porch:
            require(changes.max() <= .131 and np.max(np.abs(walk - walk[0])) <= TOLERANCE,
                    f"{leg}: uneven or oversized step")
            require(walk.min() >= a[1] - TOLERANCE and walk.max() <= b[1] + TOLERANCE,
                    f"{leg}: unexpected support height")
        else:
            require(changes.max() <= .004 and not np.isfinite(porch).any(), f"{leg}: unexpected step")
            require(np.max(np.abs(walk - a[1])) <= TOLERANCE, f"{leg}: flat approach height changed")
        low, high = a.copy(), b.copy()
        low[1], high[1] = walk.min(), walk.max()
        helper.corridor(low, high, bounds, RADIUS)
        samples += len(traces)
    return samples


def check_vehicle_layout(objects, split_vehicle_collision):
    for entry in objects:
        if entry["owner"] != "V01":
            continue
        key = entry["key"]
        visual_file = entry["mesh"]["file"]
        if "collision" in entry:
            collision = entry["collision"]
            require(split_vehicle_collision and isinstance(collision, dict) and entry["solid"]
                    and entry["mode"] == "parking" and collision.get("file") == key + ".bytes"
                    and visual_file == key + "-visual.bytes", f"Invalid split vehicle collider: {key}")
        elif split_vehicle_collision:
            require(visual_file == key + ".bytes", f"Missing original vehicle collider: {key}")


def verify(root, baseline):
    # The School41 hooks run after physical indices have been collected.
    # Bind both new spans to the split-vehicle helper as a single version.
    # Keep legacy source pins and all measured geometry identical.
    if (root / RUNTIME / "SchoolLook.cs").is_file():
        current = baseline["school41"]
        profiles = dict(baseline["input_profiles"])
        profile = profiles[current["helper"]]
        profiles[current["helper"]] = {
            **profile, "study_sha256": {**profile["study_sha256"], **current["study"]},
        }
        baseline = {
            **baseline, "input_profiles": profiles,
            "physics_sha256": {**baseline["physics_sha256"], **current["physics"]},
        }
    helper, route, split_vehicle_collision = load_helper(root, baseline)
    runtime = physics_contract(root)
    # The render index width changed in #50. Pin the allocation and transform
    # together. The private collision mesh must still match the original contract.
    placement = runtime.pop("part_placement")
    require(placement in baseline["part_placement_sha256"].values()
            and runtime == baseline["physics_sha256"], "Runtime collider source changed. Review SQA assumptions.")
    require(all(helper.solid(key) for key in SOLID) and not any(helper.solid(key) for key in VISUAL),
            "Material and collision roles changed")

    index = json.loads((root / "Assets/StreamingAssets/Details/index.json").read_bytes())
    check_vehicle_layout(index["objects"], split_vehicle_collision)
    require(not any(part["target"] == f"Q01/{SCHOOL}" for part in index["parts"]),
            "A study replaces the school shell. Review support for that variant.")
    manifest = json.loads((root / QUARTERS / "q01_override.json").read_bytes())
    caches = [part["cache"] for part in manifest["modules"]]
    require(len(caches) == len(set(caches)) == 12, "Expected 12 distinct Q01 modules")
    required = {"ground", "floor_1", "floor_2", "vegetation", "optional", "g1_school1", "roads_seams_nw"}
    require({f"q01_{name}.bytes" for name in required} <= set(caches), "Missing required Q01 module")

    marks, faces, out = helper.read_route(route)
    floors, school, obstacles, surfaces = helper.load(root)
    require(SOLID <= school.keys(), "Missing a solid door, porch, fence or canopy material")
    pins, widths = measurements(helper, marks, faces, out, school)
    for name, actual in pins.items():
        require(actual == baseline["geometry_sha256"][name], f"Protected geometry changed: {name}")
    samples = check_walk(helper, marks, floors, school, obstacles, surfaces)
    print(f"Gate {sum(widths):.3f} m at Y 37.920 m. Door, steps, porch and local rails match.")
    print(f"Path to porch: {samples} support samples per floor. Clear XZ radius {RADIUS:.2f} m.")
    print("PASS offline school entrance")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, type=Path, help="Tavda Map checkout with exported caches")
    args = parser.parse_args()
    try:
        baseline = json.loads(HERE.with_name("baseline.json").read_bytes())
        verify(args.root, baseline)
    except (OSError, ValueError, IndexError, KeyError, TypeError, AttributeError) as error:
        print(f"FAIL school entrance: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
