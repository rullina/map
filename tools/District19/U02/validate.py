"""Extra checks for a District 19 D3D11 benchmark. Use a trusted checkout matching the build."""
import argparse
import json
import math
import sys
from pathlib import Path

ROW = {"K63-274846219", "K65-274846224", "K67-274846228"}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def check(summary, catalog, player_exit, log, mode):
    require(player_exit == 0, "Player exit")
    require(mode == "unattended", "scripted or unknown input")
    require(log.splitlines().count("[Performance] COMPLETE") == 1 and
            "[Performance] FAIL" not in log, "inconsistent Player completion")
    run = summary["run"]
    require(run["cells"] == 24, "district size")
    require((run["width"], run["height"], run["api"], run["mode"]) ==
            (1600, 900, "Direct3D11", "Windowed"), "different review profile")
    ids = [p["id"] for p in catalog]
    require(len(ids) > 0 and len(set(ids)) == len(ids), "visit catalogue")
    linked = [p["id"] for p in catalog if p.get("edition") == "Kirova63-67"]
    require(set(linked) == ROW, "wrong Kirova edition")
    require(len(summary["views"]) == len(ids) + 6, "route size")
    for i, p in enumerate(catalog):
        v = summary["views"][i + 2]
        name = p["id"]
        require(v["id"] == name and v["parcel"] == i, "visit order")
        eye = p["front_eye"]
        delta = [t - x for t, x in zip(p["target"], eye, strict=True)]
        length = math.hypot(*delta)
        require(length > 0, "invalid sightline")
        forward = [d / length for d in delta]
        fov = p.get("verticalFov", 0)
        require(math.dist(v["position"], eye) < .001 and
                math.dist(v["forward"], forward) < .0001 and
                abs(v["fov"] - (fov if fov > 0 else 46)) < .001, f"{name} camera mismatch")
        if name in ROW:
            v["editionVisit"] = "first selection" if name == linked[0] else "sibling revisit"
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("map", type=Path)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--player-exit", required=True, type=int)
    parser.add_argument("--input-mode", required=True, choices=("unattended", "scripted", "unknown"))
    args = parser.parse_args()
    sys.path.insert(0, str(args.map / "tools/District19/U02"))
    try:
        import metrics
        def read(path):
            return json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=metrics.unique)
        log = (args.folder / "player.log").read_text(encoding="utf-8-sig", errors="replace")
        report = metrics.summarize(read(args.folder / "TavdaPerformance.json"))
        result = check(report, read(metrics.CATALOGUE)["objects"], args.player_exit, log, args.input_mode)
        print(json.dumps(result, allow_nan=False, indent=2))
        return 0
    except (ValueError, OSError, KeyError, IndexError, TypeError, ImportError, OverflowError) as error:
        print(f"Invalid review: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())