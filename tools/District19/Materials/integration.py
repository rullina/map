"""District 19 optional routes and input receipts. Read the target checkout only."""
from hashlib import file_digest, sha256
import json
import re

from source_contracts import sources

N2 = {
    "N2-birch.bytes": "27d2d991cb363af4ccfb88d99061420a7f46b74b44ffff5be98bd34004f1c525",
    "N2-bark.bytes": "ecb624d23bf7dd2a4cead63bda77aed93081d2086047972acd1d6d08e4141c69",
    "N2-normal.bytes": "08aa47a7cf79696497646db0f6f945b88195361afb3c6c1eb7ca9361cee3c1a2",
    "N2-sprays.bytes": "401a6a4ba55948de4dff4beed86379580a162b6eff6fa8afb4271a98b3c18fb9",
    "q02_green.bytes": "f0bb713cb15accd6394cad3918bde123bc196b1c8db481934eaf8e4a149796f6",
}
VERGE = {
    "K57-verge.bytes": "d04411b01cfd9ca6e44d1f5f3e18f0c3a5d920ffbb8a24c5b6c8b3a687ce2347",
    "K57-verge-grass.bytes": "2bd7b4268b6b5c82bacc2abc9634f5d668051263df6855ff688091a62819d517",
}
PANE = {"K59-274846205": {"K59 Glass"},
        "Q02-274846201": {"K57 Glaze0", "K57 Glaze1", "K57 Glaze2"}}
MODULES = {"q01_g3_ne_row.bytes": "Q01/q01_g3_ne_row",
           "q01_static_details.bytes": "Q01/q01_static_details",
           "plants-strip.bytes": "Q01/q01_vegetation/plants-strip"}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(path):
    with path.open("rb") as f:
        return file_digest(f, "sha256").hexdigest()


def snapshot(root):
    """Hash actual dirty-tree inputs. Include the directory inventory and all texture bytes."""
    d = root/"Assets/StreamingAssets/Details"
    files = [*d.glob("*.json"), *d.glob("*.bytes"), *(d/"Textures").glob("*.bytes"),
             *sources(root), root/"docs/District15/specialists.json",
             root/"docs/District16/sources.json", root/"docs/District18/fire-sources.json"]
    if (d/"N2-birch.json").exists():
        files.append(d.parent/"Kirova/q02_green.bytes")
    files.extend(d.parent/"quarters"/f for f in MODULES if f != "plants-strip.bytes"
                 and (d.parent/"quarters"/f).is_file())
    files.extend(d.parent/"East"/f for f in ("q04_homes.bytes", "q04_details.bytes")
                 if (d.parent/"East"/f).is_file())
    hashes = {p.relative_to(root).as_posix(): digest(p) for p in files}
    data = json.dumps(hashes, sort_keys=True, separators=(",", ":")).encode()
    return dict(sha256=sha256(data).hexdigest(), files=len(hashes),
                inputs={k: v for k, v in hashes.items() if not k.endswith(".bytes") or "/N2-" in k})


def parcel_pin(obj, pins):
    key = obj["id"]
    pack, _, feature = key.partition("-")
    pin = pins[pack]
    require(re.fullmatch("[0-9]+", feature) and obj["cell"] == pin.get("cell", pack),
            f"{key} wrong pack or cell")
    previous = 274846201 if pack == "Q02" else pin.get("replaces")
    expected = previous or pin.get("absent_proxy")
    require(not expected or int(feature) == expected, f"{key} wrong feature")
    require(obj.get("replaces") == previous and obj.get("edition") == pin.get("edition"),
            f"{key} replacement or edition")
    if previous:
        require(obj["frame"] == (3 if pack == "Q02" else pin["frame"]), f"{key} replacement frame")
    if "epoch" in pin:
        require(pin["epoch"] == obj["epoch"], f"{key} epoch")
    return pin


def retained(details, objects, pins):
    excluded = []
    for obj in objects:
        east = obj["id"] == "Q04-128848219"
        if obj["cell"] != "Q01" and not east:
            require(not obj.get("retained"), f"{obj['id']} unexpected remainder")
            continue
        key = obj["id"]
        cuts = pins[key.split("-")[0]]["cuts"]
        pieces = obj.get("retained", [])
        modules = ({f:"Q04/East studies/Retained "+f for f in ("q04_homes.bytes","q04_details.bytes")}
                   if east else MODULES)
        require(obj["frame"] == 0 and obj["epoch"] == "2024-09" and len(pieces) == len(modules) and
                {p["target"] for p in pieces} == set(modules.values()), f"{key} shared targets")
        for f, target in modules.items():
            p = next(x for x in pieces if x["target"] == target)
            base = details.parent / ("East" if east else "quarters")
            source = (details if f == "plants-strip.bytes" else base)/f
            require(p["file"] == key+"-"+f and digest(source) == p["source"], f"{key} {f} source")
            raw = (details/p["file"]).read_bytes()
            require(raw[:4] == b"Q01M" and sha256(raw).hexdigest() == p["sha256"],
                    f"{key} {f} remainder type or digest")
            require([p["previousFaces"]-p["triangles"], p["previousSolid"]-p["physical"]] == cuts[f],
                    f"{key} {f} remainder cuts")
            excluded.append(p["file"])
    return sorted(excluded)


def birch(obj):
    # Sparse JsonUtility defaults apply only to this generator's standalone shape.
    require(obj["file"] == "N2-birch.bytes" and len(obj["materials"]) == 2, "N2 layout")
    defaults = dict(normal="", metallic=0, both=False, leaf=False, cutoff=0)
    bark, sprays = [defaults | m for m in obj["materials"]]
    require((bark["name"], bark["albedo"], bark["normal"], bark["cutoff"], bark["leaf"], bark["both"]) ==
            ("N2 bark", "N2-bark.bytes", "N2-normal.bytes", 0, False, False), "N2 bark roles")
    require((sprays["name"], sprays["albedo"], sprays["normal"], sprays["cutoff"],
             sprays["leaf"], sprays["both"]) ==
            ("N2 sprays", "N2-sprays.bytes", "", .31, True, True), "N2 spray roles")
    require(obj.get("opposed", 0) == 0 and obj.get("sha256", N2[obj["file"]]) == N2[obj["file"]],
            "N2 winding or digest")
    return dict(obj, materials=[bark, sprays], opposed=0, sha256=N2[obj["file"]])


def verge(obj):
    require(obj["file"] == "K57-verge.bytes" and len(obj["materials"]) == 2, "verge layout")
    defaults = dict(normal="", albedo="", metallic=0, both=False, leaf=False, cutoff=0)
    grass, grit = [defaults | m for m in obj["materials"]]
    require(grass == dict(defaults, name="K57 verge June study", indices=16200,
                          albedo="K57-verge-grass.bytes", rough=.86, both=True, leaf=True, cutoff=.3),
            "verge grass binding")
    require(grit == dict(defaults, name="K57 margin grit", indices=11805, rough=.96), "verge grit binding")
    require(obj.get("opposed", 0) == 0 and obj.get("sha256", VERGE[obj["file"]]) == VERGE[obj["file"]],
            "verge winding or digest")
    return dict(obj, materials=[grass, grit], opposed=0, sha256=VERGE[obj["file"]])


def verify_inventory(details, selected, index, remainders):
    types = {}
    for path in sorted(details.glob("*.bytes")):
        with path.open("rb") as stream:
            types[path.name] = stream.read(4)
    for name in [p["file"] for p in index["parts"]] + remainders:
        require(types.get(name) == b"Q01M", f"{name} expected Q01M")
    actual = {name for name, tag in types.items() if tag == b"TVD1"}
    require(selected <= actual, f"selected TVD1 missing {sorted(selected-actual)}")
    return dict(unselected_tvd1=sorted(actual-selected),
                q01m=sorted(n for n, t in types.items() if t == b"Q01M"),
                q2p1=sorted(n for n, t in types.items() if t == b"Q2P1"),
                unknown=sorted(n for n, t in types.items() if t not in (b"TVD1", b"Q01M", b"Q2P1")))
