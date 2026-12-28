"""Offline tests, no browser. Run with -B and --base PATH for an overlay."""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from parcels import ROOT, SHEET, MANIFEST, MARKER, check, render

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--base", type=Path, default=ROOT)
args = parser.parse_args()
source = args.base / MANIFEST
raw = source.read_bytes()
text = SHEET.read_text(encoding="utf-8")
result, payload = render(text, raw)
check(text == result == render(result, raw)[0], "Embedded projection is stale or unstable")
check(payload["sha256"] == sha256(raw).hexdigest(), "Stale SHA-256")
objects = json.loads(raw)["objects"]
check([o["id"] for o in objects] == [o["id"] for o in payload["objects"]], "Menu order changed")
for item, row in zip(objects, payload["objects"]):
    for key in ("front_eye", "target", "epoch", "cell", "address"):
        check(row[key] == item[key], f"Changed {key}")
    check(row["verticalFov"] == (item["verticalFov"] if item.get("verticalFov", 0) > 0 else 46),
          "Unexpected field of view")
    check(row["edition"] == (item.get("edition") or ""), "Changed edition")


def fixture(rows):
    return render(text, json.dumps({"objects": rows}, ensure_ascii=False).encode())


def reject(rows):
    try:
        fixture(rows)
    except ValueError:
        return
    raise AssertionError("Accepted invalid input")


sample = deepcopy(objects[0])
hostile = '</ScRiPt><img src=x onerror="x">&<!--\u2028\u2029'
sample["address"] = "Unit " + hostile + " A"
sample["verticalFov"] = 0
test, single = fixture([sample])
embedded = test.split(MARKER)[1].split("</script>")[0]
check(not any(c in embedded for c in "<>&\u2028\u2029"), "Unsafe JSON in HTML")
check(json.loads(embedded)["objects"][0]["address"] == sample["address"], "Escaped data lost")
check(single["objects"][0]["verticalFov"] == 46, "Missing fallback")
check(test.count("</script>") == text.count("</script>"), "Script boundary changed")
check(len(single["objects"]) == 1 and single["sha256"] != payload["sha256"], "Fixed count or digest")
check(fixture(objects[::-1])[1]["objects"] == payload["objects"][::-1], "Positional mapping")
reject([])
reject([sample, dict(sample, address="Other property")])
reject([sample, dict(sample, id="Other-property")])
for key, value in (("id", '" invalid'), ("cell", "Q99"), ("epoch", ""), ("target", [0, 1]),
                   ("front_eye", [float("nan"), 0, 1]), ("verticalFov", float("inf"))):
    reject([dict(sample, **{key: value})])
check(source.read_bytes() == raw, "Manifest changed during tests")
print("PASS projection, hash, menu order, count changes, duplicate rejection, HTML boundaries")
