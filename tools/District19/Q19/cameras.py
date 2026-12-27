"""Validate the Model16 camera correction. Never edit or import the historical generator."""
import argparse
import difflib
import hashlib
import json
from pathlib import Path

import numpy as np

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("pack", type=Path)
parser.add_argument("asset", type=Path)
parser.add_argument("--write", action="store_true", help="create missing files in a separate staging directory")
args = parser.parse_args()
pack, asset = args.pack.resolve(), args.asset.resolve()
if not __debug__ or asset.is_relative_to(pack):
    raise ValueError("Enable assertions and keep outputs separate from the original pack")


def sha(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()


def output(name, data):
    path = asset/name
    if args.write and not path.exists():
        asset.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as stream:
            stream.write(data)
    assert path.read_bytes() == data, name


def xyz(local, origin):
    x, y, z = local
    return origin+[x, z, -y]


def bake(v, dtype):
    p = np.array([v], dtype=dtype)
    p[:, :2] = (p[:, :2]@rotation)*[1, -1]
    return p.round(7)[0]


inputs = {f: sha(pack/f) for f in ("generate.py", "build.py", "layout.json", "placement.json",
                                   "views.json", "previews/overhead.jpg", "previews/garden.jpg")}
assert inputs["generate.py"] == "a0abadc2b68fdc33ea752c7595a4954588f62c6cff492f30c606589bd9cae472"
assert inputs["build.py"] == "2c7283ed19a94cb5e2434d5d8d77459540f093e94f96ba04d0be1830a6318885"
assert inputs["views.json"] == "8ca47ea6420394cea46ad49e18ad3f2e39f07926c4079e4777919daa9192a7c8"
src = (pack/"generate.py").read_text(encoding="utf8")
old = " p=np.array(v);p[:,:2]=(p[:,:2]@A)*[1,-1];return p.round(7).tolist()"
assert src.count(old) == 1
fixed = src.replace(old, old.replace("np.array(v)", "np.array(v,dtype=float)"))
compile(fixed, "generate.py", "exec")
patch = difflib.unified_diff(src.splitlines(True), fixed.splitlines(True), "a/generate.py", "b/generate.py")

views = json.loads((pack/"views.json").read_bytes())
item, = json.loads((pack/"placement.json").read_bytes())["objects"]
assert item["id"] == "Q19-129703213" and item["status"] == "hold"
assert views["front"]["world_eye"] == item["front_eye"] and views["front"]["world_target"] == item["target"]
origin = np.array(item["world_xyz"])
rotation = np.array(json.loads((pack/"layout.json").read_bytes())["rotation"])
integer_inputs = {("overhead", "camera"): (0, -6, 72), ("overhead", "target"): (0, -6, 0),
                  ("garden", "camera"): (22, -30, 22)}
changes = {}
errors = []
for name, row in views.items():
    for field, key in (("camera", "world_eye"), ("target", "world_target")):
        archived = xyz(row[field], origin)
        declared = np.array(row[key])
        err = np.linalg.norm(archived-declared)
        dx, dy, dz = declared-origin
        original = integer_inputs.get((name, field), (*([dx, dz]@rotation.T), dy))
        assert np.array_equal(bake(original, None), row[field])
        new = bake(original, float)
        assert np.array_equal(new, np.round([dx, -dz, dy], 7))
        residual = np.linalg.norm(xyz(new, origin)-declared)
        errors.append(residual)
        if (name, field) in integer_inputs:
            assert err > 1
            changes.setdefault(name, {})[field] = dict(archived_world=archived.tolist(),
                declared_world=row[key], old_error_m=float(err), corrected_local=new.tolist(),
                new_error_m=float(residual))
            row[field] = new.tolist()
        else:
            assert err < 1e-7 and np.array_equal(new, row[field])

assert len(errors) == 16 and max(errors) < 1e-7 and sum(map(len, changes.values())) == 3
report = dict(id=item["id"], status="hold", scope="Blender preview coordinates only",
              inputs_sha256=inputs, changed=changes, unchanged_vectors=13, max_error_m=float(max(errors)),
              world_records_changed=0, runtime_camera_correction=None, new_renders=False)
output("generate.patch", "".join(patch).encode())
for name, obj in (("views", views), ("corrections", report)):
    output(name+".json", (json.dumps(obj, indent=2)+"\n").encode())
print("PASS Q19 preview coordinates", max(errors), "m maximum round-trip error")
