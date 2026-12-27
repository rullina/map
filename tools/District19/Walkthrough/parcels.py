"""Refresh or verify only the parcel snapshot in the offline walkthrough."""
import argparse
import hashlib
import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
MANIFEST = Path("Assets/StreamingAssets/Details/parcels.json")
SHEET = ROOT / "docs/District19/Walkthrough.html"
MARKER = '<script id="inspections" type="application/json">'


def check(ok, message):
    if not ok:
        raise ValueError(message)


def strict_object(pairs):
    result = dict(pairs)
    check(len(result) == len(pairs), "Duplicate JSON key")
    return result


def finite(number):
    return type(number) in (int, float) and math.isfinite(number)


def project(raw, cells):
    source = json.loads(raw, object_pairs_hook=strict_object)["objects"]
    check(isinstance(source, list) and source, "Expected a nonempty parcel list")
    rows, ids, labels = [], set(), set()
    for item in source:
        row = {key: item[key] for key in ("id", "cell", "address", "epoch", "front_eye", "target")}
        key = row["id"]
        check(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,79}", key) and key not in ids,
              f"Unsafe or repeated parcel ID {key!r}")
        ids.add(key)
        check(row["cell"] in cells, f"Unknown cell for {key}")
        row["edition"] = item.get("edition") or ""
        for field in ("address", "epoch", "edition"):
            value = row[field]
            check(isinstance(value, str) and len(value) <= 140 and value == value.strip()
                  and (field == "edition" or value)
                  and not re.search(r"[\x00-\x1f\x7f]", value), f"Invalid {field} for {key}")
        label = (row["address"].replace(" Street, Tavda", "") + " / " + row["epoch"]
                 + (" / 63–67" if row["edition"] else ""))
        label_key = " ".join(label.casefold().split())
        check(label_key not in labels, f"Ambiguous inspection menu label {label!r}")
        labels.add(label_key)
        for field in ("front_eye", "target"):
            v = row[field]
            check(isinstance(v, list) and len(v) == 3 and all(map(finite, v)),
                  f"Invalid {field} for {key}")
        check(row["front_eye"] != row["target"], f"Degenerate view for {key}")
        fov = item.get("verticalFov", 0)
        check(finite(fov) and fov < 180, f"Invalid field of view for {key}")
        row["verticalFov"] = fov if fov > 0 else 46
        rows.append(row)
    return {"sha256": hashlib.sha256(raw).hexdigest(), "objects": rows}


def encode(payload):
    # An HTML parser recognizes a closing script tag even inside inert JSON.
    return (json.dumps(payload, ensure_ascii=True, separators=(",", ":"), allow_nan=False)
            .replace("<", r"\u003c").replace(">", r"\u003e").replace("&", r"\u0026"))


def render(html, raw):
    cells = json.loads(html.split('<script id="evidence" type="application/json">', 1)[1]
                       .split("</script>", 1)[0])["cells"]
    check(html.count(MARKER) == 1, "Missing or repeated inspection slot")
    before, rest = html.split(MARKER)
    _, after = rest.split("</script>", 1)
    payload = project(raw, cells)
    return before + MARKER + encode(payload) + "</script>" + after, payload


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", type=Path, default=ROOT, help="Repository containing the parcel manifest")
    parser.add_argument("--update", action="store_true", help="Replace the embedded snapshot in this sheet")
    args = parser.parse_args()
    source = args.base / MANIFEST
    old = SHEET.read_text(encoding="utf-8")
    raw = source.read_bytes()
    result, payload = render(old, raw)
    check(render(result, raw)[0] == result, "Unstable refresh")
    check(source.read_bytes() == raw, "Manifest changed during projection, retry on a stable snapshot")
    if result != old:
        check(args.update, "Stale parcel snapshot. Review source changes before running --update.")
        SHEET.write_text(result, encoding="utf-8", newline="\n")
    print(f"PASS {len(payload['objects'])} inspections, manifest SHA-256 {payload['sha256']}")


if __name__ == "__main__":
    main()
