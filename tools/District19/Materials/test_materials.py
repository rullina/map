"""Run from the repo root. Fixtures mutate memory only."""
from collections import Counter
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import struct
import unittest
from unittest.mock import MagicMock, patch

import integration

from PIL import Image

import check_materials as check
from source_contracts import read_sources, review

ROOT = Path.cwd()
DETAILS = ROOT / "Assets/StreamingAssets/Details"


def triangle():
    # Independent encoding to catch an accidental vertex layout change.
    buf = bytearray(struct.pack("<4sIII", b"TVD1", 3, 3, 1))
    for x, y in ((0, 0), (1, 0), (0, 1)):
        buf += struct.pack("<6f4B2f", x, y, 0, 0, 0, 1, 20, 40, 60, 255, x, y)
    buf += struct.pack("<3I", 0, 1, 2)
    m = dict(name="branch", rough=.7, metallic=0, both=False, leaf=False,
             albedo="", normal="", cutoff=0, indices=3)
    shape = dict(materials=[m], low=[0, 0, 0], high=[1, 1, 0], vertices=3,
                 triangles=1, opposed=0, sha256=sha256(buf).hexdigest())
    return buf, shape


def png(level=6, mode="RGBA"):
    out = BytesIO()
    image = Image.new("RGBA", (2, 1), (20, 40, 80, 255))
    image.putpixel((0, 0), (30, 60, 90, 0))
    image.convert(mode).save(out, "PNG", compress_level=level)
    return out.getvalue()


class MeshTests(unittest.TestCase):
    def test_layout_and_collision_bypass(self):
        raw, s = triangle()
        self.assertEqual(check.payload(raw, s), [(0, 0)])
        s["materials"][0]["albedo"] = "../unused.bytes"
        self.assertEqual(check.payload(raw, s, collision=True), [(0, 0)])
        with self.assertRaisesRegex(ValueError, "albedo path"):
            check.payload(raw, s)

    def test_mutations_with_fresh_digests(self):
        for offset, fmt, values, issue in [
                (0, "4s", (b"Q01M",), "layout"), (12, "I", (2,), "counts"),
                (44, "f", (float("nan"),), "nonfinite"), (36, "f", (0,), "non-unit"),
                (124, "I", (3,), "outside"), (124, "I", (1,), "degenerate"),
                (124, "3I", (0, 2, 1), "winding")]:
            with self.subTest(issue=issue):
                raw, s = triangle()
                struct.pack_into("<"+fmt, raw, offset, *values)
                s["sha256"] = sha256(raw).hexdigest()
                with self.assertRaisesRegex(ValueError, issue):
                    check.payload(raw, s)

    def test_external_records(self):
        raw, s = triangle()
        with self.assertRaisesRegex(ValueError, "length"):
            check.payload(raw[:-1], s)
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            check.payload(raw, dict(s, sha256="0"*64))
        with self.assertRaisesRegex(ValueError, "bounds"):
            check.payload(raw, dict(s, high=[1, 2, 0]))
        s["materials"][0]["indices"] = 4
        with self.assertRaisesRegex(ValueError, "index range"):
            check.payload(raw, s)

    def test_partition_with_correct_total(self):
        raw, s = triangle()
        raw += raw[-12:]
        struct.pack_into("<II", raw, 8, 6, 2)
        m = s["materials"][0]
        s.update(triangles=2, sha256=sha256(raw).hexdigest(), materials=[m, dict(m)])
        self.assertEqual(check.payload(raw, s), [(0, 0), (0, 0)])
        s["materials"] = [dict(m, indices=i) for i in (4, 2)]
        with self.assertRaisesRegex(ValueError, "index range"):
            check.payload(raw, s)

    def test_material(self):
        _, s = triangle()
        m = dict(s["materials"][0], leaf=True, both=True)
        check.material(m)  # geometric leaf
        mask = dict(m, albedo="a"*24+".bytes", cutoff=.46)
        check.material(mask)
        for field, value in (("both", False), ("leaf", False), ("albedo", ""), ("cutoff", 0),
                             ("cutoff", .001), ("rough", 1.01), ("metallic", -1), ("both", 1)):
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                check.material(dict(mask, **{field: value}))

    def test_role_swap_changes_binding(self):
        _, s = triangle()
        m = s["materials"][0]
        m.update(albedo="0"*24+".bytes", normal="1"*24+".bytes")
        before = check.fingerprint(s)
        m["albedo"], m["normal"] = m["normal"], m["albedo"]
        self.assertNotEqual(before, check.fingerprint(s))


class TextureTests(unittest.TestCase):
    def test_header_and_stream(self):
        data = png()
        self.assertEqual(check.texture(data)[:3], ("PNG", (2, 1), "RGBA"))
        for broken in (b"bad"+data[3:], data[:40], data[:41]+bytes([data[41]^1])+data[42:]):
            with self.assertRaises((OSError, ValueError, SyntaxError)):
                check.texture(broken)

    def test_mask(self):
        self.assertEqual(check.coverage(check.texture(png())[-1], 1), .5)
        self.assertEqual(check.coverage([1, 1]+[0]*254, 1/255), .5)
        for hist in (check.texture(png(mode="RGB"))[-1], [2]+[0]*255, [0]*255+[2]):
            with self.assertRaisesRegex(ValueError, "mask"):
                check.coverage(hist, .46)

    def test_encoded_duplicate_vs_shared_vs_reencoded(self):
        data = {sha256(b).hexdigest()[:24]+".bytes": b for b in (png(0), png(9))}
        a, b = data
        data["copy.bytes"] = data[a]
        folder = MagicMock()
        folder.__truediv__.side_effect = lambda name: MagicMock(read_bytes=lambda: data[name])
        use = ("albedo", "leaf", {"cutoff": .46})
        refs = {a: [use, use], b: [use], "copy.bytes": [use]}
        report = dict(errors=[], counts=Counter(), masks={}, cross_role=[], different_dimensions=[])
        check.textures(folder, refs, report)
        self.assertEqual(report["duplicate_pixels"], [sorted(data)])
        self.assertEqual(report["duplicate_bytes"], [sorted([a, "copy.bytes"])])
        self.assertEqual(report["counts"]["shared_files"], 1)
        self.assertEqual(report["errors"], ["copy.bytes content name mismatch"])


class ManifestTests(unittest.TestCase):
    def setUp(self):
        self.index, self.parcels, self.fire = (check.read(DETAILS/f) for f in
                                              ("index.json", "parcels.json", "fire59.json"))
        self.args = (self.index, self.parcels, self.fire, check.read(ROOT/"docs/District15/specialists.json"),
                     check.read(ROOT/"docs/District16/sources.json"), check.read(ROOT/"docs/District18/fire-sources.json"))

    def reject(self, reason):
        with self.assertRaisesRegex(ValueError, reason):
            list(check.active(*self.args))

    def test_collision_omission(self):
        obj = self.parcels["objects"][0]
        del obj["collision"]
        self.reject("missing or aliased")

    def test_fire_alias(self):
        self.fire["collision"] = self.fire["glb"]
        self.reject("missing or aliased")

    def test_solid_flags(self):
        for kind in ("plant", "car"):
            obj = next(s for s in self.index["objects"] if s["kind"] == kind)
            obj["solid"] = not obj["solid"]
            self.reject("collision policy")
            obj["solid"] = not obj["solid"]

    def test_lower_omission(self):
        obj = next(s for s in self.index["objects"] if "lower" in s["mesh"])
        del obj["mesh"]["lower"]
        self.reject("omitted lower")

    def test_leaf_loss(self):
        m = next(m for m in self.fire["glb"]["materials"] if m["leaf"])
        m.update(leaf=False, cutoff=0)
        self.reject("masks")


class SourceTests(unittest.TestCase):
    def test_school41_glazing_selection(self):
        files = read_sources(ROOT)
        loader, r24 = "TavdaStudies.cs", "School41R24.cs"
        if r24 not in files and "School41R24." not in files[loader]:
            self.skipTest("No School41 visual upload")
        self.assertEqual(review(files), [])
        missing = review({k: v for k, v in files.items() if k != r24})
        self.assertTrue(any("School41R24" in issue for issue in missing), missing)
        for name, old, new, scope in (
                (loader, "School41R24.FileKey && s.name", "School41R24.FileKey || s.name", "ReflectsSky"),
                (loader, "s.name == School41R24.Pane", "true", "ReflectsSky"),
                (loader, "s.cutoff != 0", "s.cutoff > .5f", "ReflectsSky"),
                (loader, "SchoolLook.Active && !solid", "SchoolLook.Active", "School41R24"),
                (loader, 'root.name == "Q16-128848227"', "true", "School41R24"),
                (r24, '"Q16-128848227.bytes"', '"Q16-128848227-solid.bytes"', "School41R24"),
                (r24, '"48 R24 entrance glazing"', '"48 shadow"', "School41R24"),
                (r24, '"48 R24 entrance glazing"', '"48 R24 entranceglazing"', "School41R24"),
                (r24, "Finish(old[Shadow]", "Finish(old[Steel]", "School41R24")):
            with self.subTest(old=old, new=new):
                self.assertIn(old, files[name])
                changed = files[name].replace(old, new+" /* "+old+" */", 1)
                issues = review(files | {name: changed})
                self.assertTrue(any(scope in issue for issue in issues), issues)

    def test_source_mutations(self):
        files = read_sources(ROOT)
        self.assertEqual(review(files), [])
        cs, shader = "TavdaStudies.cs", "FieldSurface.shader"
        for name, old, new, scope in [
                (cs, "Picture(s.albedo,false)", "Picture(s.albedo,true)", "Finish"),
                (cs, "Picture(s.normal,true)", "Picture(s.normal,false)", "Finish"),
                (cs, 'file+"|"+linear', "file", "Picture"),
                (cs, 'm.SetFloat("_Relief",1);', "", "Finish"),
                (cs, "s.both ? 0 : 2", "s.both ? 2 : 0", "Finish"),
                (cs, "if (!collisionOnly)", "", "Attach"),
                ("TavdaParcels.cs", "Attach(lot.transform,parcel.collision,true,true);", "", "CreateHistorical59"),
                (shader, "clip(tex.a-_Cutoff);", "", "Daylight"),
                (shader, "Cut(i);", "", "Depth"),
                (shader, "_Cutoff > .001h", "_Cutoff > .6h", "Cut"),
                (shader, "#pragma fragment Depth", "#pragma fragment Daylight", "ShadowCaster"),
                (shader, "SRGBToLinear(v.tint.rgb)", "v.tint.rgb", "Project"),
                (shader, "UNITY_COLORSPACE_GAMMA", "UNITY_COLORSPACE_LINEAR", "Daylight"),
                (shader, "Cull [_Cull]", "Cull Back", "SubShader"),
                ("ProjectSettings.asset", "m_ActiveColorSpace: 1", "m_ActiveColorSpace: 0", "ProjectSettings")]:
            with self.subTest(scope=scope, old=old):
                self.assertIn(old, files[name])
                changed = files[name].replace(old, new+" /* "+old+" */", 1)
                issues = review({**files, name: changed})
                self.assertTrue(any(scope in message for message in issues), issues)

    def test_second_depth_and_parcel_calls(self):
        files = read_sources(ROOT)
        for name, old, scope in (("FieldSurface.shader", "#pragma fragment Depth", "DepthOnly"),
                                 ("TavdaParcels.cs", "Attach(lot.transform,parcel.collision,true,true);",
                                  "InspectParcel")):
            left, _, right = files[name].rpartition(old)
            if name == "TavdaParcels.cs" and "void PrepareParcel(" in files[name]:
                scope = "PrepareParcel"
            problems = review({**files, name: left+right})
            self.assertTrue(any(scope in item for item in problems), problems)


class District19Tests(unittest.TestCase):
    def test_changing_input_discards_measurements(self):
        with patch.object(check, "snapshot", side_effect=[{"sha256": "a"}, {"sha256": "b"}]), \
                patch.object(check, "audit", return_value={"counts": {"meshes": 1}, "errors": []}):
            report, code = check.checked_run(ROOT)
        self.assertEqual((code, report["status"]), (3, "retry"))
        self.assertNotIn("counts", report)

    def test_same_cell_distinct_pack(self):
        pins = {"K53": dict(cell="Q02", replaces=1, frame=1, epoch="2019-06"),
                "K61": dict(cell="Q02", replaces=2, frame=1, epoch="2019-06")}
        for pack in pins:
            obj = dict(pins[pack], id=pack+"-"+str(pins[pack]["replaces"]))
            self.assertEqual(integration.parcel_pin(obj, pins), pins[pack])
            for changes in (dict(cell="K53"), dict(replaces=5), dict(epoch="2024-06"),
                            dict(frame=0), dict(edition="extra")):
                with self.assertRaises(ValueError):
                    integration.parcel_pin(obj | changes, pins)

    def test_verge_binding_and_scope(self):
        data = {"file":"K57-verge.bytes", "materials":[
            dict(name="K57 verge June study", indices=16200, albedo="K57-verge-grass.bytes",
                 rough=.86, both=True, leaf=True, cutoff=.3),
            dict(name="K57 margin grit", indices=11805, rough=.96)]}
        grass, grit = integration.verge(data)["materials"]
        check.material(grass, grass=True)
        check.material(grit)
        with self.assertRaises(ValueError):
            check.material(grass, named=True)
        data["materials"][0]["cutoff"] = 0
        with self.assertRaises(ValueError):
            integration.verge(data)

    def test_n2_defaults_and_scope(self):
        obj = {"file": "N2-birch.bytes", "materials": [
            dict(name="N2 bark", rough=.87, albedo="N2-bark.bytes", normal="N2-normal.bytes"),
            dict(name="N2 sprays", rough=.78, both=True, leaf=True, cutoff=.31, albedo="N2-sprays.bytes")]}
        bark, sprays = integration.birch(obj)["materials"]
        self.assertEqual((bark["metallic"], bark["leaf"], sprays["normal"]), (0, False, ""))
        check.material(sprays, named=True)
        with self.assertRaisesRegex(ValueError, "albedo path"):
            check.material(sprays)
        obj["materials"][1]["normal"] = "N2-normal.bytes"
        with self.assertRaisesRegex(ValueError, "spray roles"):
            integration.birch(obj)

    def test_n2_named_texture_drift(self):
        name = "N2-bark.bytes"
        folder = MagicMock()
        folder.__truediv__.return_value.read_bytes.return_value = png()
        report = dict(errors=[], counts=Counter(), masks={}, cross_role=[], different_dimensions=[])
        check.textures(folder, {name: [("albedo", "bark", dict(cutoff=0))]}, report)
        self.assertEqual(report["errors"], [name+" content name mismatch"])

    def test_inventory_magic(self):
        directory = MagicMock()
        def fake(name, tag):
            f = MagicMock()
            f.name = name
            f.open.return_value.__enter__.return_value.read.return_value = tag
            return f
        directory.glob.return_value = [fake("old.bytes", b"Q01M")]
        with self.assertRaisesRegex(ValueError, "selected TVD1 missing"):
            integration.verify_inventory(directory, {"old.bytes"}, {"parts": []}, [])
        directory.glob.return_value = [fake("old.bytes", b"TVD1")]
        with self.assertRaisesRegex(ValueError, "expected Q01M"):
            integration.verify_inventory(directory, set(), {"parts": []}, ["old.bytes"])

    def test_remainder_cuts(self):
        objects = check.read(DETAILS/"parcels.json")["objects"]
        pins = check.read(ROOT/"docs/District16/sources.json")
        obj = next((p for p in objects if p["cell"] == "Q01"), None)
        if not obj:
            self.skipTest("no modular inspection in this checkout")
        self.assertEqual(len(integration.retained(DETAILS, [obj], pins)), 3)
        obj["retained"][0]["physical"] += 1
        with self.assertRaisesRegex(ValueError, "cuts"):
            integration.retained(DETAILS, [obj], pins)
        obj["retained"].pop()
        with self.assertRaisesRegex(ValueError, "targets"):
            integration.retained(DETAILS, [obj], pins)

    def test_yard_boundaries(self):
        files = read_sources(ROOT)
        if "MatchFrontGrass(" not in files["TavdaStudies.cs"]:
            self.skipTest("Earlier material set")
        for file, old, new, label in (
                ("TavdaStudies.cs", "51 : 408", "51 : 409", "Street grass"),
                ("TavdaStudies.cs", "Texture2D.blackTexture", "Texture2D.whiteTexture", "Street grass"),
                ("TavdaStudies.cs", "3.47f, .18f", "3.5f, .18f", "Verge taper"),
                ("FieldSurface.shader", "i.uv.y * _GrassEdge", "i.uv.x * _GrassEdge", "Verge taper")):
            with self.subTest(old=old):
                self.assertIn(old, files[file])
                changed = files[file].replace(old, new)
                self.assertTrue(any(label in i for i in review(files | {file: changed})))

    def test_optional_loader_mutations(self):
        files = read_sources(ROOT)
        if "TavdaN2Birch.cs" not in files:
            self.skipTest("no optional District 19 routes")
        self.assertEqual(review(files), [])
        for name, old, new, scope in (
                ("TavdaN2Birch.cs", "Attach(parent,shape,false)", "Attach(parent,shape,true)", "ReplaceN2Visual"),
                ("TavdaStudies.cs", "ReplaceN2Visual(row);", "", "Build"),
                ("TavdaStudies.cs", "s.leaf || s.both", "s.leaf && s.both", "ReflectsSky"),
                ("TavdaStudies.cs", "K57 Glaze2", "K57 Glaze3", "ReflectsSky"),
                ("TavdaStudies.cs", 'pane.SetFloat("_ReflectSky", 0)', 'pane.SetFloat("_ReflectSky", 1)', "ApplyPaneSky"),
                ("TavdaWorldBootstrap.cs", "studies.BindPaneSky(sky);", "", "WorldBootstrap"),
                ("TavdaParcels.cs", "if (Together(index,i)) PrepareParcel(i);", "", "InspectParcel"),
                ("FieldSurface.shader", '_ReflectSky ("Reflect sky on glass", Float) = 0', '_ReflectSky ("Reflect sky on glass", Float) = 1', "Pane shader"),
                ("FieldSurface.shader", "float _SolarPreview;", "", "UnityPerMaterial"),
                ("FieldSurface.shader", "lerp(backing, environment, reflectance)", "backing", "Pane color")):
            with self.subTest(scope=scope, old=old):
                self.assertIn(old, files[name])
                text = files[name].replace(old, new+" /* "+old+" */", 1)
                self.assertTrue(any(scope in i for i in review(files | {name: text})))


if __name__ == "__main__":
    unittest.main()
