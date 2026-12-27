"""Build current Field Atlas progress from the frozen Model16 inventory and verified bakes."""
import argparse
from collections import Counter
from hashlib import file_digest, sha256
import json
from pathlib import Path
import re
import struct
import sys
from tempfile import NamedTemporaryFile

ROOT = Path(__file__).resolve().parents[3]
HANDOFFS = Path("D:/Unity/Projects/Tavda-Map/Model16")
SNAPSHOT = Path("map/FieldAtlas/work/teams/A01/ledger.json")
SNAPSHOT_SHA = "d2bdc5f15dd807881068b815d7992c9a09c944daac25a124d98d33abd4a8435a"
FIRE = "K59-274846205"
YARD = "Q02-274846201"


def require(ok, context):
    if not ok:
        raise ValueError(f"Missing or inconsistent evidence: {context}")


def unique(pairs):
    result = {}
    for k, v in pairs:
        require(k not in result, f"duplicate JSON key {k}")
        result[k] = v
    return result


def read(path):
    return json.loads(path.read_bytes(), object_pairs_hook=unique)


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def local(root, name):
    path = (root / name).resolve()
    require(path.is_relative_to(root.resolve()) and path.is_file() and path.stat().st_size, path)
    return path


def triangles(path):
    # Count the active glTF scene, including mesh instances, as in the A01 snapshot.
    with path.open("rb") as stream:
        magic, version, size, length, kind = struct.unpack("<4sIII4s", stream.read(20))
        require((magic, version, size, kind) == (b"glTF", 2, path.stat().st_size, b"JSON"), path)
        require(0 < length < size - 20, path)
        data = json.loads(stream.read(length))
    pending = list(data["scenes"][data.get("scene", 0)]["nodes"])
    seen = set()
    total = 0
    while pending:
        index = pending.pop()
        require(index >= 0 and index not in seen, path)
        seen.add(index)
        node = data["nodes"][index]
        pending.extend(node.get("children", []))
        if "mesh" in node:
            for part in data["meshes"][node["mesh"]]["primitives"]:
                accessor = part.get("indices", part["attributes"]["POSITION"])
                count = data["accessors"][accessor]["count"]
                require(part.get("mode", 4) == 4 and count > 0 and count % 3 == 0, path)
                total += count // 3
    require(total > 0, path)
    return total


def check_mesh(details, key, field, mesh, source, count):
    filename = key + ("-solid" if field == "collision" else "") + ".bytes"
    require(mesh["file"] == filename and mesh["source"] == source, f"{key} {field} source")
    raw = local(details, filename).read_bytes()
    require(sha256(raw).hexdigest() == mesh["sha256"], filename)
    magic, vertices, indices, batches = struct.unpack_from("<4sIII", raw)
    materials = mesh["materials"]
    require(magic == b"TVD1" and vertices == mesh["vertices"] > 0 and
            indices == count * 3 and mesh["triangles"] == count and
            batches == len(materials) and len(raw) == 16 + 36 * vertices + 4 * indices and
            mesh["degenerate"] == mesh["opposed"] == 0, f"{filename} geometry")
    require(sum(m["indices"] for m in materials) == indices and
            all(m["indices"] > 0 and m["indices"] % 3 == 0 for m in materials), f"{filename} batches")
    for mat in materials:
        for channel in ("albedo", "normal"):
            name = mat[channel]
            if name:
                require(re.fullmatch(r"[0-9a-f]{24}\.bytes", name) and
                        digest(local(details / "Textures", name))[:24] == name[:24], name)


def card_image(name, project, handoffs):
    """Resolve the two archived path prefixes against the selected roots only."""
    name = name.replace("\\", "/")
    for prefix, root in (("D:/Unity/Projects/Tavda-Stitch/docs/", project / "docs"),
                         ("D:/Unity/Projects/Tavda-Map/Model16/", handoffs)):
        if name.startswith(prefix):
            path = local(root, name[len(prefix):])
            with path.open("rb") as stream:
                header = stream.read(12)
            suffix = path.suffix.lower()
            require((suffix == ".png" and header.startswith(b"\x89PNG\r\n\x1a\n")) or
                    (suffix in (".jpg", ".jpeg") and header.startswith(b"\xff\xd8\xff")) or
                    (suffix == ".webp" and header[:4] == b"RIFF" and header[8:] == b"WEBP"),
                    f"Unexpected card image format {path}")
            return path
    raise ValueError(f"Unknown Field Atlas image root: {name}")


REMAINDERS = {
    "q01_g3_ne_row.bytes": "Q01/q01_g3_ne_row",
    "q01_static_details.bytes": "Q01/q01_static_details",
    "plants-strip.bytes": "Q01/q01_vegetation/plants-strip",
}


EAST = {name: "Q04/East studies/Retained " + name for name in ("q04_homes.bytes", "q04_details.bytes")}


def check_retained(folder, entry, pin, details):
    """Verify shared source and remainder pairs without writing caches."""
    key = entry["id"]
    parts = entry.get("retained", [])
    east = key == "Q04-128848219"
    expected = EAST if east else REMAINDERS
    require(len(parts) == len(expected) and set(pin["cuts"]) == expected.keys() and
            (entry["epoch"], entry.get("frame")) == ("2024-09", 0), f"{key} retained set")
    suppression = local(folder, "suppression.json")
    require(digest(suppression) == pin["suppression"], f"{key} suppression")
    if key == "Q01-274846178":
        # 50 Pushkina uses fitted fence returns and foliage instead of range subtraction.
        clearance = local(details.parents[2], "docs/District19/Q01/clearance.json")
        require(digest(clearance) == pin.get("clearance"), f"{key} clearance pin")
        fitted = read(clearance)
        require((fitted["id"], fitted["placement"], fitted["epoch"], fitted["frame"]) ==
                (key, entry["world_xyz"], entry["epoch"], entry["frame"]), f"{key} clearance identity")
        masks = {}
        for name in REMAINDERS:
            fit = fitted["parts"][name]
            require(fit["file"] == f"{key}-{name}" and digest(local(folder, fit["file"])) == fit["sha256"],
                    f"{key} fitted source {name}")
            masks[name] = dict(sha256=fit["original_sha256"], origin_world=fit["origin"])
    else:
        if east:
            variants = read(suppression)["variants"]
            masks = {name: dict(sha256=variants["East/" + name]["sha256"],
                                origin_world=variants["East/" + name]["origin"]) for name in EAST}
        else:
            masks = read(suppression)["selection"]
    for part, (name, target) in zip(parts, expected.items()):
        mask = masks[name]
        label = f"{key}-{name}"
        base = details.parent / ("East" if east else "quarters")
        source = local(details if name == "plants-strip.bytes" else base, name)
        require(part["file"] == label and part["target"] == target and part["origin"] == mask["origin_world"]
                and part["source"] == mask["sha256"] == digest(source), f"{label} source")
        if key == "Q01-274846178":
            fit = fitted["parts"][name]
            require(part["sha256"] == fit["sha256"] and part["triangles"] == fit["triangles"],
                    f"{label} fitted remainder")
        path = local(details, label)
        require(digest(path) == part["sha256"], f"{label} remainder")
        with path.open("rb") as stream:
            magic, version, vertices, groups = struct.unpack("<4siii", stream.read(16))
            require((magic, version) == (b"Q01M", 1) and vertices > 0 and 0 < groups <= 512, label)
            stream.seek(24 * vertices, 1)
            faces = 0
            for _ in range(groups):
                stream.seek(int.from_bytes(stream.read(1), "little") + 3, 1)
                indices, = struct.unpack("<i", stream.read(4))
                require(indices > 0 and indices % 3 == 0, label)
                faces += indices // 3
                stream.seek(indices * 4, 1)
            require(stream.tell() == path.stat().st_size and faces == part["triangles"], label)
        physical = part["physical"]
        require(0 <= physical <= faces < part["previousFaces"] and
                [part["previousFaces"] - faces, part["previousSolid"] - physical] == pin["cuts"][name],
                f"{label} pinned cuts")


def check_ready(text, key, expected):
    # Model16 uses both checksum-first and filename-first receipts.
    lines = [line.strip().lower() for line in text.splitlines() if "placement.json" in line.lower()]
    checksum = re.escape(expected)
    name = r"placement\.json"
    pattern = rf"(?:{checksum}\s+{name}|{name}\s+(?:sha-?256:?\s+)?{checksum})"
    require(len(lines) == 1 and re.fullmatch(pattern, lines[0]), f"{key} placement pin or READY")
    # A separate hold for another feature is valid, e.g. Q06 and Q20.
    feature = key.split("-", 1)[1]
    subject = rf"(?:{re.escape(key)}|{re.escape(feature)})"
    hold = rf"^(?:disposition\s*:?\s+hold\b|hold\s*$|hold\s+{subject}\b|{subject}\s*[|:,-]?\s*hold\b)"
    require(not any(re.match(hold, line.strip(), re.I) for line in text.splitlines()), f"{key} READY hold")


def verify_source(folder, row, entry, pin, details):
    key, cell = row["id"], row["cell"]
    require(entry["cell"] == cell and entry["epoch"] == row["epoch"], f"{key} cell or date")
    placement = local(folder, "placement.json")
    ready = local(folder, "READY.txt").read_text("utf-8-sig")
    require(digest(placement) == pin["placement"], f"{key} placement pin")
    check_ready(ready, key, pin["placement"])
    data = read(placement)
    items = [obj for obj in data["objects"] if obj["id"] == key]
    require(data["cell"] == cell and len(items) == 1, f"{key} placement ID or cell")
    item = items[0]
    feature = key.split("-", 1)[1]
    require(item["feature"] == feature and item["status"] == "review" and item["yaw"] == 0,
            f"{key} source eligibility")
    require(item["address"].removesuffix(", Tavda") == row["title"], f"{key} address")
    for field in ("address", "epoch", "world_xyz", "front_eye", "target"):
        require(item[field] == entry[field], f"{key} {field}")
    require(entry.get("verticalFov") == pin.get("verticalFov"), f"{key} verticalFov")
    if key in (FIRE, YARD):
        require(item["replace"] == [feature], f"{key} replacement source")
    require(cell == pin.get("cell", cell) and entry["epoch"] == pin.get("epoch", entry["epoch"])
            and entry.get("edition") == pin.get("edition"), f"{key} pinned identity")
    if key not in (FIRE, YARD):
        previous = pin.get("replaces")
        expected = previous or pin.get("absent_proxy")
        require(entry.get("replaces") == previous and entry.get("frame") == pin.get("frame")
                and (previous is None or "frame" in pin)
                and (not expected or expected == int(feature))
                and item["replace"] == ([feature] if expected else []), f"{key} pinned replacement")
        if cell == "Q01" or key == "Q04-128848219":
            check_retained(folder, entry, pin, details)
        else:
            require("retained" not in entry, f"{key} unexpected retained meshes")
    for neighbor, expected in pin.get("neighbors", {}).items():
        tile = local(details.parent / "quarters", neighbor.lower() + "_ground.bytes")
        require(digest(tile) == expected, f"{key} terrain {neighbor}")
    terrain = local(details.parent / "quarters", cell.lower() + "_ground.bytes")
    require(digest(terrain) == pin["terrain"], f"{key} terrain")
    require(digest(local(folder, item["blend"])) == pin["blend"], f"{key} blend")
    for field, column in (("glb", "visualTriangles"), ("collision", "collisionTriangles")):
        path = local(folder, item[field])
        require(digest(path) == pin[field], f"{key} {field} pin")
        count = triangles(path)
        if key == "Q20-129176850" and field == "collision":
            # The baker retains 244 original triangles and copies four closed
            # 24-face supports from this exact visual source into the collider.
            require(count == 244 and
                    entry["glb"]["sha256"] == "78e1d786ba78895870abfcd3b4bdce3f51b2e41373a129023e1df22b051cc404" and
                    entry[field]["sha256"] == "558b9a14a4840f576baa8b21cfd8ed14ad9b8d135c3a0a98f152a76a9914dee2",
                    "Q20 rear brace geometry")
            count += 4 * 24
        if key == FIRE:
            require(count == pin[field + "_triangles"], f"{key} {field} triangles")
        check_mesh(details, key, field, entry[field], pin[field], count)
        row[column] = count


def reconcile(rows, parcels, pins, fire, fire_pin, details, handoffs, overrides=None):
    """Use the ID prefix for source folders. Multiple folders can belong to one cell."""
    current = {row["id"]: row.copy() for row in rows}
    require(len(current) == len(rows), "duplicate ledger ID")
    require((fire["id"], fire["cell"], fire["epoch"], fire["replaces"], fire["frame"]) ==
            (FIRE, "Q02", "2019-06", 274846205, 1), "historical replacement")
    require("K59" not in pins, "K59 is reserved for the historical replacement")
    sources = {**pins, "K59": fire_pin}
    seen = set()
    for entry in [fire, *parcels]:
        key = entry["id"]
        require(key in current and key not in seen, f"unknown or duplicate Unity ID {key}")
        seen.add(key)
        row = current[key]
        team = key.split("-", 1)[0]
        require(team == row["team"] and row["state"] != "hold", f"{key} held or wrong team")
        require(team in sources, f"{key} missing or reused source pin for {team}")
        if key == YARD:
            require((entry["cell"], entry["epoch"], entry["replaces"], entry["frame"]) ==
                    ("Q02", "2024-06", 274846201, 3), f"{key} yard slot")
        if "replaces" in entry:
            require(entry["replaces"] == int(key.split("-", 1)[1]), f"{key} replacement ID")
        folder = handoffs / team
        if overrides and (overrides / team).exists():
            folder = overrides / team
        verify_source(folder, row, entry, sources.pop(team), details)
        if row["state"] == "review":
            row.update(state="inspection", matched=True,
                       why="Separate Unity inspection with matching source and bake.",
                       next="Review the frontage and the yard at the recorded date.")
    require(not sources, f"unused source pins {sorted(sources)}")
    missing = {r["id"] for r in rows if r["matched"]} - seen
    require(not missing, f"lost historical matches {sorted(missing)}")
    return list(current.values())


def build(project, handoffs=HANDOFFS, overrides=None):
    require(handoffs.is_dir(), handoffs)
    if overrides is not None:
        require(overrides.is_dir(), overrides)
    snapshot = project / SNAPSHOT
    raw = snapshot.read_bytes().replace(b"\r\n", b"\n")
    require(sha256(raw).hexdigest() == SNAPSHOT_SHA, f"changed A01 snapshot {snapshot}")
    details = project / "Assets/StreamingAssets/Details"
    return reconcile(json.loads(raw), read(details / "parcels.json")["objects"],
                     read(project / "docs/District16/sources.json"), read(details / "fire59.json"),
                     read(project / "docs/District18/fire-sources.json"), details, handoffs, overrides)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--project", type=Path, default=ROOT)
    cli.add_argument("--handoffs", type=Path, default=HANDOFFS)
    cli.add_argument("--overrides", type=Path, help="Optional revised sources under TEAM/placement.json")
    actions = cli.add_mutually_exclusive_group()
    actions.add_argument("--write", type=Path, metavar="DIR", help="Write field-ledger.json in DIR")
    actions.add_argument("--check", type=Path, metavar="DIR", help="Compare DIR/field-ledger.json")
    actions.add_argument("--check-cards", type=Path, metavar="DIR", help="Compare DIR/cards.js")
    args = cli.parse_args()
    try:
        rows = build(args.project, args.handoffs, args.overrides)
        payload = (json.dumps(rows, ensure_ascii=False, indent=2) + "\n").encode()
        if args.write:
            args.write.mkdir(parents=True, exist_ok=True)
            with NamedTemporaryFile(dir=args.write, delete=False) as temp:
                temp.write(payload)
            Path(temp.name).replace(args.write / "field-ledger.json")
        if args.check:
            require((args.check / "field-ledger.json").read_bytes() == payload, "stale ledger")
        if args.check_cards:
            cards = (args.check_cards / "cards.js").read_text("utf-8")
            prefix = "window.ANNEX="
            require(cards.count(prefix) == 1, "cards.js ANNEX")
            annex = json.loads(cards.split(prefix)[1].strip().removesuffix(";"), object_pairs_hook=unique)
            require(json.dumps(annex["ledger"], sort_keys=True) == json.dumps(rows, sort_keys=True),
                    "stale cards.js ledger")
        print(len(rows), "records,", len({r["team"] for r in rows}), "folders,",
              dict(Counter(r["state"] for r in rows)), "SHA-256", sha256(payload).hexdigest())
    except (KeyError, TypeError, ValueError, IndexError, OSError, struct.error) as error:
        sys.exit(f"Ledger verification failed: {error}")


if __name__ == "__main__":
    main()
