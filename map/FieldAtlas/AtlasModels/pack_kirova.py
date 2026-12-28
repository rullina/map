"""Append the 20 District 19 property inspectors after models.js via legacy drafts.js."""

import argparse
from pathlib import Path
import re

import pack
from pack import require


# Freeze the reviewed IDs. Additional handoffs require a new catalog review.
ADDITIONAL = {
    "Q14-274846259", "Q15-273447653", "Q17-129176945", "Q20-129176850",
    "Q22-274846127", "Q23-274254813", "Q34-336079959", "K53-274846187",
    "K61-274846215", "K63-274846219", "K65-274846224", "K67-274846228",
    "Q06-129704237", "P31A-274846130", "P33-274846134", "Q01P-274846184",
    "P31-274846129", "Q01-274846178", "Q03-274846233", "Q04-128848219",
}


def records(root):
    lots = pack.read(root / "parcels.json")["objects"]
    pins = pack.read(root.parents[2] / "docs/District16/sources.json")
    core = set(pack.PARCELS.values()) - {pack.PARCELS["fire59"]}
    sources = pack.unique((lot["id"], lot) for lot in lots)
    require(len(lots) == 26 and sources.keys() == core | ADDITIONAL, "Unexpected district IDs")
    used = {k.casefold() for k in (*pack.PARCELS, *pack.OBJECTS)}
    features = set()
    rows = []
    for source, lot in sources.items():
        key, feature = source.split("-")
        require(re.fullmatch(r"[KPQ][0-9]{2}[AP]?", key), source)
        require(key.casefold() not in used and feature not in features, f"Duplicate ID: {source}")
        used.add(key.casefold())
        features.add(feature)
        pin = pins[key]
        mesh = lot["glb"]
        require(mesh["file"] == source + ".bytes", source)
        require(re.fullmatch(r"[a-f0-9]{64}", mesh["source"]) and mesh["source"] == pin["glb"],
                f"GLB digest mismatch: {source}")
        require(lot["cell"] == pin.get("cell", key) and lot.get("edition") == pin.get("edition"),
                f"Cell or edition mismatch: {source}")
        require(lot.get("verticalFov") == pin.get("verticalFov"), f"FOV mismatch: {source}")
        if source in core:
            continue
        require(lot.get("replaces") == pin.get("replaces"), f"Replacement mismatch: {source}")
        if "replaces" in pin:
            require(pin["replaces"] == int(feature) and lot["epoch"] == pin["epoch"], source)
        row = pack.property_record(key, lot)
        row[3].update(glbSha256=pin["glb"], placementSha256=pin["placement"])
        rows.append(row)
    require(len(rows) == 20, "Expected 20 additional inspections")
    return rows


def build(root, dest):
    rows = records(root)
    models = dest / "models"
    models.mkdir(exist_ok=True, parents=True)
    catalog = {}
    for key, mesh, lot, meta in rows:
        data = pack.payload(root, key, mesh, lot, meta)
        (models / (key + ".js")).write_bytes(data)
        catalog[key] = meta
        print(key, meta["triangles"], meta["textures"], len(data), flush=True)
    script = "Object.assign(window.TAVDA_MODELS," + pack.compact(catalog) + ");\n"
    (dest / "drafts.js").write_bytes(script.encode("utf-8"))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    inputs = cli.add_mutually_exclusive_group()
    inputs.add_argument("--project", type=Path, default=pack.PROJECT)
    inputs.add_argument("--details", type=Path, help="Project Assets/StreamingAssets/Details")
    cli.add_argument("--out", type=Path, default=pack.HERE / "dist")
    args = cli.parse_args()
    details = args.details or args.project / "Assets/StreamingAssets/Details"
    build(details.resolve(), args.out.resolve())
