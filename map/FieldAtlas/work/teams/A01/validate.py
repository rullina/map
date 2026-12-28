"""Run python -B validate.py. Read-only checks for the A01 Field Atlas snapshot.

One row per placement object, plus the T57 mask. matched means the same
Model16 export is in a Unity manifest with verified source and baked hashes.
Unity is the historical replacement. Inspection properties load on demand.
Neither status establishes owner acceptance or a live test.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import struct

HERE = Path(__file__).resolve().parent
PROJECT = Path("D:/Unity/Projects/Tavda-Stitch")
WAVE = PROJECT.parent / "Tavda-Map/Model16"
DETAILS = PROJECT / "Assets/StreamingAssets/Details"
ATLAS = HERE.parents[2] / "outputs/Tavda-Atlas"
LEDGER_SHA = "7503887d6e764023b1c3849d799f7302a33b2d62daadbe59b034422a967edf72"
INPUT_SHA = "53b484199c5777c4aec656d6caa9adea09ac4f3bef1019f3917f76b5e1a52cb9"


def check(ok, context):
    if not ok:
        raise ValueError(f"Mismatch or missing evidence: {context}")


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read(path):
    return path.read_text(encoding="utf-8-sig")


def load(path):
    return json.loads(read(path))


def local(root, name):
    path = (root / name).resolve()
    check(path.is_relative_to(root.resolve()) and path.is_file() and path.stat().st_size, path)
    return path


def triangles(path):
    with path.open("rb") as f:
        magic, version, size, length, kind = struct.unpack("<4sIII4s", f.read(20))
        check((magic, version, size, kind) == (b"glTF", 2, path.stat().st_size, b"JSON"), path)
        gltf = json.loads(f.read(length))
    pending = list(gltf["scenes"][gltf.get("scene", 0)]["nodes"])
    seen = set()
    total = 0
    while pending:
        index = pending.pop()
        check(index not in seen, path)
        seen.add(index)
        node = gltf["nodes"][index]
        pending.extend(node.get("children", []))
        if "mesh" not in node:
            continue
        for primitive in gltf["meshes"][node["mesh"]]["primitives"]:
            accessor = primitive.get("indices", primitive["attributes"]["POSITION"])
            count = gltf["accessors"][accessor]["count"]
            check(primitive.get("mode", 4) == 4 and count > 0 and count % 3 == 0, path)
            total += count // 3
    check(total > 0, path)
    return total


def unity_sources():
    docs = PROJECT / "docs"
    pins = load(docs / "District16/sources.json")
    pins["K59"] = load(docs / "District18/fire-sources.json")
    parcels = load(DETAILS / "parcels.json")["objects"]
    fire = load(DETAILS / "fire59.json")
    check(fire["id"] == "K59-274846205" and str(fire["replaces"]) == "274846205", "historical ID")
    objects = {v["id"]: v for v in [*parcels, fire]}
    check(len(objects) == len(parcels) + 1 == len(pins) == 7, "Unity manifest count")
    source = read(ATLAS / "models.js").split("window.TAVDA_MODELS = ", 1)[1]
    catalog = json.JSONDecoder().raw_decode(source)[0]
    atlas = {v["sourceId"]: v for v in catalog.values()}
    check(len(atlas) == len(catalog), "duplicate Atlas ID")
    return objects, fire["id"], pins, atlas


def check_unity(obj, cell, hashes, counts, entry, pin, atlas):
    key = obj["id"]
    check(obj["status"] == "review" and obj["yaw"] == 0, key)
    check(entry["cell"] == cell == atlas["cell"], key)
    for field in ("address", "epoch", "world_xyz", "front_eye", "target"):
        check(entry[field] == obj[field], (key, field))
    check(atlas["epoch"] == obj["epoch"] and atlas["xyz"] == obj["world_xyz"], key)
    check(all(pin[k] == v for k, v in hashes.items()), (key, "source pins"))
    terrain = local(DETAILS.parent / "quarters", cell.lower() + "_ground.bytes")
    check(digest(terrain) == pin["terrain"], terrain)
    for field, count in zip(("glb", "collision"), counts):
        mesh = entry[field]
        path = local(DETAILS, mesh["file"])
        check(mesh["source"] == hashes[field] and digest(path) == mesh["sha256"], path)
        with path.open("rb") as f:
            header = struct.unpack("<4sIII", f.read(16))
        check(header == (b"TVD1", mesh["vertices"], count * 3, len(mesh["materials"])), path)
        check(path.stat().st_size == 16 + 36 * header[1] + 12 * count, path)
        check(mesh["triangles"] == count, path)
    check(atlas["sha256"] == entry["glb"]["sha256"] and atlas["triangles"] == counts[0], key)


def reconcile():
    unity, historical, pins, atlas = unity_sources()
    records = {}
    inputs = {}
    ready_files = sorted(WAVE.glob("*/READY.txt"))
    check(len(ready_files) == 36, "READY count")
    for ready in ready_files:
        root = ready.parent
        team = root.name
        text = read(ready)
        placement = root / "placement.json"
        sha = digest(placement)
        lines = [line for line in text.splitlines() if "placement.json" in line.lower()]
        check(len(lines) == 1 and re.findall(r"(?i)\b[0-9a-f]{64}\b", lines[0].lower()) == [sha], ready)
        inputs[team] = [digest(ready), sha]
        for name in ("SHA256.txt", "files.sha256"):
            if name in text:
                manifest = local(root, name)
                check(digest(manifest) in text, manifest)
                for line in read(manifest).splitlines():
                    expected, filename = line.split("  ", 1)
                    check(digest(local(root, filename)) == expected, filename)
        data = load(placement)
        cell = data["grid"] if team == "Q03M" else data["cell"]
        objects = data["objects"]
        if team == "T57":
            check(not objects and not data["replace"] and data["status"] == "hold", team)
            mask = load(local(root, data["mask"]))
            check(mask["key"] == data["id"] and mask["action"] == "review only", team)
            check(digest(local(DETAILS.parent, mask["source"])) == data["source_sha256"] == mask["source_sha256"], team)
            check(digest(root / "T57-green-residual.bytes") == data["candidate_sha256"], team)
            objects = [data]
        elif team == "Q03M":
            check(cell == "Q03" and sorted(o["study"] for o in objects) == [11, 12, 14, 15, 16], team)
            check(all(o["status"] == "hold" and not o["replace"] for o in objects), team)
        elif team == "Q06":
            check({o["id"]: o["status"] for o in objects} ==
                  {"Q06-129704237": "review", "Q06-274846137": "hold"}, team)
        else:
            check(len(objects) == 1, team)
        if team == "Q20":
            hold = load(root / "hold.json")
            check(hold["status"] == "hold" and str(hold["feature"]) == "129703800"
                  and "HOLD 129703800" in text and "no placement" in text, team)
        for obj in objects:
            key = obj["id"]
            state = obj["status"]
            check(key.startswith(team + "-") and key not in records and state in ("hold", "review"), key)
            title = obj["address"].removesuffix(", Tavda")
            counts = (0, 0)
            if team == "T57":
                title = "57 Kirova Street, north verge (N2 mask only)"
            else:
                if team == "Q03M":
                    title = f"Kirova median, south row, study {obj['study']}"
                files = {k: local(root, obj[k]) for k in ("glb", "collision", "blend")}
                hashes = {"placement": sha, **{k: digest(v) for k, v in files.items()}}
                inputs[team].append([key, hashes])
                counts = triangles(files["glb"]), triangles(files["collision"])
            matched = key in unity
            check(matched == (key in atlas) == (team in pins), key)
            if matched:
                check(team != "T57", key)
                check_unity(obj, cell, hashes, counts, unity[key], pins[team], atlas[key])
                state = "Unity" if key == historical else "inspection"
            records[key] = dict(team=team, id=key, cell=cell, title=title, epoch=obj["epoch"],
                                state=state, why="", next="", visualTriangles=counts[0],
                                collisionTriangles=counts[1], matched=matched)
    check(set(unity) <= records.keys() and len(records) == 41, "coverage")
    snapshot = hashlib.sha256(json.dumps(inputs, sort_keys=True).encode()).hexdigest()
    return records, snapshot


def validate():
    expected, snapshot = reconcile()
    check(snapshot == INPUT_SHA, "Model16 SHA-256 snapshot")
    path = HERE / "ledger.json"
    rows = load(path)
    check(isinstance(rows, list) and len(rows) == len(expected), "ledger length")
    for row in rows:
        key = row["id"]
        check(key in expected, key)
        fields = expected.pop(key)
        for name in ("why", "next"):
            check(isinstance(row[name], str) and row[name].strip() and row[name].isascii(), (key, name))
            fields[name] = row[name]
        check(fields == row and all(type(row[k]) is type(v) for k, v in fields.items()), key)
    check(not expected and digest(path) == LEDGER_SHA, "ledger SHA-256")
    print("PASS 36 READY hashes, 40 mesh pairs, 1 mask, 7 Unity/Atlas matches")
    print(dict(Counter(row["state"] for row in rows)))
    print("Triangles", *(sum(row[k] for row in rows) for k in ("visualTriangles", "collisionTriangles")))
    print("ledger.json SHA-256", LEDGER_SHA)


if __name__ == "__main__":
    validate()
