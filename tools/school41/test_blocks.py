"""Run with python -B tools/school41/test_blocks.py from the Map checkout."""
import hashlib
import io
import json
from pathlib import Path
import struct
import tempfile
import unittest

if __package__:
    from . import blocks
else:
    import blocks


def example():
    vertices = b"".join(
        struct.pack("<6f4B4f", x, y, -0.0, 0, 0, 1, 255, 9, 2, 88, .1, .3, .2, .7)
        for x, y in ((-10, 20), (-8, 20), (-8, 24))
    )
    return (struct.pack("<4s5i", b"CQ40", 1, 1, 3, 3, 3) + vertices +
            struct.pack("<3i9f", 0, 1, 2, -10, 20, 0, -8, 20, 0, -8, 24, 0))


class Sectors(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.binary = self.root / "original.bin"
        self.binary.write_bytes(example())
        self.sectors = self.root / "sectors"
        self.output = self.root / "candidate.bin"
        self.file = self.sectors / "sector-000.csv"
        blocks.unpack(self.binary, self.sectors)

    def test_roundtrip_and_edit_preserve_collision(self):
        self.assertEqual((self.sectors / "index.csv").read_text().splitlines()[1], "0,1,3,1,1")
        blocks.pack(self.sectors, self.output)
        self.assertEqual(self.output.read_bytes(), example())
        self.file.write_text(self.file.read_text().replace("v,-10.0,", "v,-11.5,"))
        edited = self.root / "edited.bin"
        blocks.pack(self.sectors, edited)
        self.assertEqual(edited.read_bytes(), example()[:24] + struct.pack("<f", -11.5) + example()[28:])

    def test_exclusive_destinations(self):
        with self.assertRaises(FileExistsError):
            blocks.pack(self.sectors, self.binary)
        with self.assertRaises(FileExistsError):
            blocks.unpack(self.binary, self.sectors)
        with self.assertRaises(ValueError):
            blocks.pack(self.sectors, self.sectors / "unexpected.bin")
        self.assertEqual(self.binary.read_bytes(), example())

    def test_reject_bad_binary(self):
        original = example()
        for data in (b"", original[1:], original[:-1], original + b"!",
                     original[:4] + struct.pack("<i", 201) + original[8:],
                     original[:8] + struct.pack("<4i", 1, 3, 4, 3) + original[24:],
                     original[:8] + struct.pack("<4i", 1, 200001, 3, 3) + original[24:]):
            with self.assertRaises(ValueError):
                list(blocks.read_blocks(io.BytesIO(data)))

    def test_reject_invalid_geometry_before_writing(self):
        original = self.file.read_text()
        for old, new in (("v,-10.0", "v,-500.0"), ("v,-10.0", "v,nan"),
                         (",24.0,", ",150.0,"), (",255,", ",256,"),
                         ("f,0,1,2", "f,0,1,3"), ("f,0,1,2", "f,-1,1,2"),
                         ("c,-10.0", "c,inf"), ("c,-10.0", "x,-10.0")):
            with self.subTest(new=new):
                self.assertIn(old, original)
                self.file.write_text(original.replace(old, new))
                with self.assertRaises(ValueError):
                    blocks.pack(self.sectors, self.output)
                self.assertFalse(self.output.exists())

    def test_float32_underflow(self):
        original = self.file.read_text().splitlines()
        for line, column, value in ((0, 11, "1e-46"), (0, 3, str(2.0 ** -150)), (4, 1, "-1e-900")):
            with self.subTest(value=value):
                rows = original.copy()
                fields = rows[line].split(",")
                fields[column] = value
                rows[line] = ",".join(fields)
                self.file.write_text("\n".join(rows))
                target = self.root / f"invalid-{line}-{column}.bin"
                with self.assertRaisesRegex(ValueError, "float32 underflow"):
                    blocks.pack(self.sectors, target)
                self.assertFalse(target.exists())

        # Keep signed zero with an exponent and the smallest binary32 subnormal.
        original[0] = original[0].replace("-0.0,0.0,", "-0e-900,1.401298464324817e-45,", 1)
        self.file.write_text("\n".join(original))
        blocks.pack(self.sectors, self.output)
        self.assertEqual(struct.unpack_from("<2I", self.output.read_bytes(), 32), (0x80000000, 1))

    def test_reject_stale_files_and_invalid_index(self):
        index = self.sectors / "index.csv"
        original = index.read_text()
        for row in ("../other,1,3,1,1", "1,1,3,1,1", "0,1,3,1,2", "0,1,3,1,0"):
            index.write_text(original.replace("0,1,3,1,1", row))
            with self.assertRaises(ValueError):
                blocks.pack(self.sectors, self.output)
        index.write_text(original)
        (self.sectors / "extra.csv").touch()
        with self.assertRaises(ValueError):
            blocks.pack(self.sectors, self.output)
        self.assertFalse(self.output.exists())


class ShippedSectors(unittest.TestCase):
    def test_all_sectors_in_memory(self):
        here = Path(__file__).resolve().parent
        name = "StreamingAssets/school40/blocks.bin"
        expected = json.loads((here / "payload.json").read_text(encoding="utf-8"))[name]
        counts = [0] * 4
        rebuilt = hashlib.sha256()
        with (here.parents[1] / "Assets" / name).open("rb") as source:
            header = source.read(8)
            source.seek(0)
            rebuilt.update(header)
            n = 0
            for n, (entry, data) in enumerate(blocks.read_blocks(source), 1):
                buf = io.StringIO()
                blocks.write_csv(buf, entry, data)
                buf.seek(0)
                recovered = blocks.read_csv(buf, entry)
                self.assertTrue(data == recovered, f"Sector {n-1} changed")
                rebuilt.update(blocks.SECTOR.pack(*entry))
                rebuilt.update(recovered)
                counts = [a + b for a, b in zip(counts, entry)]
        self.assertEqual(header, blocks.FILE.pack(b"CQ40", n))
        self.assertEqual(rebuilt.hexdigest(), expected)
        print(f"{n} sectors, {counts[0]} buildings, {counts[1]} vertices, "
              f"{counts[2]//3} visible and {counts[3]//3} collision triangles")


if __name__ == "__main__":
    unittest.main()
