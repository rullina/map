"""Desktop tests with the local Model16 handoffs. Never change the project or its sources."""
from collections import Counter
import io
import json
from pathlib import Path
import os
import unittest
from unittest.mock import patch

import field_ledger as ledger

PROJECT = Path(os.environ.get("LEDGER_PROJECT", ledger.ROOT)).resolve()
WAVE = Path(os.environ.get("LEDGER_HANDOFFS", ledger.HANDOFFS)).resolve()
OVERRIDES = Path(os.environ["LEDGER_OVERRIDES"]).resolve() if os.getenv("LEDGER_OVERRIDES") else None
DETAILS = PROJECT / "Assets/StreamingAssets/Details"


def source(team):
    return (OVERRIDES if OVERRIDES and (OVERRIDES / team).exists() else WAVE) / team


class LedgerTests(unittest.TestCase):
    def setUp(self):
        self.rows = ledger.read(PROJECT / ledger.SNAPSHOT)
        self.entries = ledger.read(DETAILS / "parcels.json")["objects"]
        self.pins = ledger.read(PROJECT / "docs/District16/sources.json")
        self.fire = ledger.read(DETAILS / "fire59.json")
        self.fire_pin = ledger.read(PROJECT / "docs/District18/fire-sources.json")
        self.yard = next(x for x in self.entries if x["id"] == ledger.YARD)

    def run_join(self):
        return ledger.reconcile(self.rows, self.entries, self.pins, self.fire, self.fire_pin, DETAILS, WAVE, OVERRIDES)

    def test_rear_supports(self):
        entry = next(x for x in self.entries if x["id"] == "Q20-129176850")
        self.assertEqual(entry["collision"]["triangles"], 340)
        self.check_team("Q20")
        entry["collision"]["sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "Q20 rear brace"):
            self.check_team("Q20")

    def test_real_data(self):
        result = ledger.build(PROJECT, WAVE, OVERRIDES)
        self.assertEqual(result, self.run_join())
        self.assertEqual([r["id"] for r in result], [r["id"] for r in self.rows])
        self.assertEqual({r["id"] for r in result if r["matched"]},
                         {ledger.FIRE, *(e["id"] for e in self.entries)})
        self.assertEqual([r for r in result if r["state"] == "hold"],
                         [r for r in self.rows if r["state"] == "hold"])
        if len(self.entries) == 6:
            self.assertEqual(result, self.rows)
            self.assertEqual(Counter(r["state"] for r in result),
                             {"Unity": 1, "inspection": 6, "review": 20, "hold": 14})

    def test_add_inspection(self):
        # Isolate the join. Test real cache checks separately against the project.
        with patch.object(ledger, "verify_source") as check:
            for team, cell in (("K53", "Q02"), ("Q14", "Q14"), ("Q06", "Q06")):
                row = next(r for r in self.rows if r["team"] == team and r["state"] == "review")
                if team not in self.pins:
                    self.pins[team] = {"test": team}
                    self.entries.append({"id": row["id"], "cell": cell})
            result = self.run_join()
            calls = {c.args[2]["id"]: c.args for c in check.call_args_list}
            for key, team in (("K53-274846187", "K53"), (ledger.YARD, "Q02")):
                folder, row, entry, pin, _ = calls[key]
                self.assertEqual(folder, source(team))
                self.assertIs(pin, self.pins[team])
                self.assertEqual(row["cell"], "Q02")
                self.assertEqual(row["state"], "inspection")
            self.assertEqual(sum(r["matched"] for r in result), len(self.entries) + 1)
            self.assertEqual([r["state"] for r in result if r["team"] == "Q06"], ["inspection", "hold"])
            self.assertEqual(next(r for r in self.rows if r["team"] == "K53")["state"], "review")

    def test_duplicate_json_keys(self):
        with self.assertRaisesRegex(ValueError, "duplicate JSON"):
            json.loads('{"K53":1,"K53":2}', object_pairs_hook=ledger.unique)

    def test_inventory_errors(self):
        with patch.object(ledger, "verify_source"):
            for key in ("Q06-274846137", "T57-N2-74", ledger.FIRE, "Q02-999", ledger.YARD):
                with self.subTest(key=key), self.assertRaises(ValueError):
                    self.entries.append({"id": key})
                    try:
                        self.run_join()
                    finally:
                        self.entries.pop()
            self.pins["Extra"] = {}
            with self.assertRaisesRegex(ValueError, "unused"):
                self.run_join()
            del self.pins["Extra"]
            del self.pins["Q02"]
            with self.assertRaisesRegex(ValueError, "missing"):
                self.run_join()
            self.entries.remove(self.yard)
            with self.assertRaisesRegex(ValueError, "lost"):
                self.run_join()

    def test_historical_identity(self):
        for name, value in (("id", ledger.YARD), ("epoch", "2024-06"), ("cell", "Q03"),
                            ("frame", 3), ("replaces", 274846201)):
            with self.subTest(name=name), patch.dict(self.fire, {name: value}):
                with self.assertRaisesRegex(ValueError, "historical replacement"):
                    self.run_join()

    def test_replacement_pins(self):
        for team, field, bad in (("K53", "cell", "Q53"), ("K53", "epoch", "2024-06"),
                                 ("K53", "frame", 3), ("K63", "edition", "single"),
                                 ("Q22", "absent_proxy", 0), ("P31", "suppression", "bad"),
                                 ("Q01", "clearance", "bad")):
            if team not in self.pins:
                continue
            with self.subTest(team=team, field=field), patch.dict(self.pins[team], {field: bad}):
                with self.assertRaises(ValueError):
                    self.check_team(team)

    def check_team(self, team):
        entry = next(e for e in self.entries if e["id"].startswith(team + "-"))
        row = next(r.copy() for r in self.rows if r["id"] == entry["id"])
        ledger.verify_source(source(team), row, entry, self.pins[team], DETAILS)

    def test_remainders(self):
        for entry in self.entries:
            if entry["cell"] != "Q01":
                continue
            team = entry["id"].split("-")[0]
            parts = entry["retained"]
            for wrong in ([], parts[:2], parts[::-1], [*parts, parts[0]]):
                with self.subTest(team=team), patch.dict(entry, retained=wrong):
                    with self.assertRaises(ValueError):
                        self.check_team(team)
            for field in ("sha256", "source", "file", "origin", "physical", "triangles"):
                with self.subTest(team=team, field=field), patch.dict(parts[0], {field: -1}):
                    with self.assertRaises(ValueError):
                        self.check_team(team)

    def test_ready_receipts(self):
        digest = self.pins["Q02"]["placement"]
        receipt = f"placement.json SHA-256 {digest}"
        for line in (receipt, f"placement.json SHA-256: {digest}", f"{digest}  placement.json"):
            ledger.check_ready(line + "\nHOLD 274846137 | neighboring feature", ledger.YARD, digest)
        for wrong in ("notplacement.json", "placement.json.backup", "hold placement.json"):
            with self.subTest(name=wrong), self.assertRaises(ValueError):
                ledger.check_ready(f"{wrong} {digest}", ledger.YARD, digest)
        for wrong in ("", receipt + "\n" + receipt, "placement.json SHA-256 " + "0" * 64,
                      "Disposition: hold\n" + receipt, receipt + "\nHOLD 274846201",
                      receipt + "\nQ02-274846201 | hold"):
            with self.subTest(text=wrong), self.assertRaises(ValueError):
                ledger.check_ready(wrong, ledger.YARD, digest)

    def test_card_content(self):
        root = "D:/Unity/Projects/Tavda-Stitch/docs/District18/"
        with self.assertRaisesRegex(ValueError, "image format"):
            ledger.card_image(root + "Desktop.md", PROJECT, WAVE)
        with patch.object(Path, "open", return_value=io.BytesIO(b"non-image")), self.assertRaisesRegex(
                ValueError, "image format"):
            ledger.card_image(root + "captures/Atlas-Kirova.png", PROJECT, WAVE)

    def test_image_roots(self):
        for card_file in ("AtlasCards/cells.json", "work/teams/A02/homes.json",
                          "work/teams/A07/brief.json", "work/teams/A08/school.json"):
            cards = ledger.read(PROJECT / "map/FieldAtlas" / card_file)
            for card in cards if isinstance(cards, list) else [cards]:
                for item in card["images"]:
                    name = item["path"]
                    result = ledger.card_image(name, PROJECT, WAVE)
                    self.assertTrue(result.is_file())
                    self.assertEqual(ledger.card_image(name.replace("/", "\\"), PROJECT, WAVE), result)
        for path in ("D:/Unity/Projects/Tavda-Map/Model16/../secret", "D:/Other/image.png"):
            with self.assertRaises(ValueError):
                ledger.card_image(path, PROJECT, WAVE)

    def test_false_matches(self):
        # Verify against the actual Q02 files without rehashing unrelated sources.
        def check():
            row = next(r.copy() for r in self.rows if r["id"] == ledger.YARD)
            ledger.verify_source(source("Q02"), row, self.yard, self.pins["Q02"], DETAILS)
        for name in ("placement", "terrain", "blend", "glb", "collision"):
            with self.subTest(pin=name), patch.dict(self.pins["Q02"], {name: "0" * 64}):
                with self.assertRaisesRegex(ValueError, name):
                    check()
        for name in ("cell", "epoch", "address", "world_xyz", "front_eye", "target", "verticalFov"):
            with self.subTest(field=name), patch.dict(self.yard, {name: "wrong"}):
                with self.assertRaises(ValueError):
                    check()
        for mesh in ("glb", "collision"):
            for name in ("source", "file", "sha256", "triangles", "vertices", "degenerate", "opposed"):
                with self.subTest(mesh=mesh, field=name), patch.dict(self.yard[mesh], {name: -1}):
                    with self.assertRaises(ValueError):
                        check()


if __name__ == "__main__":
    unittest.main()
