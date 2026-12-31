"""Read-only audit of active Desktop Details. Run from the repository root."""
import argparse
from collections import Counter, defaultdict
from hashlib import file_digest, sha256
from io import BytesIO
import json
from pathlib import Path
import re
import struct

import numpy as np
from PIL import Image

from integration import N2, PANE, VERGE, birch, verge, digest, parcel_pin, retained, snapshot, verify_inventory
from source_contracts import has_panes, read_sources, review

# District15/geometry.py bake, TavdaStudies.Attach. No OBJ axis conversion here.
VERTEX = np.dtype([("p", "<3f4"), ("n", "<3f4"), ("rgba", "4u1"), ("uv", "<2f4")])
# Measured at 308c627, grouped by mesh stem and material, not global allowances.
OPPOSED = {("T01-T001", "T01 hanging leaves"): 32,
           ("Q23-T01", "T01_branch"): 37, ("Q23-T01-LOD1", "T01_branch"): 22,
           ("Q23-T02", "T02_branch"): 6, ("Q23-T02-LOD1", "T02_branch"): 5}
LOWER = {"T02-E02", "T02-W01", "Q23-T01", "Q23-T02"}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def read(path):
    return json.loads(path.read_bytes())


def active(index, parcels, fire, specialists, pins, historical):
    """Resolve exactly the TVD1 routes, including switchable dates and lower LODs."""
    require(type(index["version"]) is int and index["version"] == 1, "index version")
    by_id = {p["id"]: p for p in specialists}
    keys = [x["key"] for x in index["objects"]]
    require(keys and len(keys) == len(set(keys)) == len(specialists) and set(keys) == set(by_id),
            "study inventory differs from specialists")
    for x in index["objects"]:
        key, mesh = x["key"], x["mesh"]
        pin = by_id[key]
        car = pin["owner"] in ("V01", "V02")
        require(x["kind"] == ("car" if car else "plant") and x["solid"] is car,
                f"{key} vehicle/plant collision policy")
        if "collision" in x:
            require(x["owner"] == "V01" and x["mode"] == "parking" and
                    key in {f"V01-{i:02d}" for i in range(1, 7)} and not mesh.get("lower"),
                    f"{key} unexpected visual override")
            yield key+"-visual", "car", mesh
            mesh = x["collision"]
        require(all(x[k] == pin[k] for k in ("owner", "epoch", "mode")) and
                mesh["source"] == pin["source_sha256"] and mesh["sha256"] == pin["sha256"],
                f"{key} specialist pin")
        yield key, "collision" if "collision" in x else x["kind"], mesh
        lower = mesh.get("lower")
        require(key not in LOWER or lower, f"{key} omitted lower LOD")
        if lower is not None:
            require(0 < lower["triangles"] < mesh["triangles"], f"{key} invalid lower LOD")
            yield key+"-LOD1", "lower", lower

    packs = [x["id"].partition("-")[0] for x in parcels["objects"]]
    require(packs and len(set(packs)) == len(packs) and set(packs) == set(pins), "parcel inventory")
    require((fire["id"], fire["cell"], fire["epoch"], fire["frame"], fire["replaces"]) ==
            ("K59-274846205", "Q02", "2019-06", 1, 274846205), "fire59 slot")
    for obj in parcels["objects"] + [fire]:
        key = obj["id"]
        pin = historical if obj is fire else parcel_pin(obj, pins)
        if obj is not fire and key.startswith("Q02-"):
            require((key, obj["epoch"], obj["frame"], obj["replaces"]) ==
                    ("Q02-274846201", "2024-06", 3, 274846201), "57 Kirova slot")
        visible = obj["glb"]
        solid = obj.get("collision")
        require(solid and solid["file"] != visible["file"] and solid["sha256"] != visible["sha256"],
                f"{key} missing or aliased collision")
        for slot in ("glb", "collision"):
            require(obj[slot]["source"] == pin[slot], f"{key} {slot} source")
            if obj is fire:
                require(obj[slot]["triangles"] == pin[slot+"_triangles"], f"{key} {slot} triangles")
        masks = ["K59 Leaf"] if obj is fire else pin.get("leaf_masks", [])
        for flag in ("cutoff", "leaf"):
            found = sorted(m["name"] for m in visible["materials"] if m[flag])
            require(found == sorted(masks), f"{key} {flag} masks {found}")
        if obj is fire:
            require(next(m["cutoff"] for m in visible["materials"] if m["leaf"]) == .46,
                    "K59 Leaf cutoff")
        if obj is fire or pin.get("geometry_only"):
            mats = solid["materials"]
            require(len(mats) == 1 and mats[0]["name"] == "Collision" and
                    not any(mats[0][k] for k in ("albedo", "normal", "cutoff", "leaf")),
                    f"{key} geometry-only collision")
        yield key, "visible", visible
        yield key+"-solid", "collision", solid


def material(m, named=False, grass=False):
    require(isinstance(m["name"], str) and m["name"], "empty material")
    for k in ("metallic", "rough", "cutoff"):
        require(type(m[k]) in (int, float) and 0 <= m[k] <= 1, f"{k} outside [0,1]")
    for k in ("both", "leaf"):
        require(type(m[k]) is bool, f"invalid {k}")
    for k in ("albedo", "normal"):
        require(isinstance(m[k], str) and (
                not m[k] or re.fullmatch("[a-f0-9]{24}[.]bytes", m[k]) or
                (grass and k == "albedo" and m[k] == "K57-verge-grass.bytes") or
                (named and m[k] in ("N2-bark.bytes", "N2-normal.bytes", "N2-sprays.bytes"))),
                f"invalid {k} path")
    if m["cutoff"] or (m["leaf"] and m["albedo"]):
        require(m["cutoff"] > .001 and m["leaf"] and m["both"] and m["albedo"],
                "mask needs double-sided leaf, albedo and cutoff above depth bypass")
    if m["leaf"]:
        require(m["both"], "one-sided leaf")


def triangles(vertices, faces, textured):
    opposed = flat = 0
    for start in range(0, len(faces), 65536):
        ids = faces[start:start+65536]
        a, b, c = vertices["p"][ids].transpose(1, 0, 2)
        cross = np.cross(b-a, c-a)
        area = np.linalg.norm(cross, axis=1)
        require((area > 1e-12).all(), "serialized degenerate triangle")
        dot = np.sum(cross * vertices["n"][ids].sum(axis=1), axis=1)
        opposed += int(np.count_nonzero(dot < -.05 * area))
        if textured:
            a, b, c = vertices["uv"][ids].astype("f8").transpose(1, 0, 2)
            u, v = b-a, c-a
            flat += int(np.count_nonzero(u[:, 0]*v[:, 1] == u[:, 1]*v[:, 0]))
    return opposed, flat


def payload(raw, shape, collision=False):
    require(len(raw) >= 16, "truncated TVD1")
    tag, n, ni, nm = struct.unpack_from("<4sIII", raw)
    require(tag == b"TVD1" and 3 <= n <= 3000000 and 3 <= ni <= 12000000 and
            1 <= nm <= 1024 and len(raw) == 16+36*n+4*ni, "TVD1 layout or byte length")
    require(all(type(shape[k]) is int for k in ("vertices", "triangles", "opposed")) and
            (n, ni, nm) == (shape["vertices"], 3*shape["triangles"], len(shape["materials"])),
            "TVD1 manifest counts")
    vertices = np.frombuffer(raw, VERTEX, n, 16)
    ids = np.frombuffer(raw, "<u4", ni, 16+36*n)
    require(ids.max() < n, "index outside vertex buffer")
    require(all(np.isfinite(vertices[k]).all() for k in ("p", "n", "uv")), "nonfinite vertex")
    require(np.all(vertices["rgba"][:, 3] == 255), "unexpected vertex alpha")
    require(np.all(np.abs(np.linalg.norm(vertices["n"], axis=1)-1) < 1e-5), "non-unit normal")
    require(np.array_equal(vertices["p"].min(axis=0), shape["low"]) and
            np.array_equal(vertices["p"].max(axis=0), shape["high"]), "bounds mismatch")
    start, rows = 0, []
    for i, m in enumerate(shape["materials"]):
        count = m["indices"]
        require(type(count) is int and count >= 3 and count % 3 == 0 and start+count <= ni,
                f"batch {i} invalid index range")
        try:
            if not collision:
                material(m, shape.get("file") in ("N2-birch.bytes", "School-canopy.bytes", "Park-trees.bytes"),
                         shape.get("file") == "K57-verge.bytes")
            faces = ids[start:start+count].reshape(-1, 3)
            rows.append(triangles(vertices, faces, not collision and (m["albedo"] or m["normal"])))
        except ValueError as exc:
            raise ValueError(f"batch {i} {m['name']} {exc}") from exc
        start += count
    require(start == ni, "unclaimed indices")
    require(sum(o for o, _ in rows) == shape["opposed"], "winding differs from bake record")
    require(sha256(raw).hexdigest() == shape["sha256"], "TVD1 SHA-256 mismatch")
    return rows


def texture(raw):
    # geometry.GLB accepts JPEG as well as PNG. Verify the stream, then decode all pixels.
    with Image.open(BytesIO(raw), formats=("PNG", "JPEG")) as im:
        fmt, size, mode = im.format, im.size, im.mode
        require(mode in ("RGB", "RGBA"), f"unreviewed texture mode {mode}")
        if fmt == "PNG":
            require(raw[8:16] == b"\0\0\0\rIHDR" and raw[24:28] in
                    (b"\x08\x02\0\0", b"\x08\x06\0\0"), "unexpected PNG IHDR")
        im.verify()
    with Image.open(BytesIO(raw), formats=(fmt,)) as im:
        rgba = im.convert("RGBA")
        digest = sha256(struct.pack(">II", *size) + rgba.tobytes()).hexdigest()
        hist = rgba.getchannel("A").histogram() if mode == "RGBA" else None
    return fmt, size, mode, digest, hist


def coverage(hist, cutoff):
    require(hist is not None, "mask has no alpha channel")
    # clip discards negative values. Equality survives.
    keep = sum(n for i, n in enumerate(hist) if i / 255 >= cutoff)
    require(0 < keep < sum(hist), "mask passes all or no texels")
    return round(keep / sum(hist), 8)


def groups(mapping):
    return sorted(sorted(names) for names in mapping.values() if len(names) > 1)


def textures(folder, references, report):
    encoded, decoded = defaultdict(list), defaultdict(list)
    counts, formats, sizes, ranges = report["counts"], Counter(), {}, []
    for name, uses in sorted(references.items()):
        raw = (folder/name).read_bytes()
        full = sha256(raw).hexdigest()
        encoded[full].append(name)
        valid_name = full == (N2 | VERGE)[name] if name in (N2 | VERGE) else name == full[:24]+".bytes"
        if not valid_name:
            report["errors"].append(f"{name} content name mismatch")
        try:
            fmt, size, mode, digest, hist = texture(raw)
            decoded[digest].append(name)
            sizes[name] = size
            formats[fmt+" "+mode] += 1
            counts["texture_bytes"] += len(raw)
            counts["texture_files"] += 1
            counts["shared_files"] += int(len(uses) > 1)
            counts["reused_references"] += len(uses)-1
            roles = {role for role, _, _ in uses}
            for role in sorted(roles):
                counts[role+"_files"] += 1
            if len(roles) > 1:
                report["cross_role"].append(name)
            for role, loc, m in uses:
                if role == "albedo" and m["cutoff"]:
                    ratio = coverage(hist, m["cutoff"])
                    ranges.append(ratio)
                    report["masks"][loc] = [name, m["cutoff"], ratio]
        except (ValueError, SyntaxError, OSError, Image.DecompressionBombError) as exc:
            raise ValueError(f"{name} {uses[0][1]} {exc}") from exc
    for name, uses in sorted(references.items()):
        for role, loc, m in uses:
            if role == "normal" and m["albedo"] and sizes[name] != sizes[m["albedo"]]:
                report["different_dimensions"].append(loc)
    counts["duplicate_encodings"] = len(references)-len(encoded)
    unused = sorted(p.name for p in folder.glob("*.bytes") if p.name not in references)
    for name in unused:
        with (folder/name).open("rb") as f:
            encoded[file_digest(f, "sha256").hexdigest()].append(name)
    report.update(formats=formats, duplicate_bytes=groups(encoded), duplicate_pixels=groups(decoded),
                  unreferenced=unused,
                  mask_coverage_range=[min(ranges), max(ranges)] if ranges else [],
                  dimensions=sorted(set(sizes.values())))


def fingerprint(shape):
    # The TVD1 hash alone excludes the ordered material bindings in JSON.
    data = [shape["sha256"], shape["materials"]]
    return sha256(json.dumps(data, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def audit(root):
    details = root / "Assets/StreamingAssets/Details"
    counts, refs = Counter(zero_uv_mask_or_normal=0, opposed=0, zero_uv=0), defaultdict(list)
    files = read_sources(root)
    panes = has_panes(files)
    report = dict(counts=counts, errors=[], source_review=review(files), masks={}, panes={},
                  cross_role=[], different_dimensions=[], winding={}, zero_uv={}, collisions={})
    index = read(details/"index.json")
    objects = read(details/"parcels.json")
    pins = read(root/"docs/District16/sources.json")
    shapes = list(active(index, objects, read(details/"fire59.json"),
                         read(root/"docs/District15/specialists.json"), pins,
                         read(root/"docs/District18/fire-sources.json")))
    report["inspections"] = [o["id"] for o in objects["objects"]]
    report["pushkina_q01m"] = retained(details, objects["objects"], pins)
    tree = details/"N2-birch.json"
    if tree.is_file() or "TavdaN2Birch.cs" in files:
        require(tree.is_file() and "TavdaN2Birch.cs" in files, "incomplete N2 route")
        require(digest(details.parent/"Kirova/q02_green.bytes") == N2["q02_green.bytes"],
                "N2 original collider source changed")
        shapes.append(("N2-birch", "birch", birch(read(tree))))
    canopy = details/"School-canopy.json"
    if any(p["mode"] == "school" for p in index["parts"]):
        shape = read(canopy)
        # Match the sparse JsonUtility fields of this standalone shape.
        defaults = dict(normal="", albedo="", metallic=0, both=False, leaf=False, cutoff=0)
        shape["materials"] = [defaults | m for m in shape["materials"]]
        shape.update(opposed=0, sha256=digest(details/"School-canopy.bytes"))
        wood, leaves = shape["materials"]
        require(not wood["leaf"] and leaves["leaf"] and leaves["both"] and
                leaves["albedo"] == "N2-sprays.bytes" and leaves["cutoff"] > .001,
                "September foliage mask")
        shapes.append(("School-canopy", "plant", shape))
    park = details/"Park-trees.json"
    if park.exists() or "Park-trees.json" in files["TavdaStudies.cs"]:
        source = "".join(files["TavdaStudies.cs"].split())
        require(park.is_file() and '"Park-trees.json"' in source and
                "Attach(layer.transform,trees,false)" in source, "park canopy route")
        shape = read(park)
        bark, wood, sprays, frontage = shape["materials"]
        require(shape["origin"] == [-620,19,-780] and shape["opposed"] == 0 and
                bark["albedo"] == "N2-bark.bytes" and bark["normal"] == "N2-normal.bytes"
                and frontage["albedo"] == "63958ecbd7ba31f2900a0ac3.bytes" and
                frontage["normal"] == "012e92e343d33d9205a95b30.bytes" and not frontage["leaf"]
                and frontage["rough"] == .90 and frontage["indices"] == 17232
                and not bark["leaf"] and not wood["leaf"] and sprays["leaf"] and sprays["both"]
                and sprays["albedo"] == "N2-sprays.bytes" and sprays["cutoff"] > .001, "park tree bindings")
        shapes.append(("Park-trees","plant",shape))
    entrance = details/"Park-entrance.json"
    if entrance.is_file() or "Park-entrance.json" in files["TavdaStudies.cs"]:
        source = "".join(files["TavdaStudies.cs"].split())
        require(entrance.is_file() and '"Park-entrance.json"' in source and
                "Attach(park,entrance,false)" in source, "park entrance route")
        shape = read(entrance)
        require(shape["origin"] == [-628,20,-750] and shape["opposed"] == 0 and
                [m["name"] for m in shape["materials"]] ==
                ["Park enamel","Galvanized rail","Entrance concrete","Street paint","Park trim"],
                "park entrance bindings")
        shapes.append(("Park-entrance","visible",shape))
    strip = details/"K57-verge.json"
    if strip.is_file() or "TavdaVerge57.cs" in files:
        require(strip.is_file() and "TavdaVerge57.cs" in files, "incomplete 57 verge route")
        shapes.append(("K57-verge", "verge", verge(read(strip))))
    counts["expected_shapes"] = len(index["objects"]) + sum(
        bool(s["mesh"].get("lower")) for s in index["objects"]) + 2*(len(pins)+1) + int(tree.is_file()) + int(strip.is_file())
    counts["expected_shapes"] += sum("collision" in x for x in index["objects"]) + int(canopy.is_file()) + int(park.is_file())
    counts["expected_shapes"] += int(entrance.is_file())
    report["selected"] = {}
    baseline = read(Path(__file__).with_name("bindings_308c627.json"))
    current = {}
    seen = set()
    for key, role, shape in shapes:
        name = shape["file"]
        require(re.fullmatch(r"[\w.-]+[.]bytes", name) and name == key+".bytes" and
                name.casefold() not in seen, f"{key} invalid or duplicate file {name}")
        seen.add(name.casefold())
        current[name] = fingerprint(shape)
        report["selected"][name] = role
        collision = role == "collision"
        try:
            with np.errstate(over="raise", invalid="raise"):
                rows = payload((details/name).read_bytes(), shape, collision)
        except (ValueError, KeyError, FloatingPointError) as exc:
            raise ValueError(f"{name} {exc}") from exc
        counts[role+"_meshes"] += 1
        counts["vertices"] += shape["vertices"]
        counts["triangles"] += shape["triangles"]
        counts["meshes"] += 1
        if collision:
            report["collisions"][key] = shape["triangles"]
        elif role in ("plant", "lower"):
            counts["non_solid_study_meshes"] += 1
        opposed = Counter()
        for i, (m, (wrong, flat)) in enumerate(zip(shape["materials"], rows)):
            loc = f"{key}/{i} {m['name']}"
            n = m["indices"]//3
            lane = "collision" if collision else "render"
            counts[lane+"_triangles"] += n
            counts[lane+"_batches"] += 1
            if wrong:
                opposed[m["name"]] += wrong
                counts["opposed"] += wrong
                report["winding"][loc] = dict(opposed=wrong, triangles=n, both=m["both"])
            if collision:
                counts["ignored_textured_batches"] += int(bool(m["albedo"] or m["normal"]))
                continue
            if panes and m["name"] in PANE.get(key, ()):
                require(not (m["leaf"] or m["both"] or m["cutoff"]), f"{loc} pane flags")
                report["panes"][loc] = n
            if flat:
                report["zero_uv"][loc] = flat
                counts["zero_uv"] += flat
                counts["zero_uv_mask_or_normal"] += flat if m["cutoff"] or m["normal"] else 0
            counts["leaf_batches"] += int(m["leaf"])
            counts["two_sided_nonleaf"] += int(m["both"] and not m["leaf"])
            if m["cutoff"]:
                counts["masked_batches"] += 1
                counts["masked_triangles"] += n
            for channel in ("albedo", "normal"):
                if m[channel]:
                    counts[channel+"_references"] += 1
                    refs[m[channel]].append((channel, loc, m))
        for mat, count in opposed.items():
            limit = OPPOSED.get((key, mat), 0)
            if count > limit:
                report["errors"].append(f"{key}/{mat} opposed increased from {limit} to {count}")
    require(counts["meshes"] == len(current) == counts["expected_shapes"], "TVD1 coverage")
    if panes:
        require(len(report["panes"]) == 4 and
                {loc.partition("/")[0]+" "+loc.partition(" ")[2] for loc in report["panes"]} ==
                {k+" "+m for k, names in PANE.items() for m in names}, "pane selection")
    report["inventory"] = verify_inventory(details, set(current), index, report["pushkina_q01m"])
    report["inventory"]["unlisted_json"] = sorted(
        p.name for p in details.glob("*.json")
        if p.name not in ("index.json", "parcels.json", "N2-birch.json", "School-canopy.json", "Park-trees.json", "Park-entrance.json", "K57-verge.json", "fire59.json"))
    report["added_bindings"] = {name: current[name] for name in sorted(current.keys()-baseline.keys())}
    optional = read(Path(__file__).with_name("bindings_district19.json"))
    # District 19 inspections are optional. Compare measured additions only when selected.
    required = baseline | {k: v for k, v in optional.items() if k in current}
    # Re-baked terminal stair posts, unchanged iron and collision bindings.
    required["Q16-128848227.bytes"] = "50c067cbdf1f158d5a6905a192c083512aea3be34ede255c676b2d5886adc4ec"
    if park.is_file():
        required["Park-trees.bytes"] = "3497199b354f1214d917a5cb5dbe6473e944a4f33fed9efb252f5093678d0138"
    if entrance.is_file():
        # U42 gate seating and paint. All ordered bindings and collision data are unchanged.
        required["Park-entrance.bytes"] = "b6f2d32548edb2f349364e48d3424d71cae02f821724ed28074ad120733132d6"
    additions = read(Path(__file__).with_name("bindings_district20.json"))
    if "School-canopy.bytes" in current or any(
            name.endswith("-visual.bytes") and name.startswith("V01-") for name in current):
        required.update(additions)
    report["binding_review"] = sorted(k for k, v in required.items() if current.get(k) != v)
    report["new_unpinned"] = sorted(current.keys()-required.keys())
    textures(details/"Textures", refs, report)
    counts["texture_files_on_disk"] = len(refs)+len(report["unreferenced"])
    counts["distinct_active_bytes"] = counts["texture_files"]-counts["duplicate_encodings"]
    counts["distinct_active_pixels"] = counts["texture_files"]-sum(
        len(group)-1 for group in report["duplicate_pixels"])
    return report


def checked_run(root):
    before = snapshot(root)
    try:
        result = audit(root)
    except (OSError, KeyError, TypeError, ValueError, IndexError, ArithmeticError, struct.error) as exc:
        result = {"errors": [str(exc)]}
    after = snapshot(root)
    if before != after:
        return {"before": before, "after": after, "status": "retry",
                "errors": ["inputs changed during audit, discard this run"]}, 3
    result.update(before=before, after=after)
    if result["errors"]:
        return result | {"status": "invalid"}, 1
    pending = (result["source_review"] or result["binding_review"] or result["inventory"]["unlisted_json"] or
               result["inventory"]["unselected_tvd1"] or result["inventory"]["unknown"])
    return result | {"status": "review" if pending else "pass"}, 2 if pending else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="repository root")
    args = parser.parse_args()
    try:
        result, code = checked_run(args.root)
    except OSError as exc:
        result, code = {"status": "retry", "errors": [str(exc)]}, 3
    print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
