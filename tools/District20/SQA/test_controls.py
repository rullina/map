"""Exercise the entrance guard with in-memory edits to the known Q01 exports."""
import argparse
import io
import json
from pathlib import Path
import runpy
import struct
from unittest.mock import patch

import numpy as np


def mesh_groups(payload):
    _, _, vertex_count, group_count = struct.unpack_from("<4siii", payload)
    vertices = np.frombuffer(payload, "<f4", vertex_count * 6, 16).reshape(-1, 6)
    groups = {}
    cursor = 16 + vertex_count * 24
    for _ in range(group_count):
        size = payload[cursor]
        assert size < 128  # The pinned fixture uses short material names.
        cursor += 1
        material = bytes(payload[cursor:cursor + size]).decode()
        rgb = cursor + size
        count, = struct.unpack_from("<i", payload, rgb + 3)
        ids = np.frombuffer(payload, "<i4", count, rgb + 7).reshape(-1, 3)
        groups[material] = (rgb, ids)
        cursor = rgb + 7 + count * 4
    return vertices, groups


def run(root):
    checker = Path(__file__).with_name("check_entrance.py")
    sqa = runpy.run_path(str(checker), run_name="sqa")
    baseline = json.loads(checker.with_name("baseline.json").read_bytes())
    verify = sqa["verify"]
    shell = root / sqa["QUARTERS"] / "q01_g1_school1.bytes"
    manifest = json.loads((shell.parent / "q01_override.json").read_bytes())
    origin = next(row["origin_world"] for row in manifest["modules"] if row["cache"] == shell.name)
    original = Path.read_bytes
    fixture = original(shell)
    require = sqa["require"]
    details = root / "Assets/StreamingAssets/Details"
    index_path = details / "index.json"
    index = json.loads(original(index_path))
    vehicles = [entry for entry in index["objects"] if entry["owner"] == "V01" and entry["solid"]]
    split = [entry for entry in vehicles if "collision" in entry]
    require(vehicles and (not split or len(split) < len(vehicles)), "Expected legacy or mixed vehicle fixture")
    expected_files = {entry.get("collision", entry["mesh"])["file"] for entry in vehicles}
    vehicle_files = expected_files | {entry["mesh"]["file"] for entry in vehicles}
    vehicle_reads = set()

    def record_reads(path):
        if path.parent == details and path.name in vehicle_files:
            vehicle_reads.add(path.name)
        return original(path)

    with patch.object(Path, "read_bytes", record_reads), patch("sys.stdout", io.StringIO()):
        verify(root, baseline)
    require(vehicle_reads == expected_files, f"Unexpected vehicle mesh reads: {vehicle_reads}")
    print(f"PASS control: {len(split)} split and {len(vehicles) - len(split)} legacy vehicle collider reads")

    def control(label, change, expected=None):
        payload = bytearray(fixture)
        vertices, groups = mesh_groups(payload)
        change(payload, vertices, groups)

        def read(path):
            return bytes(payload) if path == shell else original(path)

        with patch.object(Path, "read_bytes", read), patch("sys.stdout", io.StringIO()):
            try:
                verify(root, baseline)
            except ValueError as error:
                require(expected is not None and expected in str(error), f"{label}: {error}")
            else:
                require(expected is None, f"{label}: wrongly accepted")
        print(f"PASS control: {label}")

    def visual(payload, _vertices, groups):
        payload[groups["school_door"][0]] ^= 255
        faces = groups["porch_concrete"][1]
        faces[:] = np.roll(faces[::-1], 1, axis=1)

    def tread(_payload, vertices, groups):
        faces = groups["porch_concrete"][1]
        top = np.all(np.abs(vertices[faces, 1] + origin[1] - 36.20424) < .001, axis=1)
        require(top.any(), "Second tread fixture missing")
        faces[top] = faces[top][:, ::-1]

    def gate(_payload, vertices, groups):
        ids = np.unique(groups["metal_fence_dark"][1])
        xyz = vertices[ids, :3] + origin
        near = np.linalg.norm(xyz[:, ::2] - [-1229.50, -316.46], axis=1) < 2.6
        vertices[ids[near], 0] += .02

    def obstruction(_payload, vertices, groups):
        face = groups["yellow_canopy"][1][0]
        vertices[face, :3] = np.array([
            [-1229.55, 36.8, -316.46], [-1229.45, 36.8, -316.46], [-1229.50, 37.0, -316.46],
        ]) - origin

    def material(payload, _vertices, groups):
        rgb, _ = groups["school_door"]
        payload[rgb - len("school_door"):rgb] = b"print_xxxxx"

    control("door tint and porch face reordering accepted", visual)
    control("reversed second tread rejected", tread, "Protected geometry changed: porch_and_steps")
    control("shifted gate rejected", gate, "Gate width")
    control("solid obstruction rejected", obstruction, "yellow_canopy within")
    control("solid door relabeled as visual-only rejected", material, "Missing a solid door")

    loader = root / sqa["RUNTIME"] / "TavdaQuarterMesh.cs"
    read_text = Path.read_text

    def changed_filter(path, *args, **kwargs):
        source = read_text(path, *args, **kwargs)
        return source.replace('name == "glass_s1"', 'name == "glass_ s1"') if path == loader else source

    with patch.object(Path, "read_text", changed_filter):
        try:
            verify(root, baseline)
        except ValueError as error:
            require("Runtime collider source changed" in str(error), str(error))
        else:
            raise ValueError("Changed runtime glass filter wrongly accepted")
    print("PASS control: runtime glass filter change rejected")

    helper = root / sqa["LEGACY"] / "check_school.py"
    old = 'mesh = entry["mesh"]'
    new = 'mesh = entry.get("collision", entry["mesh"])'
    helper_text = read_text(helper, encoding="utf-8-sig")

    def rejects(call, message):
        try:
            call()
        except ValueError as error:
            require(message in str(error), str(error))
        else:
            raise ValueError(f"Wrongly accepted case expected to fail with {message}")

    def changed_placement(path, *args, **kwargs):
        source = read_text(path, *args, **kwargs)
        if path != loader:
            return source
        return source.replace("go.transform.position = origin;", "go.transform.position = origin + Vector3.up;")

    def changed_format(path, *args, **kwargs):
        source = read_text(path, *args, **kwargs)
        if path != loader:
            return source
        return source.replace("indexFormat = format", "indexFormat = IndexFormat.UInt16").replace(
            "indexFormat = IndexFormat.UInt32", "indexFormat = IndexFormat.UInt16")

    for change in (changed_placement, changed_format):
        with patch.object(Path, "read_text", change):
            rejects(lambda: verify(root, baseline), "Runtime collider source changed")
        print("PASS control:", change.__name__, "rejected")

    if (root / sqa["RUNTIME"] / "SchoolLook.cs").is_file():
        study = root / sqa["RUNTIME"] / "TavdaStudies.cs"
        changes = [
            (study, "&& !solid && !collisionOnly", "&& !collisionOnly", "Study collider source"),
            (study, "SchoolAutoFinish.Install(near);", "near.SetActive(false);", "Study collider source"),
            (loader, "colliders && Solid(key)", "colliders || Solid(key)", "Runtime collider source"),
            (loader, "sharedMesh = collision;", "sharedMesh = mesh;", "Runtime collider source"),
        ]
        for target, before, after, expected in changes:
            require(before in read_text(target), f"Missing fixture {before}")

            def modified(path, *args, **kwargs):
                source = read_text(path, *args, **kwargs)
                return source.replace(before, after) if path == target else source

            with patch.object(Path, "read_text", modified):
                rejects(lambda: verify(root, baseline), expected)
            print("PASS control: guard rejected change to", before)

    def changed_helper(path, *args, **kwargs):
        if path != helper:
            return read_text(path, *args, **kwargs)
        return helper_text.replace(new, old) if new in helper_text else helper_text.replace(old, new)

    with patch.object(Path, "read_text", changed_helper):
        rejects(lambda: verify(root, baseline), "Study collider source does not match the pinned helper")
    print("PASS control: mismatched known helper and study loader rejected")

    def unknown_helper(path, *args, **kwargs):
        source = read_text(path, *args, **kwargs)
        return source + "\n# Unreviewed helper change\n" if path == helper else source

    with patch.object(Path, "read_text", unknown_helper):
        rejects(lambda: verify(root, baseline), "District 19 helper changed")
    print("PASS control: unknown helper rejected")

    def broken_vehicle(path):
        if path != index_path:
            return original(path)
        bad_index = json.loads(original(path))
        entry = next(entry for entry in bad_index["objects"] if entry["key"] == vehicles[0]["key"])
        if split:
            entry = next(entry for entry in bad_index["objects"] if "collision" in entry)
            del entry["collision"]
        else:
            entry["collision"] = entry["mesh"]
        return json.dumps(bad_index).encode()

    with patch.object(Path, "read_bytes", broken_vehicle):
        rejects(lambda: verify(root, baseline),
                "Missing original vehicle collider" if split else "Invalid split vehicle collider")
    print("PASS control: incompatible vehicle metadata rejected")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, type=Path, help="Known historical or current Tavda Map checkout")
    run(parser.parse_args().root)
