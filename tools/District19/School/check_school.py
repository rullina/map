"""Read the school probe's C# coordinates against the exported Q01M and TVD1 geometry."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct

import numpy as np
import shapely as sh


def check(condition, message):
    if not condition:
        raise ValueError(message)


def q01(path, part):
    data = path.read_bytes()
    magic, version, n, count = struct.unpack_from("<4siii", data)
    check((magic, version, n) == (b"Q01M", 1, part["vertices"]), path)
    origin = part.get("origin_world", part.get("origin"))
    vertices = np.frombuffer(data, "<f4", n * 6, 16).reshape(n, 6)[:, :3]
    xyz = vertices.astype(float) + np.array(origin, "f")
    cursor = 16 + n * 24
    size = 0
    for _ in range(count):
        # BinaryWriter.Write(string) uses a 7-bit byte count.
        length = shift = 0
        while True:
            b = data[cursor]
            cursor += 1
            length |= (b & 127) << shift
            if b < 128:
                break
            shift += 7
            check(shift < 35, path)
        name = data[cursor:cursor + length].decode()
        cursor += length + 3
        m, = struct.unpack_from("<i", data, cursor)
        ids = np.frombuffer(data, "<u4", m, cursor + 4)
        check(m > 0 and m % 3 == 0 and ids.max() < n, path)
        yield name, xyz[ids.reshape(-1, 3)]
        size += m // 3
        cursor += 4 + 4 * m
    check(cursor == len(data) and size == part["triangles"], path)


def car(details, entry):
    mesh = entry.get("collision", entry["mesh"])
    data = (details / mesh["file"]).read_bytes()
    magic, n, m, k = struct.unpack_from("<4siii", data)
    check((magic, n, m, k) == (b"TVD1", mesh["vertices"], mesh["triangles"] * 3,
                               len(mesh["materials"])) and len(data) == 16 + n * 36 + m * 4, entry["key"])
    vertices = np.frombuffer(data, "<f4", n * 9, 16).reshape(n, 9)[:, :3]
    yaw = np.deg2rad(entry["yaw"])
    c, s = np.cos(yaw), np.sin(yaw)
    xyz = vertices @ [[c, 0, -s], [0, 1, 0], [s, 0, c]] + np.array(entry["origin"], "f")
    return xyz[np.frombuffer(data, "<u4", m, 16 + 36 * n).reshape(-1, 3)]


def solid(key):
    # Q01 branches of TavdaQuarterMesh.Solid.
    return not (key.startswith(("yard_", "print_", "bloom_", "foliage_", "bush_", "paint_", "trim_window"))
                or key in {"terrain_grass", "stadium_grass", "stadium_track_clay", "paving_asphalt",
                           "sidewalk_grey", "gravel_road", "sand_road", "unpaved_estimate", "road_shoulder",
                           "court_net", "road_worn", "glass_s1"})


def load(root):
    assets = root / "Assets/StreamingAssets"
    quarter, details = assets / "quarters", assets / "Details"
    manifest = json.loads((quarter / "q01_override.json").read_bytes())
    district = json.loads((quarter / "district.json").read_bytes())
    index = json.loads((details / "index.json").read_bytes())
    origin = next(p["origin_world"] for p in manifest["modules"] if p["cache"] == "q01_ground.bytes")
    check(origin == district["origin_world"], "district floor transform")
    floors = []
    for item in (manifest, district):
        v = np.array(item["walk_vertices"], "f").astype(float) + np.array(origin, "f")
        floors.append(v[np.array(item["walk_triangles"]).reshape(-1, 3)])
    obstacles, school, surfaces = {}, {}, {}
    for p in manifest["modules"]:
        key = Path(p["cache"]).stem
        if key in ("q01_floor_1", "q01_floor_2"):
            continue
        for mat, tri in q01(quarter / p["cache"], p):
            if key == "q01_ground" or not solid(mat):
                if mat in ("sand_road", "unpaved_estimate", "gravel_road", "sidewalk_grey", "paving_asphalt"):
                    surfaces.setdefault(mat, []).append(tri)
                continue
            if key == "q01_g1_school1":
                school[mat] = tri
                if mat == "porch_concrete":
                    continue  # checked separately as support
            obstacles[key + "/" + mat] = tri
    # Test the union across study frames. A valid corridor must clear each variant.
    for p in index["parts"]:
        if p["target"].startswith("Q01/") and p["solid"]:
            for mat, tri in q01(details / p["file"], p):
                if solid(mat):
                    obstacles[p["file"] + "/" + mat] = tri
    for obj in index["objects"]:
        if obj["owner"] == "V01" and obj["solid"]:
            obstacles[obj["key"]] = car(details, obj)
    return floors, school, obstacles, {k: np.concatenate(t) for k, t in surfaces.items()}


def ray(tri, start, direction):
    """Nearest front face, unit ray."""
    a, b, c = tri.transpose(1, 0, 2)
    e, f = b - a, c - a
    h = np.cross(direction, f)
    det = (e * h).sum(1)
    valid = det > 1e-10
    det = np.where(valid, det, 1)
    r = start - a
    q = np.cross(r, e)
    u, v = (r * h).sum(1) / det, (q @ direction) / det
    t = (f * q).sum(1) / det
    return np.min(t[valid & (u >= -1e-7) & (v >= -1e-7) & (u + v <= 1.0000001) & (t >= 0)], initial=np.inf)


def below(tri, x, z, y=50):
    return y - ray(tri, [x, y, z], [0, -1, 0])


def corridor(a, b, obstacles, radius):
    """Conservative vertical slab and continuous XZ distance to projected triangle edges."""
    line = sh.LineString([a[::2], b[::2]])
    low, high = np.minimum(a, b) - [radius, .08, radius], np.maximum(a, b) + [radius, 1.88, radius]
    for name, (tri, lo, hi) in obstacles.items():
        keep = ((hi >= low) & (lo <= high)).all(axis=1)
        if not keep.any():
            continue
        xz = tri[keep, :, ::2]
        # Convex hull also handles vertical faces collapsed to a point or line.
        distances = sh.distance(line, sh.convex_hull(sh.multipoints(xz)))
        check(distances.min() > radius, f"{name} within {distances.min():.4f} m of {a} -> {b}")


def heights(tri, xz):
    """Top Y under each sample, rejecting backfaces and missing coverage."""
    plan = tri[:, :, ::2]
    keep = ((plan.max(1) >= xz.min(0) - .001) & (plan.min(1) <= xz.max(0) + .001)).all(1)
    y = np.full(len(xz), -np.inf)
    for a, b, c in tri[keep]:
        nx, ny, nz = np.cross(b - a, c - a)
        if ny <= 1e-8:
            continue
        inside = np.ones(len(xz), bool)
        for p, q in ((a, b), (b, c), (c, a)):
            inside &= (q[2] - p[2]) * (xz[:, 0] - p[0]) - (q[0] - p[0]) * (xz[:, 1] - p[2]) >= -1e-7
        t = a[1] - (nx * (xz[:, 0] - a[0]) + nz * (xz[:, 1] - a[2])) / ny
        y[inside] = np.maximum(y[inside], t[inside])
    return y


def read_route(code):
    n = r"(-?[\d.]+)f"
    pattern = r'\("(\w+)", ' + ", ".join([n] * 3) + r"(, true)?\)"
    def records(token):
        return {name: (np.array([x, y, z], "f").astype(float), bool(flag))
                for name, x, y, z, flag in re.findall(token + pattern, code)}
    marks = records("new Mark")
    faces = records("Face")
    check(list(marks) == "Pushkina Path Gate Apron Tread1 Tread2 Tread3 Tread4 Landing Porch Crest Descent Rabochaya".split(),
          "unexpected route, update geometry review")
    check(len(faces) == 8 and {k for k, (_, flag) in faces.items() if flag} ==
          {"EastPost", "WestPost", "FenceHigh", "Door"}, "missing obstacle tests")
    direction = re.search(r"Out = new Vector3\(" + n + ", 0, " + n + r"\)", code)
    out = np.array([float(direction[1]), 0, float(direction[2])])
    check(abs(np.linalg.norm(out) - 1) < 1e-6, "non-unit approach")
    return marks, faces, out


def face_check(school, name, xyz, out):
    expected = {"Door": "school_door", "Sign": "sign_bordeaux", "Wall": "wall_s1_white"}
    distance, mat = min((ray(t, xyz + .65 * out, -out), k) for k, t in school.items())
    check(mat == expected.get(name, "metal_fence_dark") and abs(distance - .65) <= .001,
          f"{name} hit {mat} at {distance:.5f} m")
    return mat


def compare_floors(floors, xz):
    a, b = [heights(tri, xz) for tri in floors]
    check(np.isfinite(a).all() and np.isfinite(b).all(), "missing terrain")
    diff = np.max(np.abs(a - b))
    check(diff <= .001, f"floor difference {diff:.6f} m")
    return a, diff


def support(school, point, porch, floor):
    top = below(school["porch_concrete"], *point[::2])
    check((top > floor) == porch and abs(max(floor, top) - point[1]) <= .001, f"wrong support at {point}")


def verify(root, code):
    marks, faces, out = read_route(code)
    floors, school, solids, surfaces = load(root)
    obs = {k: (v, v.min(1), v.max(1)) for k, v in solids.items()}
    source = json.loads((root / "tools/Q01/source.json").read_bytes())
    pushkina = sh.LineString(source["roadways"]["46033690"]["points"])
    for name in ("Pushkina", "Crest", "Descent", "Rabochaya"):
        check(pushkina.distance(sh.Point(marks[name][0][::2])) < .001, name + " off Pushkina")
    for name, coord in zip(("Path", "Gate"), source["roadways"]["163764145"]["points"]):
        check(np.linalg.norm(marks[name][0][::2] - coord) <= .001, name)
    entrance = np.array(source["nodes"]["1754460608"])
    check(np.linalg.norm(marks["Porch"][0][::2] - entrance - out[::2]) < .001, "door axis")
    for name, (p, porch) in marks.items():
        y = below(floors[0], *p[::2])
        support(school, p, porch, y)
        mat = "gravel_road" if name in ("Pushkina", "Crest", "Descent") else (
            "paving_asphalt" if name == "Rabochaya" else "sidewalk_grey")
        check(abs(below(surfaces[mat], *p[::2]) - y) <= .001, name + " surface")
        print(f"{name:10} {p[0]:10.4f} {p[1]:8.4f} {p[2]:10.4f}  {'porch_concrete' if porch else mat}")
    for name, (p, block) in faces.items():
        print(f"{name:10} {face_check(school, name, p, out)}" + (" / block target" if block else ""))

    gate = marks["Gate"][0].copy()
    gate[1] = 37.92
    tangent = np.cross([0, 1, 0], out)
    sides = [ray(school["metal_fence_dark"], gate, sign * tangent) for sign in (-1, 1)]
    check(max(abs(d - 2.15) for d in sides) <= .001, "gate clearance")
    print(f"Gate opening {sum(sides):.4f} m at Y {gate[1]:.2f}")
    approach = list(marks)[:10]
    grade = ["Pushkina", "Crest", "Descent", "Rabochaya"]
    distance = worst = 0.
    total = 0
    for route in (approach, grade):
        for i, j in zip(route, route[1:]):
            a, b = marks[i][0], marks[j][0]
            d = (b - a)[::2]
            length = np.linalg.norm(d)
            distance += 2 * length
            normal = np.array([-d[1], d[0]]) / length
            axis = np.linspace(a[::2], b[::2], int(np.ceil(length / .04)) + 1)
            traces = np.concatenate([axis + normal * w for w in (0, -.36, .36)])
            base, error = compare_floors(floors, traces)
            worst = max(worst, error)
            total += len(traces)
            check(base.min() >= min(a[1], b[1]) - .70 and base.max() <= max(a[1], b[1]) + .70,
                  f"unusual terrain {i} to {j}")
            porch = heights(school["porch_concrete"], traces)
            walk = np.maximum(base, porch).reshape(3, -1)
            changes = np.abs(np.diff(walk, axis=1))
            if marks[i][1] or marks[j][1]:
                check(changes.max() <= .131, "stair jump")
                check(np.all(np.abs(walk - walk[0]) < .001), "tread width")
            else:
                check(changes.max() <= .004 and not np.isfinite(porch).any(), "ground jump or extra step")
            # Use the whole sampled height range, including internal dips and crests.
            low, high = a.copy(), b.copy()
            low[1], high[1] = walk.min(), walk.max()
            corridor(low, high, obs, .36)
    print(f"Route {distance:.3f} m round trip, {total} floor samples per mode, "
          f"max floor delta {worst * 1000:.5f} mm, clear XZ radius 0.36 m")
    print(f"Grade drop {marks['Crest'][0][1] - marks['Rabochaya'][0][1]:.4f} m")

    def rejects(label, test, *args):
        try:
            test(*args)
        except ValueError as exc:
            print("Rejected", label, "-", exc)
            return
        raise ValueError("negative control passed: " + label)

    p = faces["WestPost"][0]
    rejects("post crossing", corridor, p - out - [0, 1.92, 0], p + out - [0, 1.92, 0], obs, .36)
    rejects("missing plaque", face_check, {k: v for k, v in school.items() if k != "sign_bordeaux"},
            "Sign", faces["Sign"][0], out)
    t = school["porch_concrete"]
    p = marks["Tread2"][0]
    rejects("missing tread", support, {"porch_concrete": t[np.abs(t[:, :, 1].max(1) - p[1]) > .001]},
            p, True, below(floors[0], *p[::2]))
    rejects("shifted floor", compare_floors, [floors[0], floors[1] + [0, .002, 0]], axis)
    print("PASS offline geometry only. Run TavdaSchoolProbe.Run() for contact and traversal.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[3])
    args = parser.parse_args()
    script = Path(__file__).with_name("TavdaSchoolProbe.cs")
    print("C# SHA-256", hashlib.sha256(script.read_bytes()).hexdigest())
    verify(args.root, script.read_text(encoding="utf-8-sig"))
