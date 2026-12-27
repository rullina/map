"""Read-only Q03 audit. Python 3.10+. Output excludes house numbers."""
from pathlib import Path
import csv
import hashlib
import json
import math
import re
import sys

root = Path(sys.argv[1] if len(sys.argv) > 1 else "D:/Unity/Projects/map")
source = Path(sys.argv[2] if len(sys.argv)>2 else root.parent) / "Tavda-Q03-draft/map.json"
evidence = root / "docs/District15/Sources/Q03/properties"
stream = root / "Assets/StreamingAssets/Paired/Q03"
scripts = root / "Assets/Scripts/Tavda"
sample = {274469320: "Kirova", 274469324: "Kirova",
          274846218: "Pushkina", 274846223: "Pushkina", 274846110: "Zavodskaya"}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def read(path):
    return path.read_text(encoding="utf-8-sig")


def one(rows, key, way):
    matches = [x for x in rows if str(x[key]) == str(way)]
    require(len(matches) == 1, f"{way} has {len(matches)} records for {key}")
    return matches[0]


def formatter(code):
    # Interpret only the literal prefix switches in Views. Reject unknown syntax.
    block = code.split("public void Views(", 1)[1].split("string label=s.label;", 1)[1]
    body, tail = block.split("list.Add(", 1)
    require('Name=title+" · "+label,' in tail, "Inspect changed view name")
    body = re.fullmatch(r'\s*if\s*\(Cell=="Q03"\)\s*\{([^{}]*)\}\s*', body)[1]
    rules = []
    lines = body.strip().splitlines()
    for i, line in enumerate(lines[:-1]):
        m = re.fullmatch(r'(else )?if \(label.StartsWith\("([A-Z])"\)\) label="([A-Za-z]+) "\+label.Substring\(1\);', line.strip())
        require(m and bool(m[1]) == bool(i), "Inspect changed prefix logic")
        rules.append((m[2], m[3]))
    fallback = re.fullmatch(r'else label="([A-Za-z]+) "\+label;', lines[-1].strip())[1]

    def render(label):
        for prefix, street in rules:
            if label.startswith(prefix):
                return street + " " + label[1:]
        return fallback + " " + label
    return render


def geometry(way, site, obj):
    doc = read(evidence / ("SOUTH.md" if sample[way] == "Kirova" else "SIDE.md"))
    section = doc.split(f"[{way}]", 1)[1].split("\n#", 1)[0]
    m = re.search(r"([\d.]+) × ([\d.]+) m(?:,| at) ([\d.]+)°", section)
    width, depth, bearing = map(float, m.groups())
    prefab = read(root / "Assets/Q03Pairs/Resources" / (site["resource"] + ".prefab"))
    transforms = [b for b in prefab.split("--- !u!") if "m_Father: {fileID: 0}" in b]
    require(len(transforms) == 1, f"{way} root")

    def vector(field):
        line = transforms[0].split("m_Local" + field + ": {", 1)[1].split("}", 1)[0]
        return [float(v.split(":")[1]) for v in line.split(",")]

    x, y, z = vector("Position")
    a, b, c, w = vector("Rotation")
    yaw = 2 * math.atan2(b, w)
    require(vector("Scale") == [1, 1, 1] and abs(a)+abs(c) < 1e-6, f"{way} transform")
    require(math.dist([x, y, z], site["position"]) < .001, f"{way} placement")
    for target in [site["yaw"], 180 - bearing]:
        require(abs(math.remainder(math.degrees(yaw)-target, 360)) < .1, f"{way} yaw")
    sizes = re.findall(r"m_Size: \{x: ([\d.]+), y: [\d.]+, z: ([\d.]+)\}", prefab)
    # SIDE.md and the placement file specify two equal sections here.
    sections = 2 if way == 274846110 else 1
    require(sum(math.dist([float(u), float(v)], [width/sections, depth]) < .001
                for u, v in sizes) == sections, f"{way} main box")
    errors = []
    for angle, length in [(yaw, width), (yaw+math.pi/2, depth)]:
        coords = [(px-x)*math.cos(angle)-(pz-z)*math.sin(angle) for px, pz in obj["points"]]
        errors.append(abs(max(coords)-min(coords)-length))
        require(abs(max(coords)+min(coords)) < .02, f"{way} center")
    require(max(errors) < .02, f"{way} mapped span")
    return f"{width:.2f} x {depth:.2f} m, max span delta {1000*max(errors):.1f} mm"


def main():
    require(hashlib.sha256(source.read_bytes()).hexdigest() ==
            "5528b4cbb2a8bc1c500fdd9ae4dce3ae6223cf2a44db63877a69d729e51e31e7",
            "Raw address source changed. Review the new snapshot.")
    ways = {w["id"]: w for w in json.loads(read(source))["elements"] if w["type"] == "way"}
    roads = list(csv.DictReader(read(root / "docs/Q03/roads.csv").splitlines()))
    objects = json.loads(read(root / "tools/Q03/osm.json"))["objects"]
    sites = json.loads(read(stream / "sites.json"))["sites"]
    manifest = json.loads(read(root / "Assets/Q03Pairs/replacement.json"))
    code = read(scripts / "TavdaNeighborhood.cs")
    actual = formatter(code)
    # In-memory comparison only. No checkout writes.
    before = 'else label="Kirova "+label;'
    extra = ''.join(f'else if (label.StartsWith("{k}")) label="{s} "+label.Substring(1);\n'
                    for k, s in [('K', 'Pushkina'), ('Z', 'Zavodskaya')]
                    if f'label.StartsWith("{k}")' not in code)
    trial = formatter(code.replace(before, extra+before))
    for label, expected in [('P0', 'Proletarskaya 0'), ('U0', 'Uritskogo 0'), ('0A', 'Kirova 0A')]:
        require(actual(label) == trial(label) == expected, "Prefix control changed")
    failures = 0
    for way, expected in sample.items():
        site = one(sites, "id", way)
        obj = one(objects, "id", way)
        entry = one(manifest["entries"], "way", way)
        raw = ways[way]
        number = raw["tags"]["addr:housenumber"]
        street = raw["tags"]["addr:street"]
        require(any(r["name"].split()[0] == expected and
                    ways[int(r["way"])]["tags"].get("name") == street for r in roads),
                f"{way} source street")
        require(raw["version"] == obj["version"] and obj["tags"]["addr:housenumber"] == number,
                f"{way} frozen record")
        require(site["resource"] == f"Q03/Q03-{way}" and entry["label"] == site["label"]
                and manifest["removeProxyIDs"].count(way) == 1, f"{way} replacement")
        measure = geometry(way, site, obj)
        label = site["label"]
        target = expected + " " + number
        require(trial(label) == target, f"{way} trial mismatch")
        result = actual(label)
        failures += result != target
        print(way, expected, measure, "menu", result.split()[0], "PASS" if result == target else "FAIL")
    print(f"Current menu failures {failures}/{len(sample)}. In-memory trial passed all five and three controls.")
    return int(bool(failures))


if __name__ == "__main__":
    sys.exit(main())
