"""Run with python -B -m unittest tools.school41.test_mesh -v."""
import csv
import filecmp
import hashlib
import json
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

if __package__:
    from . import mesh
else:
    import mesh


DETAILS = Path(__file__).resolve().parents[2] / "Assets/StreamingAssets/Details"


def example():
    xyz = [(-0.0, 0, 2**-149), (1, 0, 0), (1, 1, 0), (0, 1, 0)]
    vertices = b"".join(struct.pack("<6f4B2f", *point, 0, 0, 1, 22, 43, 88, 255, .1, .2)
                        for point in xyz)
    return (struct.pack("<4sIII", b"TVD1", 4, 6, 2) + vertices +
            struct.pack("<6I", 0, 1, 2, 2, 3, 0))


class BakedMesh(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.source = self.root / "test.bytes"
        self.csv = self.root / "positions.csv"
        self.target = self.root / "candidate.bytes"
        self.source.write_bytes(example())
        self.sidecar = self.source.with_suffix(".json")
        self.shape = dict(file=self.source.name, vertices=4, triangles=2,
                          materials=[dict(name="A", indices=3), dict(name="B", indices=3)])
        self.sidecar.write_text(json.dumps(self.shape))

    def test_real_cli_roundtrips(self):
        for name, count in [("K59-274846205.bytes", 225863), ("School-canopy.bytes", 231456)]:
            with self.subTest(name=name), tempfile.TemporaryDirectory(dir=self.root) as work:
                source = DETAILS / name
                sheet = Path(work) / "vertices.csv"
                result = Path(work) / "result.bytes"
                with patch("sys.argv", ["mesh.py", "export", str(source), str(sheet)]):
                    mesh.main()
                with sheet.open(encoding="utf-8", newline="") as stream:
                    header = next(csv.reader(stream))
                self.assertEqual(header[:2], ["TVD1", str(count)])
                with source.open("rb") as stream:
                    self.assertEqual(header[2], hashlib.file_digest(stream, "sha256").hexdigest())
                with patch("sys.argv", ["mesh.py", "import", str(source), str(sheet), str(result)]):
                    mesh.main()
                self.assertTrue(filecmp.cmp(source, result, shallow=False))

    def test_only_selected_coordinates_change(self):
        mesh.export_csv(self.source, self.csv)
        rows = self.csv.read_text().splitlines()
        self.assertEqual(rows[1], "id,x,y,z")
        rows[3] = "1,-0.5,3.25,0.125"
        self.csv.write_text("\n".join(rows), encoding="utf-8-sig")
        mesh.import_csv(self.source, self.csv, self.target)
        original = example()
        self.assertEqual(self.target.read_bytes(),
                         original[:52] + struct.pack("<3f", -.5, 3.25, .125) + original[64:])
        self.assertEqual(self.source.read_bytes(), original)
        self.assertEqual(json.loads(self.sidecar.read_bytes()), self.shape)

    def test_refuse_existing_files(self):
        mesh.export_csv(self.source, self.csv)
        with self.assertRaises(FileExistsError):
            mesh.export_csv(self.source, self.csv)
        with self.assertRaises(FileExistsError):
            mesh.import_csv(self.source, self.csv, self.source)
        self.assertEqual(self.source.read_bytes(), example())

    def test_bad_csv_leaves_no_candidate(self):
        mesh.export_csv(self.source, self.csv)
        rows = self.csv.read_text().splitlines()
        cases = [rows[:-1], rows + [rows[-1]], rows[:3] + rows[4:] + rows[3:4],
                 [rows[0].replace("TVD1,4,", "TVD1,3,")] + rows[1:], [rows[0], "id,y,x,z"] + rows[2:]]
        for row in ("0,1,0,0", "01,1,0,0", "1,1,0", "1,1,2,3,4", "1,nan,1,2",
                    "1,1,-inf,0", "1,1,2,3.5e38", "1,1e999,2,3", "1,xyz,0,0"):
            cases.append(rows[:3] + [row] + rows[4:])
        for case in cases:
            with self.subTest(case=case[1:]):
                self.csv.write_text("\n".join(case))
                with self.assertRaises(ValueError):
                    mesh.import_csv(self.source, self.csv, self.target)
                self.assertFalse(self.target.exists())

    def test_reject_underflow_and_overflow_preserve_signed_zero_and_subnormal(self):
        mesh.export_csv(self.source, self.csv)
        rows = self.csv.read_text().splitlines()
        for value in ("1e-46", "-1e-900", "-1e-46", str(2**-150), "3.5e38", "-1e999"):
            with self.subTest(value=value):
                rows[2] = f"0,{value},0,0"
                self.csv.write_text("\n".join(rows))
                with self.assertRaisesRegex(ValueError, "float32"):
                    mesh.import_csv(self.source, self.csv, self.target)
                self.assertFalse(self.target.exists())
        rows[2] = "0,-0e-900,0,1.40129846e-45"
        self.csv.write_text("\n".join(rows))
        mesh.import_csv(self.source, self.csv, self.target)
        self.assertEqual(self.target.read_bytes(), example())

    def test_reject_stale_topology_colors_or_materials(self):
        mesh.export_csv(self.source, self.csv)
        for offset in (-4, 40):
            altered = bytearray(example())
            altered[offset] ^= 1
            self.source.write_bytes(altered)
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                mesh.import_csv(self.source, self.csv, self.target)
        self.source.write_bytes(example())
        self.shape["materials"].reverse()
        self.sidecar.write_text(json.dumps(self.shape))
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            mesh.import_csv(self.source, self.csv, self.target)
        self.assertFalse(self.target.exists())

    def test_reject_bad_source(self):
        raw = example()
        cases = [raw[:10], raw[:-1], raw + b"!", b"Q01M" + raw[4:], raw[:-4] + struct.pack("<I", 4)]
        for offset, field in [(4, 3_000_001), (8, 5), (12, 0), (16, 0x7fc00000),
                              (28, 0x7f800000), (44, 0xff800000)]:
            cases.append(raw[:offset] + struct.pack("<I", field) + raw[offset+4:])
        for data in cases:
            self.source.write_bytes(data)
            with self.assertRaises(ValueError):
                mesh.export_csv(self.source, self.csv)
            self.assertFalse(self.csv.exists())

    def test_reject_unmatched_or_inconsistent_shape(self):
        for change in [dict(file="other.bytes"), dict(sha256="0"*64), dict(triangles=3),
                       dict(materials=[dict(indices=6), dict(indices=3)]),
                       dict(materials=[dict(indices=2), dict(indices=4)])]:
            self.sidecar.write_text(json.dumps(self.shape | change))
            with self.assertRaises(ValueError):
                mesh.export_csv(self.source, self.csv)
            self.assertFalse(self.csv.exists())


if __name__ == "__main__":
    unittest.main()
