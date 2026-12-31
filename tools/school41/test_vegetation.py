"""Exercise the real 358 plants without creating a second 176 MiB stream."""
from contextlib import ExitStack
import hashlib
import io
import json
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

if __package__:
    from . import vegetation as veg
else:
    import vegetation as veg


SOURCE = veg.ROOT / "Assets/StreamingAssets/school40"


class Digest:
    def __init__(self):
        self.hash = hashlib.sha256()
        self.writes = 0

    def write(self, data):
        self.hash.update(data)
        self.writes += 1


class Vegetation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with (SOURCE / veg.PARTS[0]).open("rb") as src:
            cls.header = src.read(veg.HEADER_SIZE)
            stop = veg.RECORD.unpack_from(cls.header, 4 + veg.RECORD.size)[-1]
            cls.plant = src.read(stop - veg.HEADER_SIZE)

    def test_release_roundtrip(self):
        self.check_split(edit=False)

    def test_edited_candidate(self):
        self.check_split(edit=True)

    def check_split(self, edit):
        # Feed the joined stream directly to the splitter, one bounded read at a time.
        with ExitStack() as stack:
            parts = [stack.enter_context((SOURCE / n).open("rb")) for n in veg.PARTS]
            joined = enumerate(data for _, data in veg.records(parts))

            class Stream:
                def read(self, size):
                    number, data = next(joined, (-1, b""))
                    if len(data) > size:
                        raise AssertionError("Split did not request a complete record")
                    if edit and number == 1:
                        data = bytearray(data)
                        struct.pack_into("<f", data, 16 + 8 * 4, .42)
                    return data

            outputs = [Digest() for _ in veg.PARTS]
            digest = veg.transfer([Stream()], outputs)
            self.assertEqual(digest != veg.DIGEST, edit)
            self.assertEqual(sum(d.writes for d in outputs), 1 + veg.COUNT)
            pins = json.loads(Path(__file__).with_name("payload.json").read_bytes())
            changed = [name for name, out in zip(veg.PARTS, outputs)
                       if out.hash.hexdigest() != pins["StreamingAssets/school40/" + name]]
            self.assertEqual(changed, ["near.0.bin"] if edit else [])

    def test_invalid_meshes(self):
        data = self.plant
        vertices = struct.unpack_from("<i", data, 8)[0]
        for offset, fmt, value in [(0, "i", 1), (4, "i", 3), (8, "i", -1),
                                   (12, "i", 5), (16, "f", float("nan")),
                                   (16 + 11 * 4, "f", 1.5), (16 + vertices * 48, "I", vertices)]:
            with self.subTest(offset=offset), self.assertRaises(ValueError):
                broken = bytearray(data)
                struct.pack_into("<" + fmt, broken, offset, value)
                veg.check_plant(memoryview(broken), 0, 2)
        for damaged in (data[:-1], data + b"x"):
            with self.assertRaises(ValueError):
                veg.check_plant(memoryview(damaged), 0, 2)

    def test_header_and_split_record(self):
        damaged = bytearray(self.header)
        damaged[-1] ^= 1
        with self.assertRaisesRegex(ValueError, "table"):
            next(veg.records([io.BytesIO(damaged)]))
        with self.assertRaisesRegex(ValueError, "split plant"):
            list(veg.records([io.BytesIO(self.header + self.plant[:-1]), io.BytesIO(self.plant[-1:])]))

    def test_no_overwrite_or_partial_output(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            original = folder / "near.bin"
            original.write_bytes(b"keep")
            with self.assertRaises(FileExistsError):
                veg.convert("unpack", SOURCE, folder)
            self.assertEqual(original.read_bytes(), b"keep")
            with patch.object(veg, "transfer", side_effect=OSError("full disk")):
                with self.assertRaisesRegex(OSError, "full disk"):
                    veg.convert("unpack", SOURCE, folder / "new")
            self.assertFalse((folder / "new").exists())


if __name__ == "__main__":
    unittest.main()
