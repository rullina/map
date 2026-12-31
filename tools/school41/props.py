"""Edit the three SchoolLook.Mount box streams through one UTF-8 CSV.

    python -B tools/school41/props.py export props.csv
    python -B tools/school41/props.py import props.csv new-folder

Coordinates are Unity world metres, sizes are full lengths before rotation,
and yaw is about +Y in degrees. RGB bytes have implicit alpha 255. Keep the
zero-based material ID and key paired. Indices start at 1 per part. To add or
remove rows, update indices and the repeated count for that part. Outputs
must be new. Import writes only these three files, never a Unity project.
"""
import argparse
import csv
from decimal import Decimal, InvalidOperation
import io
import math
from pathlib import Path
import struct

SOURCE = Path(__file__).resolve().parents[2] / "Assets/StreamingAssets/school40"
PARTS = ("q01_g1_school1", "q01_optional", "q01_floor_1")
MATERIALS = ("metal_pole", "porch_concrete", "in_wood", "in_wall")
HEADER = ("part,index,count,world_x_m,world_y_m,world_z_m,size_x_m,size_y_m,size_z_m,"
          "yaw_y_deg,r,g,b,material_id,material_key").split(",")
COUNT = struct.Struct("<i")
BOX = struct.Struct("<7f4B")
LIMIT = 1600
FLOAT32_MAX = float.fromhex("0x1.fffffep+127")


def validate(box):
    if not all(math.isfinite(value) for value in box[:7]):
        raise ValueError("expected finite float32 coordinates, sizes and yaw")
    if min(box[3:6]) <= 0:
        raise ValueError("sizes must be positive")
    if not 0 <= box[-1] < len(MATERIALS):
        raise ValueError("invalid material ID")
    # SchoolLook.Mount rotates half-sizes about Y, then adds the centre.
    # Projecting the three half-extents checks all eight corners at once.
    x, y, z, width, height, depth, yaw = box[:7]
    angle = math.radians(yaw)
    c, s = abs(math.cos(angle)), abs(math.sin(angle))
    if (abs(x) + (c*width + s*depth)/2 > FLOAT32_MAX or
            abs(y) + height/2 > FLOAT32_MAX or
            abs(z) + (s*width + c*depth)/2 > FLOAT32_MAX):
        raise ValueError("rotated box corner exceeds float32 range")


def decode(data):
    if len(data) < COUNT.size:
        raise ValueError("missing count")
    n, = COUNT.unpack_from(data)
    if not 1 <= n <= LIMIT or len(data) != COUNT.size + n * BOX.size:
        raise ValueError("invalid count or stream length")
    boxes = list(BOX.iter_unpack(data[COUNT.size:]))
    for box in boxes:
        validate(box)
    return boxes


def export_csv(source, target):
    text = io.StringIO(newline="")
    writer = csv.writer(text, lineterminator="\n")
    writer.writerow(HEADER)
    for part in PARTS:
        with (source / (part + ".bin")).open("rb") as stream:
            try:
                boxes = decode(stream.read(COUNT.size + LIMIT * BOX.size + 1))
            except ValueError as error:
                raise ValueError(f"{part}: {error}") from error
        for i, box in enumerate(boxes, 1):
            # Nine significant digits round-trip every finite IEEE binary32.
            writer.writerow([part, i, len(boxes), *(format(v, ".9g") for v in box[:7]),
                             *box[7:], MATERIALS[box[-1]]])
    with target.open("x", encoding="utf-8", newline="") as output:
        output.write(text.getvalue())


def integer(text, low, high):
    if text.isascii() and text.isdecimal():
        value = int(text)
        if low <= value <= high:
            return value
    raise ValueError(f"expected integer in {low}..{high}")


def encode(row):
    try:
        values = [Decimal(s) for s in row[3:10]]
    except InvalidOperation as error:
        raise ValueError("invalid coordinate, size or yaw") from error
    if not all(value.is_finite() for value in values):
        raise ValueError("expected finite coordinates, sizes and yaw")
    rgb = [integer(s, 0, 255) for s in row[10:13]]
    material = integer(row[13], 0, len(MATERIALS) - 1)
    if row[14] != MATERIALS[material]:
        raise ValueError("material ID and key disagree")
    try:
        packed = BOX.pack(*map(float, values), *rgb, material)
    except OverflowError as error:
        raise ValueError("float32 overflow") from error
    box = BOX.unpack(packed)
    validate(box)
    if any(value == 0 and not original.is_zero() for original, value in zip(values, box)):
        raise ValueError("float32 underflow")
    return packed


def read_csv(stream):
    reader = csv.reader(stream, strict=True)
    if next(reader, None) != HEADER:
        raise ValueError("unexpected CSV columns")
    counts = {}
    records = {part: [] for part in PARTS}
    for row in reader:
        try:
            if len(row) != len(HEADER) or row[0] not in records:
                raise ValueError("invalid columns or part")
            part = row[0]
            index = integer(row[1], 1, LIMIT)
            count = integer(row[2], 1, LIMIT)
            if count != counts.setdefault(part, count) or index != len(records[part]) + 1 or index > count:
                raise ValueError("inconsistent count or index")
            records[part].append(encode(row))
        except ValueError as error:
            raise ValueError(f"line {reader.line_num}: {error}") from error
    for part, boxes in records.items():
        if len(boxes) != counts.get(part):
            raise ValueError(f"{part}: missing or truncated records")
    return {part: COUNT.pack(len(boxes)) + b"".join(boxes) for part, boxes in records.items()}


def import_csv(source, target):
    with source.open(encoding="utf-8-sig", newline="") as stream:
        data = read_csv(stream)
    target.mkdir()
    for part, raw in data.items():
        with (target / (part + ".bin")).open("xb") as output:
            output.write(raw)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(required=True, dest="command")
    export = commands.add_parser("export", help="create a new CSV")
    export.add_argument("target", type=Path)
    export.add_argument("--source", type=Path, default=SOURCE, help="folder with the three .bin files")
    restore = commands.add_parser("import", help="create a new folder with three binary files")
    restore.add_argument("source", type=Path)
    restore.add_argument("target", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "export":
            export_csv(args.source, args.target)
        else:
            import_csv(args.source, args.target)
    except (ValueError, OSError, csv.Error) as error:
        parser.error(str(error))
    print(f"Created {args.target}")


if __name__ == "__main__":
    main()
