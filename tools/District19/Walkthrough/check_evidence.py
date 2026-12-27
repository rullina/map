"""Compare the offline review sheet with the checked-in district evidence.

Run with Python 3.10+. For a staged sheet use --base PATH_TO_REPOSITORY.
"""

import argparse
import csv
import hashlib
import json
import re
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit


ROOT = Path(__file__).resolve().parents[3]
SHEET = Path("docs/District19/Walkthrough.html")
DISTRICT = "Assets/StreamingAssets/quarters/district.json"
SCRIPTS = "Assets/Scripts/Tavda/"
BOOTSTRAP = SCRIPTS + "TavdaWorldBootstrap.cs"
PROBE = SCRIPTS + "Editor/TavdaDistrictCheck.cs"
DESKTOP = "docs/District19/Desktop.md"


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


class Sheet(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.payloads = {}
        self.active = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "a" and attrs.get("href"):
            self.links.append(attrs["href"])
        if tag == "script" and attrs.get("type") == "application/json":
            self.active = attrs["id"]
            require(self.active not in self.payloads, f"Duplicate script ID {self.active}")
            self.payloads[self.active] = ""

    def handle_data(self, data):
        if self.active is not None:
            self.payloads[self.active] += data

    def handle_endtag(self, tag):
        if tag == "script":
            self.active = None


def check_links(base, links):
    found = set()
    for href in links:
        if href.startswith("#"):
            continue
        url = urlsplit(href)
        require(not url.scheme and not url.netloc, f"Expected a local evidence link, got {href}")
        target = (base / SHEET.parent / unquote(url.path)).resolve()
        path = target.relative_to(base).as_posix()
        require(target.is_file(), f"Missing local evidence {href}")
        found.add(path)
    missing = {DISTRICT, BOOTSTRAP, PROBE, DESKTOP} - found
    require(not missing, f"Missing links to {sorted(missing)}")
    return len(found)


def check_routes(base, cells, exits):
    source = json.loads((base / DISTRICT).read_text(encoding="utf-8"))
    # The release sheet describes the first 24 cells in the extended district.
    # Compare the exact ordered subgraph. District 20 verifies the extension separately.
    if len(source["cells"]) == 25 and source["cells"][-1] == "Q32":
        require(len(source["exits"]) == 171 and
                all(row[:2] == ["Q32", "Q33"] for row in source["exits"][164:]),
                "Unexpected District 20 extension")
        source["cells"] = source["cells"][:24]
        source["exits"] = source["exits"][:164]
    require(cells == source["cells"] and len(set(cells)) == 24, "District cell list differs")
    require(len(exits) == len(source["exits"]) == 164, "Expected 164 exits")
    for i, (actual, expected) in enumerate(zip(exits, source["exits"]), 1):
        require(actual == expected, f"Exit {i} differs from {DISTRICT} {expected!r}")
    pairs = Counter(tuple(sorted(row[:2])) for row in exits)
    with (base / "docs/District15/borders.csv").open(encoding="utf-8-sig", newline="") as f:
        counts = {tuple(sorted([r["tile"], r["neighbor"]])): int(r["exits"])
                  for r in csv.DictReader(f)}
    require(len(pairs) == 38 and pairs == counts, "Border counts differ from borders.csv")
    require({cell for pair in pairs for cell in pair} == set(cells), "Missing cell coverage")


def check_presets(base, presets):
    text = (base / BOOTSTRAP).read_text(encoding="utf-8")
    calls = re.findall(r'Street\("([^"]+)",([^;]+)\);', text)
    require(len(calls) == 8, "Expected eight Street calls in TavdaWorldBootstrap")
    require(len(presets) == len(calls), "Expected all eight street presets")
    for row, (name, values) in zip(presets, calls):
        coords = [float(v.strip().removesuffix("f")) for v in values.split(",")]
        require(row == [name, *coords], f"Street preset differs from {BOOTSTRAP} {name}")


def check_frames(base):
    folder = base / SHEET.parent
    manifest = json.loads((folder / "frames.json").read_text(encoding="utf-8"))
    w, h = manifest["width"], manifest["height"]
    views = manifest["views"]
    require((w, h) == (1600, 900) and len(views) == 35, "Unexpected review profile")
    for runtime in ("player", "editor"):
        require(views["Opening.png"][runtime] == views["Restored.png"][runtime], f"{runtime} lighting reset")
        require(views["Opening.png"][runtime] != views["Later.png"][runtime], f"{runtime} date comparison")
    with (folder / "visual-review.csv").open(encoding="utf-8-sig", newline="") as f:
        notes = list(csv.DictReader(f))
    require(Counter(r["frame"] for r in notes) == Counter(views.keys()), "Missing or repeated frame note")
    for row in notes:
        name = row["frame"]
        require(0 <= int(row["x_px"]) < w and 0 <= int(row["y_px"]) < h, f"Marker outside {name}")
        require(all(row[k].strip() for k in ("name", "topic", "observation_and_next_check")),
                f"Incomplete note for {name}")
    captures = folder / "captures"
    names = ("District", "Gate", "House57", "Later", "Opening", "Q20-129176850",
             "RearSchool", "SchoolCars", "Screen")
    for name in names:
        image = captures / (name + ".png")
        expected = manifest["screen"] if name == "Screen" else views[image.name]["player"]
        require(hashlib.sha256(image.read_bytes()).hexdigest() == expected, f"Wrong Player capture {image.name}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", default=ROOT, type=Path, help="Repository containing original evidence")
    args = parser.parse_args()
    base = args.base.resolve()
    sheet = Sheet()
    sheet.feed((ROOT / SHEET).read_text(encoding="utf-8"))
    sheet.close()
    count = check_links(base, sheet.links)
    data = json.loads(sheet.payloads["evidence"])
    check_routes(base, data["cells"], data["exits"])
    check_presets(base, data["presets"])
    check_frames(base)
    print(f"PASS: 24 cells, 38 borders, 164 exits, 8 presets, {count} local evidence links, 35 frame notes, 9 Player captures")


if __name__ == "__main__":
    try:
        main()
    except (KeyError, OSError, ValueError, TypeError) as error:
        raise SystemExit(f"Evidence mismatch: {error}") from error
