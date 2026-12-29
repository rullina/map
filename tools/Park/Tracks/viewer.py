"""Build the local 40 mm Q17 demonstration from a checked trial directory."""
import argparse
from pathlib import Path

from trial_validation import render_page, validate_trial


def viewer(directory):
    path = Path(directory)
    mesh, probe = validate_trial(path, depth_mm=40, viewer=True)
    template = Path(__file__).with_name("section.html").read_text(encoding="utf-8")
    page = render_page(template, mesh, probe)
    with (path/"index.html").open("x",encoding="utf-8",newline="\n") as f:
        f.write(page)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    try:
        viewer(args.directory)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
