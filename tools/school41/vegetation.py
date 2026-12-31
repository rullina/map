"""Join the released near vegetation or split an edited near.bin for review.

Use a fresh output directory outside Assets. Keep the first 12,892 bytes
and every plant's byte span intact. Little-endian plant data starts with
int32 2, then two batches. A batch contains int32 slot, vertex count and
index count, 12 float32 per vertex (XYZ, normal XYZ, UV, linear RGBA),
then uint32 triangle indices. The table and offsets are fixed by SchoolGroveLod.
"""
import argparse
from contextlib import ExitStack
import hashlib
from pathlib import Path
import struct

if __package__:
    from .check_release import COUNT, DIGEST, RECORD, ROOT, TOTAL, require
else:
    from check_release import COUNT, DIGEST, RECORD, ROOT, TOTAL, require


PARTS = tuple(f"near.{i}.bin" for i in range(4))
HEADER_SIZE = 4 + COUNT * RECORD.size
HEADER_SHA = "ed73ca793b7ae6b9f2b7632bdfec5346d5c8ed2af45c08c35e7e8d56b00c7c07"
PART_LIMIT = 46 * 1024**2
VERTEX = struct.Struct("<12f")


def check_plant(raw, kind, line):
    """Check batch layout and the vertex/index limits in SchoolGrove.ReadMesh."""
    require(raw[:4] == b"\x02\x00\x00\x00", f"Wrong mesh count at plant {line}")
    pos = 4
    for batch in range(2):
        require(pos + 12 <= len(raw), f"Missing mesh at plant {line}")
        slot, count, indices = struct.unpack_from("<iii", raw, pos)
        pos += 12
        stop = pos + count * VERTEX.size
        end = stop + 4 * indices
        require(slot == 2 * kind + batch and count >= 3 and indices >= 3 and
                indices % 3 == 0 and end <= len(raw), f"Bad mesh header at plant {line}")
        for x, y, z, nx, ny, nz, u, v, r, g, b, a in VERTEX.iter_unpack(raw[pos:stop]):
            if not (x*x + y*y + z*z < 1e6 and nx*nx + ny*ny + nz*nz < 4 and
                    u*u + v*v < 1e8 and r >= 0 and g >= 0 and b >= 0 and
                    r + g + b < 32 and 0 <= a <= 1):
                raise ValueError(f"Bad vertex at plant {line}")
        for index, in struct.iter_unpack("<I", raw[stop:end]):
            if index >= count:
                raise ValueError(f"Bad triangle index at plant {line}")
        pos = end
    require(pos == len(raw), f"Length mismatch at plant {line}")


def records(files):
    """Yield (release part, bytes) with at most one plant per read."""
    header = files[0].read(HEADER_SIZE)
    require(hashlib.sha256(header).hexdigest() == HEADER_SHA, "Wrong SchoolGroveLod table")
    rows = list(RECORD.iter_unpack(header[4:]))
    offsets = [row[-1] for row in rows] + [TOTAL]
    yield 0, header
    part = start = 0
    for row, end in zip(rows, offsets[1:]):
        line, kind, *_, offset = row
        if end - start > PART_LIMIT:
            part += 1
            start = offset
        src = files[part] if len(files) > 1 else files[0]
        raw = src.read(end - offset)
        require(len(raw) == end - offset, f"Truncated or split plant {line}")
        check_plant(memoryview(raw), kind, line)
        yield part, raw
    require(part == len(PARTS) - 1 and all(not f.read(1) for f in files),
            "Unexpected trailing data or part count")


def transfer(inputs, outputs):
    digest = hashlib.sha256()
    for part, data in records(inputs):
        digest.update(data)
        outputs[part if len(outputs) > 1 else 0].write(data)
    result = digest.hexdigest()
    if len(inputs) > 1:
        require(result == DIGEST, "Input differs from the released vegetation")
    return result


def convert(mode, source, target):
    if mode == "unpack":
        inputs = [source / name for name in PARTS]
        require(set(source.glob("near*.bin")) == set(inputs), "Missing or stale near parts")
        names = ("near.bin",)
    else:
        inputs = [source]
        names = PARTS
    require(all(p.is_file() for p in inputs) and sum(p.stat().st_size for p in inputs) == TOTAL,
            "Wrong vegetation file size")
    require(not target.resolve().is_relative_to((ROOT / "Assets").resolve()),
            "Choose an output directory outside Assets")
    target.mkdir()
    created = []
    try:
        with ExitStack() as stack:
            readers = [stack.enter_context(p.open("rb")) for p in inputs]
            writers = []
            for name in names:
                path = target / name
                writers.append(stack.enter_context(path.open("xb")))
                created.append(path)
            return transfer(readers, writers)
    except BaseException:
        for path in created:
            path.unlink(missing_ok=True)
        target.rmdir()
        raise


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode", choices=("unpack", "pack"))
    cli.add_argument("source", type=Path, help="Released school40 directory (unpack) or edited near.bin (pack)")
    cli.add_argument("target", type=Path, help="New directory outside Assets")
    args = cli.parse_args()
    try:
        digest = convert(args.mode, args.source, args.target)
    except (OSError, ValueError) as exc:
        cli.error(str(exc))
    print(f"{COUNT} plants, {TOTAL} bytes, SHA-256 {digest}")
    if digest != DIGEST:
        print("Edited candidate only. Release checksums and Unity metadata remain unchanged.")


if __name__ == "__main__":
    main()
