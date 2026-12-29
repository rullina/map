"""In-memory Q17 trial shared by the 40 mm contact and drainage checks."""
from functools import lru_cache
from pathlib import Path


@lru_cache(maxsize=1)
def trial():
    from run import generate
    return generate(depth_mm=40)


def write_csv(data):
    import argparse
    parser = argparse.ArgumentParser(description="Export the static Q17 comparison")
    parser.add_argument("output", type=Path)
    target = parser.parse_args().output
    with target.open("xb") as stream:
        stream.write(data)
