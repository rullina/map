"""Pack the nine desktop inspectors from the Tavda Unity streaming cache.

Run with Python 3.10+ and NumPy. Copy the contents of dist/ beside the HTML.
"""

import argparse
import base64
import gzip
import hashlib
import json
from pathlib import Path
import re
import struct

import numpy as np

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[2]
DETAILS = PROJECT / "Assets/StreamingAssets/Details"
PARCELS = {
    "fire59": "K59-274846205",
    "house57": "Q02-274846201",
    "lenina57": "Q18-129302144",
    "gorkogo92a": "Q36-144903977",
    "lenina48": "Q16-128848227",
    "kirova107": "Q33-128818913",
    "lenina77": "Q35-129401382",
}
OBJECTS = {
    "motorcycle": ("V02-274846201-201906-M01", "Motorcycle with sidecar", "Q02"),
    "tree": ("T01-T001", "School gate tree", "Q01"),
}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def compact(obj):
    return json.dumps(obj, allow_nan=False, separators=(",", ":"))


def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"Duplicate key: {key}")
        result[key] = value
    return result


def read(path):
    return json.loads(path.read_bytes(), object_pairs_hook=unique)


def property_record(key, lot):
    meta = {
        "sourceId": lot["id"], "title": lot["address"], "cell": lot["cell"],
        "epoch": lot["epoch"], "xyz": lot["world_xyz"], "kind": "property",
    }
    if lot.get("edition"):
        meta["edition"] = lot["edition"]
    return key, lot["glb"], lot, meta


def records(root):
    lots = [read(root / "fire59.json"), *read(root / "parcels.json")["objects"]]
    lots = unique((lot["id"], lot) for lot in lots)
    studies = unique((s["key"], s) for s in read(root / "index.json")["objects"])

    for key, source in PARCELS.items():
        yield property_record(key, lots[source])
    for key, (source, title, cell) in OBJECTS.items():
        study = studies[source]
        yield key, study["mesh"], study, {
            "sourceId": source, "title": title, "cell": cell, "epoch": study["epoch"],
            "xyz": study["origin"], "yaw": study["yaw"], "kind": key,
        }


def inspect_frame(key, raw, n, record, meta):
    # The Unity map pass reflects the camera horizontally. With +Z toward
    # the viewer its displayed right is +X, exactly as in Three.js.
    if meta["kind"] == "property":
        front = np.subtract(record["front_eye"], record["target"], dtype=float)[[0, 2]]
        require(np.isfinite(front).all() and np.any(front), f"Invalid front: {key}")
        front /= np.linalg.norm(front)
    else:
        # Lens at local z=-0.68, rear reflector at z=+0.96. Tree has no front.
        front = (0.0, -1.0 if key == "motorcycle" else 1.0)
    x, z = front
    axes = np.array([[z, 0, -x], [0, 1, 0], [x, 0, z]])
    vertices = np.frombuffer(raw, "<f4", 9*n, 16).reshape(n, 9)
    require(np.isfinite(vertices[:, :6]).all() and np.isfinite(vertices[:, 7:]).all(), key)
    points = vertices[:, :3] @ axes.T
    lo, hi = points.min(0), points.max(0)
    center = (lo + hi) * 0.5
    center[1] = lo[1]
    meta.update(size=(hi-lo).tolist(), front=list(front), center=center.tolist())
    if meta["kind"] == "property":
        for name, field in [("cameraEye", "front_eye"), ("cameraTarget", "target")]:
            point = np.subtract(record[field], meta["xyz"])
            meta[name] = (axes @ point - center).tolist()
        meta["fov"] = record.get("verticalFov", 46)
        require(0 < meta["fov"] < 180, f"Invalid vertical FOV: {key}")


def packed_mesh(root, key, mesh, record, meta):
    require(re.fullmatch(r"[A-Za-z][A-Za-z0-9]*", key), key)
    require(re.fullmatch(r"[A-Z0-9]+(?:-[A-Z0-9]+)+", meta["sourceId"]), key)
    require(mesh["file"] == meta["sourceId"] + ".bytes", key)
    if meta["kind"] == "property":
        require(mesh["degenerate"] == mesh["opposed"] == 0, f"Invalid triangles: {key}")
    raw = (root / mesh["file"]).read_bytes()
    require(hashlib.sha256(raw).hexdigest() == mesh["sha256"], mesh["file"])
    magic, n, count, nm = struct.unpack_from("<4sIII", raw)
    mats = mesh["materials"]
    require((magic, n, count, nm) == (b"TVD1", mesh["vertices"], 3*mesh["triangles"], len(mats)), key)
    require(len(raw) == 16 + 36*n + 4*count, key)
    require(sum(m["indices"] for m in mats) == count, key)
    require(all(m["indices"] >= 3 and m["indices"] % 3 == 0 for m in mats), key)
    require(all(not m["cutoff"] or m["albedo"] for m in mats), key)
    meta.update(vertices=n, triangles=count//3, materials=nm, sha256=mesh["sha256"],
                masks=sum(bool(m["cutoff"]) for m in mats))
    inspect_frame(key, raw, n, record, meta)

    # Reversible byte-column differences improve gzip without quantization.
    v = np.frombuffer(raw, "u1", 36*n, 16).reshape(n, 36)
    i = np.frombuffer(raw, "<u4", count, 16+36*n)
    require(i.max() < n, key)
    dv = np.diff(v, axis=0, prepend=np.zeros((1, 36), dtype="u1"))
    di = np.diff(i, prepend=np.uint32(0)).view("u1").reshape(-1, 4)
    return raw[:16] + dv.T.tobytes() + di.T.tobytes()


def payload_parts(root, key, mesh, record, meta):
    body = bytearray(packed_mesh(root, key, mesh, record, meta))
    images = {}
    masked = {m["albedo"] for m in mesh["materials"] if m["cutoff"]}
    for mat in mesh["materials"]:
        for channel in ("albedo", "normal"):
            name = mat[channel]
            if not name or name in images:
                continue
            require(re.fullmatch(r"[a-f0-9]{24}\.bytes", name), name)
            image = (root / "Textures" / name).read_bytes()
            png = image.startswith(b"\x89PNG\r\n\x1a\n")
            jpeg = image.startswith(b"\xff\xd8\xff") and image.endswith(b"\xff\xd9")
            require(png or (jpeg and name not in masked), name)
            require(hashlib.sha256(image).hexdigest()[:24] == name[:24], name)
            images[name] = [len(body), len(image)]
            body.extend(image)
    meta["textures"] = len(images)
    info = compact({"id": key, "materials": mesh["materials"], "images": images})
    return info, body


def payload(root, key, mesh, record, meta):
    info, body = payload_parts(root, key, mesh, record, meta)
    binary = base64.b64encode(gzip.compress(body, compresslevel=7, mtime=0))
    return b"document.currentScript.tavda = [" + info.encode() + b',"' + binary + b'"];\n'


def build(root, output):
    models = output / "models"
    models.mkdir(parents=True, exist_ok=True)
    index = {}
    total = 0
    for key, mesh, record, meta in records(root):
        data = payload(root, key, mesh, record, meta)
        (models / (key + ".js")).write_bytes(data)
        index[key] = meta
        total += len(data)
        print(f"{key:12} {meta['triangles']:7} triangles  {meta['textures']:3} PNGs  {len(data)/2**20:6.2f} MiB", flush=True)
    js = (HERE / "models.template.js").read_text(encoding="utf-8")
    require(js.count("/*CATALOG*/{}") == 1, "Invalid catalog template")
    loader = js.replace("/*CATALOG*/{}", compact(index)).encode()
    total += len(loader)
    (output / "models.js").write_bytes(loader)
    print(f"{len(index)} models, {total:,} bytes ({total/2**20:.2f} MiB)")
    require(total <= 153 * 2**20, "Bundle exceeds 153 MiB")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--details", type=Path, default=DETAILS)
    parser.add_argument("--out", type=Path, default=HERE / "dist")
    args = parser.parse_args()
    build(args.details, args.out)
