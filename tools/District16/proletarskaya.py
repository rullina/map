"""Build the two original-buffer East exclusions for the September 2024 Q04 review.
Q04 owns the complete way, including the northern section in Q05.
"""
import hashlib
import io
import json
import struct
import uuid
from contextlib import ExitStack
from pathlib import Path

import numpy as np

STREAM = Path(__file__).resolve().parents[2] / "Assets/StreamingAssets"
ID = "Q04-128848219"
REVISION = "6f08a3ecb2239390b780d198279c8937df56f6bd"
NAMES = ("q04_homes.bytes", "q04_details.bytes")
ORIGIN = [-919, 34, -356]
PIN = {
    "cell": "Q04",
    "epoch": "2024-09",
    "replaces": 128848219,
    "frame": 0,
    "verticalFov": 71.76798942476755,
    "geometry_only": True,
    "terrain": "992d396886f12619ac464f4effc6ab08822f7c778e847143b71e3185a1640715",
    "neighbors": {
        "Q05": "fee19c7de0a59253e0bb44930cc6e655b4e2ff2cec7afca0cf5a7c64117f9569"
    },
    "cuts": {
        "q04_homes.bytes": [
            69,
            69
        ],
        "q04_details.bytes": [
            960,
            960
        ]
    },
    "placement": "29f25c44670ee52a15544979f2f4e6743b07d1ceeca46514e8c1d0a44c8e6151",
    "suppression": "3c76ff458cd6c914f2b797ce53e9984ad0d539b55577760f84a5bd58e8386dd0",
    "checks": "f4e9eea33e5c19bc61cf8415fda5844039154d2869802c7bb3d62b91a505e142",
    "site": "0efd2df2a6635d6e175b47e5bc2ea31d888f437a9f67823d68b844914529664d",
    "poses": "1a43032b6310c91dc2bc3dfabe8e507148eaaccd75e78faa8eaeb19fe9461a6f",
    "ready": "3db1268eccd75abbaa05913b9d6005a44b3b865ac00d62ed5d0487eb98ae690d",
    "blend": "9d6775d90657c194366041034bcf1fa4e1d0320297e37a2d8df278fb50aec369",
    "glb": "173d59d3baba8187986a28eb8039860f032e6fc787b642563486cb09491d076b",
    "collision": "a9d39b1233bd31d5682656e510cb90c2b22f6cf2a52983adfb4cbbfa6410f14b"
}
MANIFESTS = {
    "East/index.json": "6d15309af13ab471721b45a0ad4576b2a564407645ee62f32049053827b3e249",
    "quarters/q04_override.json": "9ba0f4dbe5dc6b9b470c6a68be44b1229b425186af30583346c3580f380d31b4",
    "quarters/q05_override.json": "996b7fc46cc8cc11bf444fbdd57c51399f7dcbd1e6ddb68eac7afed0f0c36fef",
    "quarters/district.json": "c168d987059ead2cc535713d340ab5ae0eec3892b2b63180f1745b42a09eaca5"
}
OUTPUT = {
    NAMES[0]: "1b65763e0910cb701aa7297f166798ab0881cd086a3ff614cbed8aeeebf15a9d",
    NAMES[1]: "2fc5b600a1922d9de2413a304cec9eb7feed712bf9be20cd60f9579c7ecad0f1",
}


def _require(condition, label):
    if not condition:
        raise ValueError(f"{ID}: {label}")


def _sha(raw):
    return hashlib.sha256(raw).hexdigest()


def _read(path, digest):
    raw = path.read_bytes()
    _require(_sha(raw) == digest, f"SHA-256 {path}")
    return raw


def _decode(raw, module, rule):
    """Q01M v1. Pinned East and quarters names use a single length byte."""
    src = io.BytesIO(raw)
    magic, version, n, count = struct.unpack("<4siii", src.read(16))
    _require((magic, version, n, count) ==
             (b"Q01M", 1, module["vertices"], len(rule["counts"])), "header")
    vertices = np.frombuffer(src.read(24*n), "<f4").reshape(n, 6)
    _require(np.isfinite(vertices).all(), "vertices")
    groups = {}
    for _ in range(count):
        size = src.read(1)[0]
        _require(0 < size < 128, "name")
        name = src.read(size).decode("ascii")
        rgb = src.read(3)
        length, = struct.unpack("<i", src.read(4))
        _require(name not in groups and length > 0 and
                 length == 3*rule["counts"].get(name, 0), f"group {name}")
        tri = np.frombuffer(src.read(4*length), "<i4", length).reshape(-1, 3)
        _require(tri.min() >= 0 and tri.max() < n, f"indices {name}")
        groups[name] = (rgb, tri)
    _require(not src.read() and sum(rule["counts"].values()) == module["triangles"], "part size")
    return vertices, groups


def _split(raw, module, rule):
    _require(module["origin_world"] == rule["origin"] == ORIGIN, "origin")
    vertices, groups = _decode(raw, module, rule)
    remove = rule["remove"]
    _require(remove and remove.keys() <= groups.keys(), "materials")
    retained, selected = {}, {}
    for name, (rgb, tri) in groups.items():
        keep = np.ones(len(tri), dtype=bool)
        if name in remove:
            ids = remove[name]
            _require(ids and all(type(i) is int and 0 <= i < len(tri) for i in ids)
                     and len(set(ids)) == len(ids), f"ordinals {name}")
            keep[ids] = False
            # Compare complete ordered XYZ triples in world space, regardless of
            # source vertex numbering or the order of triangles within a batch.
            world = vertices[tri[~keep], :3] + np.asarray(ORIGIN, dtype="<f8")
            selected[name] = sorted(t.tobytes() for t in world)
        if keep.any():
            retained[name] = (rgb, tri[keep])
    _require(sum(map(len, selected.values())) == rule["removed"], "removal count")
    return vertices, retained, selected


def _encode(vertices, groups):
    # Compact exactly once. Unreferenced vertices would enlarge RecalculateBounds.
    ids = np.unique(np.vstack([tri for _, tri in groups.values()]))
    buf = io.BytesIO()
    buf.write(struct.pack("<4siii", b"Q01M", 1, len(ids), len(groups)))
    buf.write(vertices[ids].tobytes())
    for name, (rgb, tri) in groups.items():
        buf.write(bytes([len(name)]) + name.encode("ascii") + rgb)
        buf.write(struct.pack("<i", tri.size))
        buf.write(np.searchsorted(ids, tri).astype("<i4").tobytes())
    return buf.getvalue()


def _inputs(source, obj, pin, stream):
    _require(pin == PIN, "source pins")
    docs = {key: json.loads(_read(source / (key + ".json"), PIN[key]))
            for key in ("placement", "suppression", "checks", "poses", "site")}
    _require(PIN["placement"] in _read(source / "READY.txt", PIN["ready"]).decode("utf-8-sig"),
             "readiness")
    item, = docs["placement"]["objects"]
    expected = {k: item[k] for k in ("id", "address", "epoch", "world_xyz", "front_eye", "target")}
    expected.update(cell="Q04", frame=0, replaces=128848219)
    _require(all(obj.get(k) == v for k, v in expected.items()) and
             type(obj["frame"]) is int and obj.get("yaw", 0) == 0 and
             obj.get("scale", [1, 1, 1]) == [1, 1, 1] and
             obj.get("verticalFov", PIN["verticalFov"]) == PIN["verticalFov"] and
             not obj.get("edition"), "placement or edition")
    for key in ("glb", "collision", "blend"):
        _read(source / item[key], PIN[key])
    checks, mask = docs["checks"], docs["suppression"]
    _require(mask["source"] == checks["base"] == REVISION and
             mask["feature"] == checks["feature"] == item["feature"] == "128848219", "lineage")
    manifests = {k: _read(stream / k, digest) for k, digest in MANIFESTS.items()}
    east = json.loads(manifests["East/index.json"])
    quarters = {}
    for cell, ground in (("q04", PIN["terrain"]), ("q05", PIN["neighbors"]["Q05"])):
        terrain = checks["inputs"][cell]
        raw = manifests[f"quarters/{cell}_override.json"]
        # The source pack predates the LF checkout rule for Q04.
        historical = raw.replace(b"\n", b"\r\n") if cell == "q04" else raw
        _require(_sha(historical) == terrain["manifest_sha256"] and
                 ground == terrain["sha256"], f"{cell} terrain lineage")
        _read(stream / "quarters" / terrain["cache"], ground)
        quarters[cell] = json.loads(raw)
    _require(east["held"].count(128848219) == 1 and
             all(x["way"] != 128848219 for x in east["sites"]) and
             quarters["q04"]["house_ids"].count(128848219) == 1 and
             128848219 not in quarters["q05"]["house_ids"], "ownership")
    caches = checks["neighbors"]["static_caches"]
    buffers = {key: _read(stream / key, info["sha256"]) for key, info in caches.items()}
    return mask["variants"], buffers, {"East": east["parts"], "quarters": quarters["q04"]["modules"]}


def prepare(source, obj, pin, *, stream=STREAM):
    """Validate both variants. Return (retained rows, filename -> bytes) without writing."""
    rules, buffers, modules = _inputs(Path(source), obj, pin, Path(stream))
    rows, files = [], {}
    for name in NAMES:
        selections = {}
        for layer in ("quarters", "East"):
            key = layer + "/" + name
            module, = [m for m in modules[layer] if m["cache"] == name]
            rule = rules[key]
            _require(_sha(buffers[key]) == rule["sha256"], key)
            vertices, groups, selections[layer] = _split(buffers[key], module, rule)
        _require(selections["quarters"] == selections["East"], f"variant mismatch {name}")
        # All materials in these two pinned East caches are solid per
        # TavdaQuarterMesh.Solid, including q04_glass and q04_trim.
        before = module["triangles"]
        after = sum(len(tri) for _, tri in groups.values())
        _require([before-after, before-after] == PIN["cuts"][name], f"cuts {name}")
        filename = ID + "-" + name
        files[filename] = _encode(vertices, groups)
        _require(_sha(files[filename]) == OUTPUT[name], f"unexpected remainder {name}")
        rows.append(dict(target="Q04/East studies/Retained " + name, file=filename,
                         origin=ORIGIN.copy(), source=rule["sha256"], sha256=OUTPUT[name],
                         triangles=after, physical=after, previousFaces=before, previousSolid=before))
    return rows, files


def parts(source, obj, pin, *, stream=STREAM, output=None):
    """Stage both retained parts and deterministic Unity metadata. Return obj['retained']."""
    rows, files = prepare(source, obj, pin, stream=stream)
    folder = Path(output) if output is not None else Path(stream) / "Details"
    folder.mkdir(parents=True, exist_ok=True)
    for name in list(files):
        uid = uuid.uuid5(uuid.NAMESPACE_URL, "tavda/Assets/StreamingAssets/Details/" + name).hex
        files[name + ".meta"] = (f"fileFormatVersion: 2\nguid: {uid}\nDefaultImporter:\n"
                                  "  externalObjects: {}\n  userData:\n  assetBundleName:\n"
                                  "  assetBundleVariant:\n").encode()
    # Immutable files. Reuse identical outputs and never replace a conflicting file.
    # HQ publishes the parcel manifest only after all four writes succeed.
    with ExitStack() as rollback:
        for name, data in files.items():
            dest = folder / name
            if dest.exists():
                _require(dest.read_bytes() == data, f"existing file differs {dest}")
                continue
            with dest.open("xb") as handle:
                rollback.callback(dest.unlink, missing_ok=True)
                handle.write(data)
            _require(dest.read_bytes() == data, f"write failed {dest}")
        rollback.pop_all()
    return rows
