"""Edit SchoolBlocks.cs facade sectors losslessly with Python 3.12.

Run from the repository root with new output names.
  python -B tools/school41/blocks.py unpack Assets/StreamingAssets/school40/blocks.bin sectors
  python -B tools/school41/blocks.py pack sectors candidate.bin

index.csv records the order and counts. Each sector-NNN.csv contains, in order,
  v,x,y,z,nx,ny,nz,r,g,b,a,u,v,u2,v2   vertex in district metres, RGBA bytes
  f,i,j,k                              zero-based triangle indices
  c,x0,y0,z0,x1,y1,z1,x2,y2,z2        independent wall collision triangle

Keep the index for edits that preserve counts. Update it explicitly for topology
changes. Maintain triangle winding and edit collision coordinates separately.
Use a text editor that preserves decimal precision. The tool checks structure,
not visual alignment or walkability. Compare the rebuilt bytes before editing.
Review intentional changes in Unity and update the release inventory separately.
Keep docs/Q01/SCHOOL41_SOURCES.md with derived data.
"""
import argparse
import csv
from decimal import Decimal, InvalidOperation
import math
from pathlib import Path
import stat
import struct

FILE = struct.Struct("<4si")
SECTOR = struct.Struct("<4i")
VERTEX = struct.Struct("<6f4B4f")
FACE = struct.Struct("<3i")
WALL = struct.Struct("<9f")
INDEX = ["sector", "buildings", "vertices", "triangles", "wall_triangles"]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check_path(path, directory=False):
    info = path.lstat()
    kind = stat.S_ISDIR if directory else stat.S_ISREG
    require(kind(info.st_mode) and
            not getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT,
            f"Expected a regular {'directory' if directory else 'file'} at {path}")


def layout(counts):
    buildings, vertices, indices, supports = counts
    require(1 <= buildings <= 100 and 3 <= vertices <= 200000 and
            3 <= indices <= 500000 and 3 <= supports <= 90000 and
            indices % 3 == supports % 3 == 0, f"Invalid sector counts {counts}")
    return (("v", VERTEX, vertices), ("f", FACE, indices // 3), ("c", WALL, supports // 3))


def records(counts, data):
    start = 0
    for tag, fmt, count in layout(counts):
        end = start + count * fmt.size
        yield tag, fmt.iter_unpack(memoryview(data)[start:end])
        start = end
    require(len(data) == start, "Wrong sector length")


def validate(counts, data):
    low = [math.inf] * 3
    high = [-math.inf] * 3
    for tag, rows in records(counts, data):
        for row in rows:
            if tag == "f":
                require(min(row) >= 0 and max(row) < counts[1], "Vertex index out of range")
                continue
            require(all(map(math.isfinite, row)), "Non-finite coordinate")
            if tag == "v":
                for i in range(3):
                    low[i] = min(low[i], row[i])
                    high[i] = max(high[i], row[i])
    require(high[1] - low[1] >= 1 and high[0] - low[0] <= 350 and
            high[2] - low[2] <= 350 and low[1] >= 0 and high[1] <= 110,
            "Facade outside SchoolBlocks bounds")


def read_blocks(stream):
    def read(size):
        data = stream.read(size)
        require(len(data) == size, "Truncated blocks file")
        return data

    magic, count = FILE.unpack(read(FILE.size))
    require(magic == b"CQ40" and 1 <= count <= 200, "Invalid blocks header")
    for _ in range(count):
        counts = SECTOR.unpack(read(SECTOR.size))
        data = read(sum(fmt.size * n for _, fmt, n in layout(counts)))
        validate(counts, data)
        yield counts, data
    require(not stream.read(1), "Trailing sector bytes")


def write_csv(stream, counts, data):
    writer = csv.writer(stream, lineterminator="\n")
    for tag, rows in records(counts, data):
        writer.writerows((tag, *row) for row in rows)


def float32_input(text):
    value = float(text)
    # Binary32 rounds the midpoint between zero and its smallest subnormal to
    # zero. Check the original decimal in case binary64 already rounded it away.
    if abs(value) <= 2.0 ** -150:
        try:
            require(Decimal(text).is_zero(), "float32 underflow")
        except InvalidOperation as exc:
            raise ValueError("Invalid float32 exponent") from exc
    return value


def read_csv(stream, counts):
    reader = csv.reader(stream, strict=True)
    data = bytearray()
    for tag, fmt, count in layout(counts):
        for _ in range(count):
            row = next(reader, None)
            require(row and row[0] == tag, f"Expected {tag} record at line {reader.line_num}")
            fields = row[1:]
            if tag == "v":
                values = (*map(float32_input, fields[:6]), *map(int, fields[6:10]),
                          *map(float32_input, fields[10:]))
            else:
                values = map(int if tag == "f" else float32_input, fields)
            try:
                data.extend(fmt.pack(*values))
            except (struct.error, OverflowError) as exc:
                raise ValueError(f"Invalid {tag} record at line {reader.line_num}") from exc
    require(next(reader, None) is None, "Unexpected sector rows")
    validate(counts, data)
    return data


def filename(i):
    return f"sector-{i:03}.csv"


def unpack(source, destination):
    check_path(source)
    with source.open("rb") as stream:
        sectors = list(read_blocks(stream))
    destination.mkdir()
    with (destination / "index.csv").open("x", encoding="utf-8", newline="") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(INDEX)
        for i, (counts, data) in enumerate(sectors):
            b, v, n, s = counts
            writer.writerow((i, b, v, n // 3, s // 3))
            with (destination / filename(i)).open("x", encoding="utf-8", newline="") as sector:
                write_csv(sector, counts, data)
    return len(sectors)


def pack(source, destination):
    check_path(source, directory=True)
    index = source / "index.csv"
    check_path(index)
    require(source.resolve() != destination.parent.resolve(), "Keep output outside the sectors folder")
    counts = []
    with index.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        require(next(reader, None) == INDEX, "Invalid index header")
        for i, row in enumerate(reader):
            number, b, v, f, c = map(int, row)
            require(number == i and i < 200, "Invalid sector number or order")
            entry = (b, v, 3 * f, 3 * c)
            layout(entry)
            counts.append(entry)
    require(counts, "Empty index")
    paths = [source / filename(i) for i in range(len(counts))]
    require(set(source.iterdir()) == {index, *paths}, "Missing or unexpected sector files")
    sectors = []
    for path, entry in zip(paths, counts):
        check_path(path)
        with path.open(encoding="utf-8-sig", newline="") as stream:
            try:
                sectors.append(read_csv(stream, entry))
            except (ValueError, csv.Error) as exc:
                raise ValueError(f"{path.name} – {exc}") from exc
    with destination.open("xb") as out:
        out.write(FILE.pack(b"CQ40", len(sectors)))
        for entry, data in zip(counts, sectors):
            out.write(SECTOR.pack(*entry))
            out.write(data)
    return len(sectors)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("pack", "unpack"))
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    try:
        require(args.destination.name and ":" not in args.destination.name, "Invalid output name")
        if args.destination.exists() or args.destination.is_symlink():
            raise FileExistsError(args.destination)
        count = (pack if args.command == "pack" else unpack)(args.source, args.destination)
    except (OSError, ValueError, csv.Error) as exc:
        parser.error(str(exc))
    print(f"{count} sectors written to {args.destination}")


if __name__ == "__main__":
    main()
