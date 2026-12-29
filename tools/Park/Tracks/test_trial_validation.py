"""Offline tests. Set Q17_TRIAL to compare with an existing read-only example."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import run
from trial_validation import depth_metres, parse_depth_mm, render_page, validate_trial


class TrialValidation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.template = Path(run.__file__).with_name("section.html").read_text("utf-8")
        cls.reference = run.generate(depth_mm=40)
        cls.files = cls.reference
        if os.getenv("Q17_TRIAL"):
            source = Path(os.environ["Q17_TRIAL"])
            cls.files = {name: (source / name).read_bytes() for name in cls.reference}
            cls.original_page = (source / "index.html").read_bytes()

        # Sample the pinned floor once. Generate controls with the same unmodified
        # sections, independent of each test's file mutations.
        with patch.object(run, "baseline", return_value=json.loads(cls.reference["sections.json"])):
            cls.controls = {mm: run.generate(depth_mm=mm) for mm in (0, 12.5)}

    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.out = Path(temp.name)
        self.install(self.files)

    def install(self, files):
        for name, blob in files.items():
            (self.out / name).write_bytes(blob)

    def check(self, depth_mm=40, viewer=True):
        # Keep negative tests fast without trusting the trial files as a reference.
        with patch.object(run, "generate", return_value=self.reference if depth_mm == 40
                          else self.controls[depth_mm]) as replay:
            result = validate_trial(self.out, depth_mm=depth_mm, viewer=viewer)
            replay.assert_called_once_with(depth_mm=depth_mm)
            return result

    def change(self, name, edit, *, rebind=False):
        key = name + ".json"
        data = json.loads(self.files[key])
        edit(data)
        blob = json.dumps(data, separators=(",", ":")).encode()
        self.install({key: blob})
        if rebind:
            probe = json.loads(self.files["probe.json"])
            probe[name + "_sha256"] = sha256(blob).hexdigest()
            self.install({"probe.json": run.encode(probe)})

    def test_reference_page_and_five_files(self):
        for name, blob in self.reference.items():
            self.assertEqual(sha256(self.files[name]).digest(), sha256(blob).digest(), name)
        mesh, probe = self.check(viewer=False)
        page = render_page(self.template, mesh, probe).encode()
        if hasattr(self, "original_page"):
            self.assertEqual(sha256(page).digest(), sha256(self.original_page).digest())
        self.assertEqual(self.check(), (mesh, probe))
        self.assertEqual({p.name: p.read_bytes() for p in self.out.iterdir()}, self.files)

    def test_pair_only_and_required_files(self):
        for name in ("sections.json", "wheel.json", "wheel.svg"):
            (self.out / name).unlink()
        self.check()
        with self.assertRaisesRegex(ValueError, "Missing sections.json"):
            self.check(viewer=False)
        self.change("probe", lambda p: p.update(sections_sha256="0" * 64))
        with self.assertRaisesRegex(ValueError, "sections_sha256"):
            self.check()
        for name in ("mesh.json", "probe.json"):
            self.install(self.files)
            (self.out / name).unlink()
            with self.assertRaisesRegex(ValueError, "Missing " + name):
                self.check()

    def test_zero_control_and_fractional_depth(self):
        for mm, files in self.controls.items():
            with self.subTest(mm=mm):
                self.install(files)
                mesh, probe = self.check(mm, viewer=False)
                self.assertEqual(mesh["depth_m"], mm / 1000)
                if mm == 0:
                    self.assertEqual([v[1] for v in mesh["xyz"]], mesh["base_y"])
                    for rows in probe["profiles"].values():
                        self.assertTrue(all(row[7] == 0 for row in rows))
                with self.assertRaisesRegex(ValueError, "40 mm"):
                    self.check(mm)
                with self.assertRaisesRegex(ValueError, "depth_m"):
                    self.check()

    def test_api_and_cli_depth(self):
        for bad in (None, True, False, "40", -1, 1e-322, float("nan"), float("inf"),
                    -float("inf"), 10**400):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                depth_metres(bad)
        for text in ("", "nan", "inf", "-inf", "-1", "1e309", "1e-322", "-1e-400", "1e-400", "40mm"):
            with self.subTest(text=text), self.assertRaises(argparse.ArgumentTypeError):
                parse_depth_mm(text)
        for text, metres in (("0", 0), ("-0.0", 0), ("12.5", .0125), ("4e1", .04)):
            self.assertEqual(depth_metres(parse_depth_mm(text)), metres)

    def test_swapped_profiles_even_at_equal_drop(self):
        def swap(data):
            p = data["profiles"]
            a, b = p["west_outer"], p["west_inner"]
            self.assertEqual(a[18][7], b[18][7])
            p["west_outer"], p["west_inner"] = b, a

        self.change("probe", swap)
        with self.assertRaisesRegex(ValueError, r"profiles.west_outer\[0\]\[1\]"):
            self.check()

    def test_stale_or_incomplete_probe(self):
        for field, value in (("depth_m", 0), ("depth_m", None), ("radius_m", .20),
                             ("observed_depth_m", .04), ("mode", "observed"),
                             ("revision", "old"), ("fade_m", 5)):
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, field):
                self.change("probe", lambda p: p.update({field: value}))
                self.check()
        for edit in (lambda p: p["columns"].reverse(), lambda p: p["profiles"].pop("between"),
                     lambda p: p["profiles"]["west_inner"].pop(),
                     lambda p: p["profiles"]["between"][18].pop()):
            self.change("probe", edit)
            with self.assertRaisesRegex(ValueError, "probe.json"):
                self.check()
        for column in (0, 3, 4, 6, 7, 9, 11):
            def stale(p):
                p["profiles"]["between"][18][column] += 1 if column == 0 else .001
            self.change("probe", stale)
            with self.subTest(column=column), self.assertRaisesRegex(ValueError, "profiles.between"):
                self.check()

    def test_raw_hash_binding_and_reordered_keys(self):
        for stem in ("mesh", "sections"):
            name = stem + ".json"
            blob = json.dumps(json.loads(self.files[name]), sort_keys=True).encode()
            self.install({name: blob})
            with self.assertRaisesRegex(ValueError, stem + "_sha256"):
                self.check()
            self.change("probe", lambda p: p.update({stem + "_sha256": sha256(blob).hexdigest()}))
            self.check()
            self.install(self.files)

    def test_changed_mesh_even_after_rehash(self):
        for key, edit in (
                ("xyz", lambda m: m["xyz"][18 * 41 + 2].__setitem__(1, 17.5)),
                ("base_y", lambda m: m["base_y"].pop()),
                ("indices", lambda m: m["indices"].__setitem__(0, 1517)),
                ("indices", lambda m: m["indices"].__setitem__(0, False)),
                ("bands", lambda m: m["bands"].reverse()),
                ("centre_columns", lambda m: m["centre_columns"].reverse()),
                ("edge_columns", lambda m: m["edge_columns"].reverse()),
                ("depth_m", lambda m: m.update(depth_m=float("nan")))):
            self.change("mesh", edit, rebind=True)
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "mesh.json." + key):
                self.check()

    def test_mismatched_cross_section_and_wheel(self):
        def shift(data):
            data["sections"][59]["edges_m"][0] -= .01
        self.change("sections", shift, rebind=True)
        with self.assertRaisesRegex(ValueError, r"sections\[59\].edges_m"):
            self.check()
        self.install(self.files)
        self.change("wheel", lambda w: w.update(station_m=61))
        with self.assertRaisesRegex(ValueError, "wheel.json.station_m"):
            self.check()
        self.install({"wheel.json": self.controls[0]["wheel.json"]})
        with self.assertRaisesRegex(ValueError, "wheel.json.illustrative_depth_m"):
            self.check()
        self.install({"wheel.json": self.files["wheel.json"], "wheel.svg": self.controls[0]["wheel.svg"]})
        with self.assertRaisesRegex(ValueError, "wheel.svg"):
            self.check()

    def test_invalid_json_and_literals_in_trial(self):
        raw = self.files["probe.json"]
        for bad in (raw[:-9], b'{"depth_m":0,' + raw[1:], b"null", b"\xff"):
            self.install({"probe.json": bad})
            with self.assertRaisesRegex(ValueError, "probe.json"):
                self.check()
        self.change("probe", lambda p: p.update(model="</script>"))
        with self.assertRaisesRegex(ValueError, "probe.json.model"):
            self.check()

    def test_single_pass_script_literals(self):
        # Exercise the serializer separately, even when schema checks reject edits.
        mesh = {"coordinates": 'ГПКиО "x" \\ @@PROBE@@ </ScRiPt><!--\u2028'}
        probe = {"model": "@@MESH@@ </script>\u2029"}
        page = render_page(self.template, mesh, probe)
        self.assertEqual(page.lower().count("</script>"), 1)
        line = page.split("const a=", 1)[1].split(";\n", 1)[0]
        for unsafe in ("<", "\u2028", "\u2029"):
            self.assertNotIn(unsafe, line)
        lhs, rhs = line.split(", probe=", 1)
        self.assertEqual((json.loads(lhs), json.loads(rhs)), (mesh, probe))
        for bad in (float("inf"), float("nan")):
            with self.assertRaises(ValueError):
                render_page(self.template, mesh, {"value": bad})
        for broken in (self.template.replace("@@MESH@@", ""), self.template + "@@PROBE@@"):
            with self.assertRaises(ValueError):
                render_page(broken, mesh, probe)


if __name__ == "__main__":
    unittest.main(verbosity=2)
