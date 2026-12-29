"""Render the central transverse cuts of two synthetic meshes as a local HTML file."""
import argparse
import json
from pathlib import Path

from pothole import build
from swale import EXAMPLE, section

HERE = Path(__file__).resolve().parent


def profiles():
    road = build(json.loads((HERE / "example.json").read_bytes()), depth_m=.05)
    assert road["grade_xz"] == [.02, -.015]
    # At Z = 0 the seam, lip, floor and low point form a connected
    # chain of triangle edges. Extend only the original plane outside.
    cut = sorted([x, y] for x, y, z in road["vertices"] if z == 0)
    assert len(cut) == 7 and cut[3] == [.04, -.0492]
    road_line = [[-1.7, -.034], *cut, [1.7, .034]]
    channel = section(EXAMPLE.mesh(), 6.)["top"]
    return [dict(points=road_line, grade=.02, centre=.04, depth=.05, width=1.2, span=1.1),
            dict(points=channel, grade=0, centre=0, depth=.25, width=2., span=1.55)]


def render():
    page = (HERE / "section.html").read_text(encoding="utf8")
    data = json.dumps(profiles(), allow_nan=False, separators=(",", ":"))
    return page.replace("@@PROFILES@@", data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    path = parser.parse_args().output
    content = render()
    with path.open("x", encoding="utf8", newline="\n") as stream:
        stream.write(content)
