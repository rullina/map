"""Edit the local positions of one baked TVD1 mesh from StreamingAssets/Details.

    python -B tools/school41/mesh.py export original.bytes new.csv
    python -B tools/school41/mesh.py import original.bytes edited.csv new.bytes

Keep the original next to its checkout JSON. Row 1 binds the vertex count,
whole binary SHA-256 and canonical shape SHA-256 (including material ranges).
Keep both header rows and zero-based IDs in order. Edit only x,y,z in local
Unity metres, with decimal points. Coincident vertices have separate IDs.

Only positions change. No normal, UV, bounds, collision, JSON or release pin
updates. Review seams, winding and bounds before integrating a candidate.
Both commands require a new output path. No Model16 source files are needed.
"""
import argparse
import csv
from decimal import Decimal, InvalidOperation
import hashlib
import json
import math
import os
from pathlib import Path
import struct


HEADER = struct.Struct("<4sIII")
VERTEX = struct.Struct("<6f4x2f")  # position, normal, skip RGBA bytes, UV
POSITION = struct.Struct("<3f")
INDEX = struct.Struct("<I")
COLUMNS = ["id", "x", "y", "z"]


def shapes(node, name):
    if isinstance(node, dict):
        if node.get("file") == name and "materials" in node:
            yield node
        for value in node.values():
            yield from shapes(value, name)
    elif isinstance(node, list):
        for value in node:
            yield from shapes(value, name)


def shape_hash(source, vertices, indices, materials, digest):
    # TavdaStudies.Attach gets submesh lengths and material bindings from JSON.
    matches = []
    for name in {source.stem + ".json", "fire59.json", "parcels.json", "index.json"}:
        path = source.with_name(name)
        if path.is_file():
            matches.extend(shapes(json.loads(path.read_bytes()), source.name))
    if len(matches) != 1:
        raise ValueError(f"{source.name}: expected one matching Details JSON shape")
    shape = matches[0]
    slots = shape["materials"]
    if (shape.get("vertices") != vertices or shape.get("triangles") != indices // 3
            or not isinstance(slots, list) or len(slots) != materials
            or shape.get("sha256", digest) != digest):
        raise ValueError("mesh differs from its JSON shape or pinned SHA-256")
    total = 0
    for slot in slots:
        count = slot.get("indices") if isinstance(slot, dict) else None
        if type(count) is not int or count < 3 or count % 3:
            raise ValueError("invalid material index count")
        total += count
    if total != indices:
        raise ValueError("material ranges do not cover the index buffer")
    canonical = json.dumps(shape, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(canonical.encode()).hexdigest()


def load(source):
    with source.open("rb") as stream:
        header = stream.read(HEADER.size)
        if len(header) != HEADER.size:
            raise ValueError("truncated TVD1 header")
        magic, n, ni, nm = HEADER.unpack(header)
        start = HEADER.size + n * VERTEX.size
        size = start + ni * INDEX.size
        if (magic != b"TVD1" or not 3 <= n <= 3_000_000 or not 3 <= ni <= 12_000_000
                or ni % 3 or not 1 <= nm <= 1024 or os.fstat(stream.fileno()).st_size != size):
            raise ValueError("invalid TVD1 header or byte count")
        data = bytearray(size)
        data[:HEADER.size] = header
        if stream.readinto(memoryview(data)[HEADER.size:]) != size - HEADER.size or stream.read(1):
            raise ValueError("TVD1 size changed during read")
    for vertex in VERTEX.iter_unpack(memoryview(data)[HEADER.size:start]):
        if not all(map(math.isfinite, vertex)):
            raise ValueError("non-finite TVD1 position, normal or UV")
    if any(i >= n for i, in INDEX.iter_unpack(memoryview(data)[start:])):
        raise ValueError("TVD1 index outside vertex buffer")
    digest = hashlib.sha256(data).hexdigest()
    return data, n, ["TVD1", str(n), digest, shape_hash(source, n, ni, nm, digest)]


def export_csv(source, target):
    data, n, identity = load(source)
    with target.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(identity)
        writer.writerow(COLUMNS)
        for i in range(n):
            xyz = POSITION.unpack_from(data, HEADER.size + i * VERTEX.size)
            # Nine significant digits preserve every finite binary32, including -0.
            writer.writerow([i, *(format(v, ".9g") for v in xyz)])


def coordinate(text):
    value = float(text)
    # Half the smallest binary32 subnormal rounds to zero. Binary64 may
    # already have lost a nonzero input, so check the original decimal.
    if not math.isfinite(value) or (abs(value) <= 2**-150 and not Decimal(text).is_zero()):
        raise ValueError("coordinate outside float32 range")
    return value


def import_csv(source, edited, target):
    data, n, identity = load(source)
    with edited.open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.reader(stream, strict=True)
        if next(rows, None) != identity or next(rows, None) != COLUMNS:
            raise ValueError("CSV header, count or source SHA-256 mismatch")
        for i in range(n):
            row = next(rows, None)
            if not row or len(row) != 4 or row[0] != str(i):
                raise ValueError(f"expected vertex {i} and three coordinates in order")
            try:
                POSITION.pack_into(data, HEADER.size + i * VERTEX.size, *map(coordinate, row[1:]))
            except (ValueError, OverflowError, InvalidOperation, struct.error) as error:
                raise ValueError(f"vertex {i}: invalid float32, overflow or underflow") from error
        if next(rows, None) is not None:
            raise ValueError("extra CSV row after last vertex")
    with target.open("xb") as stream:
        stream.write(data)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(required=True, dest="command")
    for name in ("export", "import"):
        command = commands.add_parser(name)
        command.add_argument("original", type=Path)
        if name == "import":
            command.add_argument("edited", type=Path)
        command.add_argument("target", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "export":
            export_csv(args.original, args.target)
        else:
            import_csv(args.original, args.edited, args.target)
    except (ValueError, OSError, csv.Error) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
