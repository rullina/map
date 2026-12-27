"""Compare the offline review sheet with the checked-in district evidence.

Run with Python 3.10+. For a staged sheet use --base PATH_TO_REPOSITORY.
"""

import argparse
import csv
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
    print(f"PASS: 24 cells, 38 borders, 164 exits, 8 presets, {count} local evidence links")


if __name__ == "__main__":
    try:
        main()
    except (KeyError, OSError, ValueError, TypeError) as error:
        raise SystemExit(f"Evidence mismatch: {error}") from error
