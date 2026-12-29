"""Generate and verify the standalone District20 walkthrough from joined data."""

import argparse
from collections import Counter
import csv
import hashlib
import io
import itertools
import json
import math
from pathlib import Path
import re
import runpy
import tempfile
from urllib.parse import unquote, urlsplit


BASE = "92171e2e7e972a722d7db0bbd7ddc585fe150211"
TEMPLATE = "docs/District19/Walkthrough.html"
DISTRICT = "Assets/StreamingAssets/quarters/district.json"
BORDERS = "docs/District20/borders.csv"
GRID = "map/cells.csv"
BOOTSTRAP = "Assets/Scripts/Tavda/TavdaWorldBootstrap.cs"
PARCELS = "Assets/StreamingAssets/Details/parcels.json"
PROJECT = "tools/District19/Walkthrough/parcels.py"
SHEET = "docs/District20/Walkthrough.html"
PINS = {
    TEMPLATE: "b1c52bf2714d9524032cd149875531888cbc25bd5550fa6c268beb946096480b",
    PROJECT: "f3363767b920864c8fd35c39ea886e29fa8290e02435481db164e46ac002808d",
}
TILE_M = 300
Q32 = "Q32"
NORTH = "Q33"
Q32_EXITS = 7


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def rows(raw, columns):
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig")), strict=True)
    require(reader.fieldnames is not None and set(columns) <= set(reader.fieldnames)
            and len(set(reader.fieldnames)) == len(reader.fieldnames), f"Missing or repeated CSV columns: {columns}")
    for row in reader:
        require(None not in row and None not in row.values(), f"Malformed CSV row {reader.line_num}")
        yield row


def cell_grid(raw, cells):
    grid = {}
    for row in rows(raw, ("id", "xmin", "zmin", "xmax", "zmax")):
        cell = row["id"]
        if cell in cells:
            x, z, east, south = (int(row[key]) for key in ("xmin", "zmin", "xmax", "zmax"))
            require(cell not in grid and east - x == south - z == TILE_M,
                    f"Duplicate or invalid bounds for {cell}")
            grid[cell] = [x, z]
    require(grid.keys() == set(cells) and len({tuple(xz) for xz in grid.values()}) == len(grid),
            "Missing or overlapping district grid positions")
    return grid


def shared_edges(grid):
    pairs = {}
    for (a, (x, z)), (b, (u, v)) in itertools.combinations(sorted(grid.items()), 2):
        if z == v and abs(x - u) == TILE_M:
            pairs[a, b] = (0, max(x, u), z)
        elif x == u and abs(z - v) == TILE_M:
            pairs[a, b] = (1, max(z, v), x)
    return pairs


def route_evidence(district, borders, grid, previous):
    cells, exits = district["cells"], district["exits"]
    historic_cells = set(previous["cells"])
    require(isinstance(cells, list) and len(cells) == len(historic_cells) + 1
            and set(cells) == historic_cells | {Q32}, "Expected all District19 cells plus Q32")
    require(isinstance(exits, list), "Expected a list of route exits")
    expected = shared_edges(grid)
    q32_pair = (Q32, NORTH)
    require({pair for pair in expected if Q32 in pair} == {q32_pair},
            "Expected Q32 to join only Q33")
    require(len(expected) == 39, "Expected 39 internal borders")
    require(grid[Q32] == [grid[NORTH][0], grid[NORTH][1] + TILE_M], "Expected Q33 north of Q32")
    for i, row in enumerate(exits, 1):
        require(isinstance(row, list) and len(row) == 6, f"Malformed exit {i}")
        a, b, way, x, z, heading = row
        require(a in grid and b in grid and a < b and (a, b) in expected, f"Invalid pair at exit {i}")
        require(isinstance(way, str) and re.fullmatch(r"[0-9]+", way)
                and all(type(v) in (int, float) and math.isfinite(v) for v in (x, z, heading))
                and 0 <= heading < 360, f"Invalid way or pose at exit {i}")
        normal, boundary, start = expected[a, b]
        across, along = ((x, z) if normal == 0 else (z, x))
        require(abs(across - boundary) <= 0.001 and start - 0.001 <= along <= start + TILE_M + 0.001,
                f"Exit {i} is off its shared edge")
    positions = {(a, b, way, x, z) for a, b, way, x, z, _ in exits}
    require(len(positions) == len(exits), "Duplicate shared exit")
    actual = Counter(tuple(row[:2]) for row in exits)
    counts = {}
    for row in rows(borders, ("tile", "neighbor", "exits", "buffer checks", "issues")):
        pair = tuple(sorted((row["tile"], row["neighbor"])))
        n = int(row["exits"])
        require(pair in expected and pair not in counts and n >= 0, f"Bad or repeated border {pair}")
        require(row["buffer checks"].strip() and not row["issues"].strip(), f"Unresolved border {pair}")
        counts[pair] = n
    require(counts.keys() == expected.keys() and all(actual[pair] == n for pair, n in counts.items()),
            "borders.csv pairs or exit counts differ from district.json")
    require(actual[q32_pair] == Q32_EXITS, f"Expected {Q32_EXITS} internal Q32/Q33 exits")
    historical = {tuple(row) for row in previous["exits"]}
    require({tuple(row) for row in exits if Q32 not in row[:2]} == historical,
            "District19 exits changed. Review the route scope before generating District20")
    x, z = grid[Q32]
    return {
        "cells": len(cells), "borders": len(counts), "exits": len(exits), "legs": 2 * len(exits),
        "q32": {"cell": Q32, "north": NORTH, "bounds": [x, z, x + TILE_M, z + TILE_M],
                "exits": actual[q32_pair], "legs": actual[q32_pair] * 2},
    }


def presets(raw, previous):
    source = raw.decode("utf-8-sig")
    street = re.findall(r'Street\("([^"]+)",([^;]+)\);', source)
    survey = re.findall(r'Survey\("([^"]+)",\s*new Vector3\(([^)]+)\),\s*new Vector3\(([^)]+)\),([^;,]+)(?:,true)?\);', source)
    require(len(survey) == len(re.findall(r'^\s*Survey\("', source, re.M)), "Unparsed survey preset")
    for name, calls in (("presets", street), ("survey", survey)):
        original_names = [row[0] for row in previous[name]]
        require([row[0] for row in calls[:len(original_names)]] == original_names,
                f"District19 {name} menu order changed")
    def coordinates(args):
        return [float(value.strip().removesuffix("f")) for arg in args for value in arg.split(",")]
    return ([[name, *coordinates(args)] for name, *args in calls] for calls in (street, survey))


def replace(html, old, new):
    require(html.count(old) == 1, f"Missing or repeated template anchor {old[:100]!r}")
    return html.replace(old, new, 1)


def payload_slot(html, name):
    marker = f'<script id="{name}" type="application/json">'
    require(html.count(marker) == 1, f"Missing or repeated {name} data slot")
    return re.search(re.escape(marker) + r"(.*?)</script>", html, flags=re.S)


def validate_links(root, html):
    for href in re.findall(r'<a href="([^"]+)"', html):
        url = urlsplit(href)
        require(not url.scheme and not url.netloc and not url.query, f"Expected local evidence link {href}")
        target = (root / Path(SHEET).parent / unquote(url.path)).resolve()
        require(target.is_relative_to(root) and target.is_file(), f"Missing local evidence link {href}")


def render(root, raw):
    raw = {path: data.replace(b"\r\n", b"\n") for path, data in raw.items()}
    for path, expected in PINS.items():
        require(sha256(raw[path]) == expected, f"Unexpected source at {path}. Verify the template and inspection snapshot against the pinned inputs")
    html = raw[TEMPLATE].decode("utf-8")
    previous = json.loads(payload_slot(html, "evidence")[1])
    district = json.loads(raw[DISTRICT])
    cells, exits = district["cells"], district["exits"]
    require(isinstance(cells, list) and all(isinstance(cell, str) for cell in cells), "Invalid district cells")
    grid = cell_grid(raw[GRID], cells)
    evidence = route_evidence(district, raw[BORDERS], grid, previous)
    street, survey = presets(raw[BOOTSTRAP], previous)
    exit_index = {tuple(row): i for i, row in enumerate(exits, 1)}
    guided_exits = [10, 18, 21, 1, 4, 7, 0, 27]
    matching_rows = [exit_index[tuple(previous["exits"][i-1])] if i else None for i in guided_exits]

    parcels = runpy.run_path(str(root / PROJECT))
    inspection = parcels["project"](raw[PARCELS], cells)
    encode = parcels["encode"]
    hashes = {path: sha256(data) for path, data in raw.items()}
    route_source = {"sha256": sha256(encode(hashes).encode("ascii")), "inputs": hashes}
    data = {**previous, "cells": cells, "exits": exits, "bounds": grid, "stats": evidence,
            "presets": street, "survey": survey, "streetExitRows": matching_rows, "source": route_source}
    for name, payload in (("evidence", data), ("inspections", inspection)):
        slot = payload_slot(html, name)
        html = html[:slot.start(1)] + encode(payload) + html[slot.end(1):]
    return update_shell(html, evidence), evidence, route_source


def update_shell(html, evidence):
    q32 = evidence["q32"]
    stats_line = f'{evidence["cells"]} cells · {TILE_M} m each · dots mark {evidence["exits"]} exits'
    q32_line = f'{q32["cell"]} / {q32["north"]} · {q32["exits"]} exits · {q32["legs"]} one-way references'
    changes = (
        ("<title>Tavda · District walkthrough</title>", "<title>Tavda · District 20 walkthrough</title>"),
        ("<span>District 19</span>", "<span>District 20</span>"),
        ('<svg id="map" viewBox="-5 -5 310 210"', '<svg id="map"'),
        ("24 cells · 300 m each · dots mark 164 exits", stats_line),
        ('<button id="properties"', f'<button id="q32" style="width:100%;margin:-8px 0 16px">{q32_line}</button>\n'
         '<button id="properties"'),
        ("Player controls &amp; original evidence", "Player controls &amp; route evidence"),
        ('<h3 class="footerNote">Scripted reference · District 19 · 27 Dec 2026</h3>',
         '<h3 class="footerNote">District 20 route data</h3>\n'
         f'<p>{stats_line.split(" · ")[0]} · {evidence["borders"]} internal borders · '
         f'{evidence["legs"]} one-way references. Record your walk results for the build you test.</p>\n'
         '<h3 class="footerNote">Historical scripted reference · District 19 · 27 Dec 2026</h3>'),
        ('href="../District15/borders.csv"', 'href="borders.csv"'),
        ('>Desktop report</a>', '>District 19 desktop report</a>'),
        ('Issue 46 · Windows desktop', 'Windows desktop'),
        ('const base="308c627be6149702612258d82ec5e3fb83acad2b";', f'const base="{BASE}";'),
        ('"tavda-walkthrough-v2"', '"tavda-district20-walkthrough-v1"'),
        ('grade?0:[10,18,21,1,4,7,0,27][i]', 'grade?null:E.streetExitRows[i]'),
        ("const project=([x,z])=>[(x+1969)/6,(z+1106)/6];",
         "const bounds=Object.values(E.bounds), xs=bounds.map(p=>p[0]), zs=bounds.map(p=>p[1]);\n"
         "  const left=Math.min(...xs), north=Math.min(...zs);\n"
         "  const project=([x,z])=>[(x-left)/6,(z-north)/6];\n"
         "  const [w,h]=project([Math.max(...xs)+300,Math.max(...zs)+300]);\n"
         "  $('map').setAttribute('viewBox',[-5,-5,w+10,h+10].join(' '));"),
        ("+' properties, 36 other presets and 328 one-way crossing references'",
         "+' properties, '+(stops.size-parcelIds.length-E.stats.legs)+' other presets and '+E.stats.legs+' one-way crossing references'"),
        ("$('browse').onclick=()=>{search();$('library').showModal();$('query').focus()};",
         "function openLibrary(){search();$('library').showModal();$('query').focus()}\n"
         "$('browse').onclick=openLibrary;\n"
         "$('q32').onclick=()=>{$('cell').value=E.stats.q32.cell;$('kind').value='Crossing';"
         "$('query').value='';openLibrary()};"),
        ("cellAt(...p)+", "(cellAt(...p)||'Outside district')+"),
        ("cellAt(...q)+", "(cellAt(...q)||'Outside district')+"),
        ("observed.length+' of 328 exact reference legs",
         "observed.length+' of '+E.stats.legs+' exact reference legs"),
        ("    'Camera checks exclude physical walking and continuous street-to-room routes.'];",
         "    E.stats.q32.cell+' / '+E.stats.q32.north+' · '+observed.filter(row=>"
         "stops.get(row.id).cells.includes(E.stats.q32.cell)).length+' of '+E.stats.q32.legs+' legs with a human check.',\n"
         "    'Camera checks exclude physical walking and continuous street-to-room routes.'];"),
        ("SCRIPTED REFERENCE ONLY  /  District 19", "HISTORICAL SCRIPTED REFERENCE  /  District 19"),
        ("reference:{report:'docs/District19/Desktop.md',source:'Assets/StreamingAssets/quarters/district.json',scriptedLegs:328,scriptedInteriorViews:105},",
         f"routeEvidence:{{district:'{DISTRICT}',borders:'{BORDERS}',...E.stats,...E.source}},\n"
         "    historicalReference:{report:'docs/District19/Desktop.md',district:19,scriptedLegs:328,scriptedInteriorViews:105},"),
        ("link.download='Tavda-review-'", "link.download='Tavda-District20-review-'"),
        ("  const legacy=data.schema==='tavda-walkthrough-v1';\n"
         "  requireValue((legacy||data.schema===schema)&&data.base===base);",
         "  requireValue(data.schema===schema&&data.base===base&&data.routeEvidence?.sha256===E.source.sha256);"),
        ("  if(!legacy)requireValue(data.inspectionManifest", "  requireValue(data.inspectionManifest"),
        ("    requireValue(data.stops[i].id===id);\n"
         "    if(legacy){\n"
         "      requireValue(!property&&ownerDecision===undefined);\n"
         "      ownerDecision='';\n"
         "    }else{\n"
         "      str(ownerDecision,1500);\n"
         "      requireValue(property||ownerDecision==='');\n"
         "    }\n"
         "    if(property){\n"
         "      const saved=data.stops[i], canonical=stops.get(id);\n"
         "      requireValue(saved.kind==='Property'&&saved.pose===canonical.pose&&saved.menu===canonical.menu&&\n"
         "        saved.name===canonical.name&&JSON.stringify(saved.cells)===JSON.stringify(canonical.cells)&&\n"
         "        Object.keys(canonical.source).every(k=>JSON.stringify(saved.source[k])===JSON.stringify(canonical.source[k])));\n"
         "    }",
         "    str(ownerDecision,1500);\n"
         "    requireValue(property||ownerDecision==='');\n"
         "    const saved=data.stops[i], canonical=stops.get(id);\n"
         "    requireValue(Object.keys(canonical).filter(k=>k!=='source').every(k=>"
         "JSON.stringify(saved[k])===JSON.stringify(canonical[k]))&&\n"
         "      Object.keys(canonical.source).every(k=>JSON.stringify(saved.source[k])===JSON.stringify(canonical.source[k])));"),
        ("Check the file format, baseline and property snapshot.", "Use an export from this District 20 route and inspection snapshot."),
    )
    for old, new in changes:
        html = replace(html, old, new)
    return html


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root", type=Path, default=Path.cwd(), help="Integration checkout")
    cli.add_argument("--check", action="store_true", help="Require an up-to-date sheet without writing")
    args = cli.parse_args()
    root = args.root.resolve()
    paths = (TEMPLATE, DISTRICT, BORDERS, GRID, BOOTSTRAP, PARCELS, PROJECT)
    raw = {path: (root / path).read_bytes() for path in paths}
    html, stats, source = render(root, raw)
    validate_links(root, html)
    expected = html.encode("utf-8")
    require(all((root / path).read_bytes() == data for path, data in raw.items()), "Inputs changed during generation. Retry")
    output = root / SHEET
    if args.check:
        require(output.is_file() and output.read_bytes().replace(b"\r\n", b"\n") == expected,
                f"{SHEET} is missing or stale. Regenerate it")
    else:
        output.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=output.parent, prefix=".walkthrough-", delete=False) as temporary:
            temp = Path(temporary.name)
            temporary.write(expected)
        try:
            temp.replace(output)
        finally:
            temp.unlink(missing_ok=True)
    print(json.dumps({"status": "pass", "sheet": SHEET, "sheetSha256": sha256(expected),
                      "baselineRevision": BASE, **stats, "routeEvidence": source}, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (KeyError, OSError, ValueError, TypeError) as error:
        raise SystemExit(f"Walkthrough evidence mismatch: {error}") from error
