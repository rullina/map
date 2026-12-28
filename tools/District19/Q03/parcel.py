"""Emit a Q03-only review fragment to a NEW scratch directory or check HQ's joined Details."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

PINS = json.loads(Path(__file__).with_name("probes.json").read_bytes())
# The source omits the default frame. The runtime manifest writes it explicitly.
ROW = dict(PINS["parcel"], frame=0)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check(details):
    rows = json.loads((details/"parcels.json").read_bytes())["objects"]
    matching = [row for row in rows if row["id"] == ROW["id"] or row.get("replaces") == ROW["replaces"]]
    if matching != [ROW]:
        raise ValueError("Expected exactly one pinned Q03 inspection, independent of Q02 frames")
    textures = set()
    for field in ("glb", "collision"):
        mesh = ROW[field]
        if digest(details/mesh["file"]) != mesh["sha256"]:
            raise ValueError("Wrong mesh " + field)
        for mat in mesh["materials"]:
            for kind in ("albedo", "normal"):
                if name := mat[kind]:
                    if digest(details/"Textures"/name)[:24]+".bytes" != name:
                        raise ValueError("Wrong map " + name)
                    textures.add(name)
    if len(textures) != 44:
        raise ValueError("Unexpected texture count")
    print("PASS Q03 parcel, 2 TVD1 files, 44 embedded map exports")


def stage(base, source, folder):
    pins = PINS["source_pins"]["Q03"]
    if digest(source/"placement.json") != pins["placement"]:
        raise ValueError("Wrong placement")
    item, = json.loads((source/"placement.json").read_bytes())["objects"]
    for field in ("glb", "collision", "blend"):
        if digest(source/item[field]) != pins[field]:
            raise ValueError("Wrong source " + field)
    terrain = base/"Assets/StreamingAssets/quarters/q03_ground.bytes"
    if digest(terrain) != pins["terrain"]:
        raise ValueError("Wrong ground")
    sys.path.insert(0, str(base/"tools/District15"))
    import geometry
    folder = folder.resolve()
    if any(folder.is_relative_to(p.resolve()) for p in (base, source)):
        raise ValueError("Use scratch space outside both inputs")
    folder.mkdir(exist_ok=False)
    (folder/"Textures").mkdir()
    geometry.TARGET = folder

    def write(path, data):
        if not path.resolve().is_relative_to(folder):
            raise ValueError("Unexpected output path")
        path.write_bytes(data)

    geometry.save = write
    for field, suffix, style in (("glb", "", "building"), ("collision", "-solid", "collision")):
        actual = geometry.bake(source/item[field], item["id"]+suffix, style)
        if actual != ROW[field]:
            raise ValueError("TVD1 metadata drift " + field)
    write(folder/"parcels.json", json.dumps({"objects": [ROW]}, indent=2).encode())
    check(folder)


if __name__ == "__main__":
    if not __debug__:
        sys.exit("Assertions required")
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--stage", nargs=3, type=Path, metavar=("BASE", "MODEL16_Q03", "NEW_FOLDER"))
    group.add_argument("--check", type=Path, metavar="DETAILS")
    options = parser.parse_args()
    if options.stage:
        stage(*options.stage)
    else:
        check(options.check)
