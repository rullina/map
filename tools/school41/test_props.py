"""Run with python -B tools/school41/test_props.py -v. No project writes."""
import csv
import hashlib
import io
import json
from pathlib import Path
import struct
import tempfile
import unittest

if __package__:
    from . import props
else:
    import props


class SchoolProps(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.csv = self.root / "props.csv"
        self.output = self.root / "restored"

    def test_real_streams(self):
        props.export_csv(props.SOURCE, self.csv)
        props.import_csv(self.csv, self.output)
        pins = json.loads(Path(__file__).with_name("payload.json").read_bytes())
        expected = {"q01_g1_school1": 334, "q01_optional": 216, "q01_floor_1": 300}
        self.assertEqual(set(self.output.iterdir()), {self.output / (p + ".bin") for p in expected})
        for part, count in expected.items():
            file = part + ".bin"
            data = (self.output / file).read_bytes()
            self.assertEqual(len(data), 4 + 32 * count)
            self.assertEqual(data, (props.SOURCE / file).read_bytes())
            self.assertEqual(hashlib.sha256(data).hexdigest(), pins["StreamingAssets/school40/" + file])
        with self.assertRaises(FileExistsError):
            props.export_csv(props.SOURCE, self.csv)
        with self.assertRaises(FileExistsError):
            props.import_csv(self.csv, self.output)

    def test_edit_world_size_rotation_color_and_material(self):
        props.export_csv(props.SOURCE, self.csv)
        with self.csv.open(newline="", encoding="utf-8") as source:
            rows = list(csv.reader(source))
        self.assertEqual(rows[0][3:10], ["world_x_m", "world_y_m", "world_z_m", "size_x_m",
                                         "size_y_m", "size_z_m", "yaw_y_deg"])
        for i, name in enumerate(("metal_pole", "porch_concrete", "in_wood", "in_wall")):
            rows[i + 1][3:] = [-1220, 40, -333, 2, 3, 4, -90, 0, 127, 255, i, name]
        with self.csv.open("w", encoding="utf-8-sig", newline="") as out:
            csv.writer(out).writerows(rows)
        props.import_csv(self.csv, self.output)
        result = (self.output / "q01_g1_school1.bin").read_bytes()
        for i in range(4):
            self.assertEqual(struct.unpack_from("<7f4B", result, 4 + 32 * i),
                             (-1220, 40, -333, 2, 3, 4, -90, 0, 127, 255, i))
        self.assertEqual(result[132:], (props.SOURCE / "q01_g1_school1.bin").read_bytes()[132:])

    def test_binary_limits(self):
        unit = struct.pack("<7f4B", -1200, 37, -330, 1, 2, 3, 0, 0, 0, 255, 3)
        one = struct.pack("<i", 1) + unit
        self.assertEqual(len(props.decode(struct.pack("<i", 1600) + unit * 1600)), 1600)
        for raw in (b"", one[:3], one[:-1], one + b"x", one[:-1] + b"\x04",
                    struct.pack("<i", 0), struct.pack("<i", -1), struct.pack("<i", 1601) + unit * 1601):
            with self.subTest(length=len(raw)), self.assertRaises(ValueError):
                props.decode(raw)
        for field in range(7):
            for value in (float("nan"), float("inf"), -float("inf")):
                bad = bytearray(one)
                struct.pack_into("<f", bad, 4 + 4 * field, value)
                with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                    props.decode(bad)
        for part in props.PARTS:
            (self.root / (part + ".bin")).write_bytes(one)
        (self.root / "q01_floor_1.bin").write_bytes(one[:-1])
        with self.assertRaises(ValueError):
            props.export_csv(self.root, self.csv)
        self.assertFalse(self.csv.exists())

    def test_corner_overflow_after_rotation_and_translation(self):
        for geometry in ((3e38, 35, -360, 2e38, 2, 2, 0),
                         (0, -3e38, 0, 1, 2e38, 1, 0),
                         (0, 35, -3e38, 2e38, 2, 1, 90),
                         (2.9e38, 35, 0, 8e37, 2, 8e37, 45)):
            with self.subTest(geometry=geometry):
                raw = struct.pack("<i7f4B", 1, *geometry, 1, 2, 3, 0)
                with self.assertRaisesRegex(ValueError, "corner"):
                    props.decode(raw)
                row = [props.PARTS[0], "1", "1", *map(str, geometry), "1", "2", "3", "0", "metal_pole"]
                with self.assertRaisesRegex(ValueError, "corner"):
                    props.encode(row)

    def test_binary32_round_trip(self):
        # Signed zero, subnormal, largest normal, fractional size and negative yaw.
        raw = struct.pack("<i3I4f4B", 1, 0x80000000, 1, 0x7f7fffff, 0.01, 2, 3, -90, 1, 2, 3, 0)
        for part in props.PARTS:
            (self.root / (part + ".bin")).write_bytes(raw)
        props.export_csv(self.root, self.csv)
        props.import_csv(self.csv, self.output)
        for part in props.PARTS:
            self.assertEqual((self.output / (part + ".bin")).read_bytes(), raw)

    def test_csv_rejects_invalid_edits(self):
        props.export_csv(props.SOURCE, self.csv)
        source = self.csv.read_text(encoding="utf-8")
        header, row, rest = source.split("\n", 2)
        for col, values in (
                (0, ("../escape", "")), (1, ("0", "2")), (2, ("0", "1601", "333")),
                (3, ("NaN", "1e100", "x")), (4, ("-inf", "1e-900")), (5, ("inf", "1e-46")),
                (6, ("0", "-1")), (7, ("-0",)), (8, ("nan",)), (9, ("-inf",)),
                (10, ("-1",)), (11, ("256",)), (12, ("1.1",)), (13, ("-1", "4", "1")),
                (14, ("porch_concrete", ""))):
            for value in values:
                fields = row.split(",")
                fields[col] = value
                altered = "\n".join((header, ",".join(fields), rest))
                with self.subTest(col=col, value=value), self.assertRaises(ValueError):
                    props.read_csv(io.StringIO(altered))
        for invalid in ("", header, source[:-5], source.rsplit("\n", 2)[0],
                        source + row, source.replace(row, row + ",extra", 1)):
            self.csv.write_text(invalid, encoding="utf-8")
            with self.assertRaises(ValueError):
                props.import_csv(self.csv, self.output)
            self.assertFalse(self.output.exists())


if __name__ == "__main__":
    unittest.main()
