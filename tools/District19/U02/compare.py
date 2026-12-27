"""Compare two complete Win64 routes. Discard invalid runs before writing a report."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import sys

import metrics
from validate import check, require


FIXED = {
    "Later": ("59 Kirova", "June 2024"),
    "Opening": ("59 Kirova", "June 2019"),
    "RearSchool": ("School", "Rear wall"),
    "SchoolCars": ("School", "Parking"),
    "Gate": ("School", "Gate"),
    "District": ("District", "Overview"),
}


def read(path):
    return path.read_text(encoding="utf-8-sig")


def read_run(folder, shadows):
    log = read(folder / "player.log")
    markers = [s for s in log.splitlines() if s.startswith("[Tavda] Contact shadows active=")]
    require(markers == [f"[Tavda] Contact shadows active={shadows}"], "contact shadow state")
    exit_code = int(read(folder / "exit.txt").strip())
    raw = json.loads(read(folder / "TavdaPerformance.json"), object_pairs_hook=metrics.unique)
    report = check(metrics.summarize(raw), metrics.SITES, exit_code, log, "unattended")
    times = [t for v in raw["views"] for t in v["wallMs"][-metrics.STEADY:]]
    totals = metrics.stats(times)
    report["pooled"] = [totals[k] for k in ("p50", "p95", "p99")] + [1000 / totals["mean"]]
    return report


def frame(view):
    name = view["id"]
    if name in FIXED:
        return name, *FIXED[name]
    item = metrics.SITES[view["parcel"]]
    require(name == item["id"] and re.fullmatch(r"[A-Z0-9]+-\d+", name), "invalid parcel ID")
    label = item["address"].removesuffix(", Tavda").removesuffix(" Street")
    description = view.get("editionVisit", item["epoch"])
    return ("House57" if name == "Q02-274846201" else name), label, description


def pair(on, off):
    for key in ("build", "unity", "os", "cpu", "gpu", "driver", "api", "threads", "ramMB", "vramMB",
                "mode", "quality", "frameTiming", "width", "height", "vSync", "targetFps", "development"):
        require(on["run"][key] == off["run"][key], f"different {key}")
    require(on["run"]["utc"] != off["run"]["utc"], "same start timestamp")
    rows = []
    for a, b in zip(on["views"], off["views"], strict=True):
        for key in ("id", "study", "parcel", "position", "forward", "fov"):
            require(a[key] == b[key], f"different {key} for {a['id']}")
        numbers = [[v["steadyMs"]["p95"], v["steadyMs"]["p50"], v["switchMs"]] for v in (a, b)]
        require(all(math.isfinite(t) and t > 0 for seq in numbers for t in seq), "invalid wall time")
        rows.append([*frame(a), *numbers])
    return rows


def render(on, off, gallery=None):
    rows = pair(on, off)
    if gallery:
        require((gallery / "Review.html").is_file(), "missing Review.html")
        manifest = metrics.CATALOGUE.parents[3] / "docs/District19/frames.json"
        views = json.loads(read(manifest))["views"]
        for name, *_ in rows:
            file = gallery / "Player" / (name + ".png")
            require(hashlib.sha256(file.read_bytes()).hexdigest() == views[file.name]["player"],
                    f"invalid gallery image {name}")
    labels = ("Median · ms", "95th percentile · ms", "99th percentile · ms", "Frames per second")
    stats = "".join(f"<div><span>{label}</span><b><i>{a:.2f}</i> / <em>{b:.2f}</em></b></div>"
                    for label, a, b in zip(labels, on["pooled"], off["pooled"], strict=True))
    page = read(Path(__file__).with_name("comparison.html.in"))
    page = page.replace("@STATS@", stats).replace("@GALLERY@", json.dumps(bool(gallery)))
    page = page.replace("@VIEWS@", str(len(rows))).replace("@COUNT@", f"{len(rows)*metrics.STEADY:,}")
    return page.replace("@ROWS@", json.dumps(rows, ensure_ascii=False, allow_nan=False).replace("<", r"\u003c"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("on", type=Path, help="Run with default contact shadows")
    parser.add_argument("off", type=Path, help="Run with -noTavdaSSAO")
    parser.add_argument("output", type=Path, help="New HTML report")
    parser.add_argument("--unattended", required=True, action="store_true",
                        help="Confirm both runs were visible and free of external input")
    parser.add_argument("--gallery", action="store_true", help="Link verified Player PNGs next to Review.html")
    args = parser.parse_args()
    try:
        result = render(read_run(args.on, True), read_run(args.off, False),
                        args.output.parent if args.gallery else None)
        with args.output.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(result)
        return 0
    except (OSError, ValueError, TypeError, KeyError, IndexError, OverflowError) as error:
        print(f"Cannot compare captures: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
