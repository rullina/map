"""Validate one closed school car body, including its opaque glazing, per TVD1 mesh."""

import argparse
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import struct

import numpy as np


HEADER = struct.Struct("<4siii")
VERTEX = np.dtype([("position", "<f4", 3), ("normal", "<f4", 3),
                   ("color", "u1", 4), ("uv", "<f4", 2)])
GLAZING = {"V01_glazing"}
EXCLUDED = {"V01_rubber", "V01_unresolved_disc"}
EPSILON = 1e-12


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_mesh(data, mesh):
    """Decode the same vertex stride and material ranges as TavdaStudies.Attach."""
    require(len(data) >= HEADER.size, "truncated TVD1 header")
    magic, vertices, indices, batches = HEADER.unpack_from(data)
    materials = mesh["materials"]
    require(magic == b"TVD1" and 3 <= vertices <= 3_000_000
            and 3 <= indices <= 12_000_000 and indices % 3 == 0
            and 1 <= batches <= 1024, "invalid TVD1 header")
    require((vertices, indices // 3, batches)
            == (mesh["vertices"], mesh["triangles"], len(materials)),
            "TVD1 counts disagree with manifest")
    offset = HEADER.size + VERTEX.itemsize * vertices
    require(len(data) == offset + 4 * indices, "invalid TVD1 byte count")
    digest = sha256(data).hexdigest()
    require(not mesh.get("sha256") or mesh["sha256"] == digest, "TVD1 digest mismatch")
    buf = np.frombuffer(data, dtype=VERTEX, count=vertices, offset=HEADER.size)
    faces = np.frombuffer(data, dtype="<u4", offset=offset).reshape(-1, 3)
    require(int(faces.max()) < vertices, "TVD1 index outside vertex buffer")
    counts = [mat["indices"] for mat in materials]
    require(all(type(n) is int and n >= 3 and n % 3 == 0 for n in counts)
            and sum(counts) == indices, "invalid material index ranges")
    return buf, faces, materials, [n // 3 for n in counts], digest


def edge_topology(ids):
    """Connect triangles through full geometric edges, including material seams."""
    edges = defaultdict(list)
    for face, (a, b, c) in enumerate(ids.tolist()):
        for begin, end in ((a, b), (b, c), (c, a)):
            edge = (min(begin, end), max(begin, end))
            edges[edge].append((face, begin < end))

    neighbors = [[] for _ in ids]
    boundary = nonmanifold = conflicts = 0
    for uses in edges.values():
        first, forward = uses[0]
        for face, _ in uses[1:]:
            neighbors[first].append(face)
            neighbors[face].append(first)
        boundary += len(uses) == 1
        nonmanifold += len(uses) > 2
        conflicts += len(uses) == 2 and forward == uses[1][1]

    components = []
    unseen = set(range(len(ids)))
    for seed in range(len(ids)):
        if seed not in unseen:
            continue
        unseen.remove(seed)
        pending = [seed]
        component = []
        while pending:
            face = pending.pop()
            component.append(face)
            for neighbor in neighbors[face]:
                if neighbor in unseen:
                    unseen.remove(neighbor)
                    pending.append(neighbor)
        components.append(component)
    return components, boundary, nonmanifold, conflicts


def check_body(data, mesh, glazing=GLAZING, excluded=EXCLUDED):
    """Return metrics and issue codes for a TVD1 body and its FieldSurface metadata."""
    require(glazing and not glazing & excluded, "glazing roles must be included in the body")
    buf, faces, materials, counts, digest = read_mesh(data, mesh)
    issues = []

    def flag(condition, code):
        if condition:
            issues.append(code)

    names = [mat["name"] for mat in materials]
    selected = np.repeat([name not in excluded for name in names], counts)
    window = np.repeat([name in glazing for name in names], counts)[selected]
    glass = [mat for mat in materials if mat["name"] in glazing]
    flag(bool(glazing - set(names)), "missing_glazing_material")
    # FieldSurface clips texture alpha against cutoff. Zero disables clipping.
    # Enforce the current opaque, non-leaf, back-face-culled glazing contract.
    flag(any(mat.get("cutoff", 0) != 0 for mat in glass), "glazing_cutout")
    flag(any(mat.get("both", False) or mat.get("leaf", False) for mat in glass),
         "glazing_surface_flags")
    body_faces = faces[selected]
    require(len(body_faces) > 0, "no body triangles selected")
    triangles = buf["position"][body_faces].astype(float)
    normals = buf["normal"][body_faces].astype(float)
    require(np.isfinite(triangles).all() and np.isfinite(normals).all(),
            "non-finite body positions or normals")

    # TVD1 car export duplicates vertices per corner. Weld exact float32 positions
    # across paint, glazing and lower-body batches. Small real gaps stay visible.
    _, welded = np.unique(triangles.reshape(-1, 3), axis=0, return_inverse=True)
    ids = welded.reshape(-1, 3)
    a, b, c = triangles.transpose(1, 0, 2)
    cross = np.cross(b - a, c - a)
    area2 = np.linalg.norm(cross, axis=1)
    flag((area2 <= EPSILON).any(), "degenerate_face")
    flag(len(np.unique(np.sort(ids, axis=1), axis=0)) != len(ids), "duplicate_face")
    length = np.linalg.norm(normals, axis=2)
    dot = np.einsum("ij,ikj->ik", cross, normals)
    opposed = (dot < -1e-4 * area2[:, None] * length).any(axis=1)
    flag(opposed.any(), "opposed_normal")
    flag((length <= EPSILON).any(), "zero_normal")

    components, boundary, nonmanifold, conflicts = edge_topology(ids)
    flag(len(components) != 1, "disconnected_shell")
    flag(boundary != 0, "open_shell")
    flag(nonmanifold != 0, "nonmanifold_edge")
    flag(conflicts != 0, "inconsistent_winding")
    volumes = None
    if not (boundary or nonmanifold or conflicts or "degenerate_face" in issues
            or "duplicate_face" in issues):
        volumes = []
        for component in components:
            shell = triangles[component]
            a, b, c = (shell - shell[0, 0]).transpose(1, 0, 2)
            volumes.append(float(np.einsum("ij,ij->", a, np.cross(b, c)) / 6))
        flag(any(volume < -EPSILON for volume in volumes), "inward_shell")
        flag(any(abs(volume) <= EPSILON for volume in volumes), "zero_volume_shell")

    return dict(sha256=digest, issues=issues, body_triangles=len(body_faces),
                glazing_triangles=int(window.sum()), excluded_triangles=int((~selected).sum()),
                components=[len(component) for component in components],
                boundary_edges=boundary, nonmanifold_edges=nonmanifold,
                winding_conflicts=conflicts, opposed_faces=int(opposed.sum()),
                glazing_opposed_faces=int(opposed[window].sum()), signed_volumes_m3=volumes)


def run(index_path, owner, glazing, excluded, keys):
    raw = index_path.read_bytes()
    objects = [obj for obj in json.loads(raw)["objects"] if obj["owner"] == owner]
    require(objects, f"no objects for owner {owner}")
    available = {obj["key"] for obj in objects}
    require(len(available) == len(objects), f"duplicate object key for owner {owner}")
    require(not (set(keys) - available), f"unknown keys: {sorted(set(keys) - available)}")
    reports = {}
    for obj in sorted(objects, key=lambda record: record["key"]):
        if keys and obj["key"] not in keys:
            continue
        mesh = obj["mesh"]
        file = mesh["file"]
        require(Path(file).name == file and file.endswith(".bytes"), "invalid TVD1 filename")
        try:
            report = check_body(index_path.with_name(file).read_bytes(), mesh, glazing, excluded)
        except (OSError, ValueError, TypeError, KeyError) as exc:
            report = dict(issues=["invalid_mesh"], error=str(exc))
        reports[obj["key"]] = dict(mode=obj["mode"], epoch=obj["epoch"], **report)
    return dict(index_sha256=sha256(raw).hexdigest(), objects=reports)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("index", type=Path, help="runtime Details/index.json")
    parser.add_argument("--owner", default="V01")
    parser.add_argument("--key", action="append", default=[], help="limit to a named object")
    parser.add_argument("--glazing", action="append", help="replace default glazing material names")
    parser.add_argument("--exclude", action="append", help="replace default excluded material names")
    args = parser.parse_args()
    try:
        report = run(args.index, args.owner, set(args.glazing or GLAZING),
                     set(args.exclude or EXCLUDED), args.key)
    except (OSError, ValueError, TypeError, KeyError) as exc:
        parser.exit(2, f"Invalid input: {exc}\n")
    print(json.dumps(report, indent=2))
    return int(any(record["issues"] for record in report["objects"].values()))


if __name__ == "__main__":
    raise SystemExit(main())
