"""Compare a Q17 trial with the pinned surfaces and wheel probes."""
import argparse
from decimal import Decimal, InvalidOperation
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path
import re


def depth_metres(depth_mm):
    """Validate the Python API before sampling. Zero is an explicit control."""
    if type(depth_mm) in (int, float) and depth_mm >= 0:
        try:
            metres = depth_mm / 1000
        except OverflowError:
            pass
        else:
            if isfinite(metres) and (metres or depth_mm == 0):
                return metres
    raise ValueError("Supply a finite nonnegative depth in mm representable in metres")


def parse_depth_mm(text):
    """Keep argparse from silently converting a tiny nonzero value to the control."""
    try:
        value = float(text)
        if value == 0 and Decimal(text) != 0:
            raise ValueError
        depth_metres(value)
    except (ValueError, OverflowError, InvalidOperation) as exc:
        raise argparse.ArgumentTypeError("Invalid trial depth in mm") from exc
    return value


def _unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("Duplicate JSON key")
    return obj


def _match(actual, expected, path):
    # Exact replay of the local exporter. In particular, True must not match 1.
    if type(actual) is type(expected):
        if isinstance(expected, dict):
            if actual.keys() == expected.keys():
                for key, value in expected.items():
                    _match(actual[key], value, f"{path}.{key}")
                return
        elif isinstance(expected, list):
            if len(actual) == len(expected):
                for i, value in enumerate(expected):
                    _match(actual[i], value, f"{path}[{i}]")
                return
        elif actual == expected:
            return
    raise ValueError(f"{path} differs from the pinned trial")


def validate_trial(directory, *, depth_mm, viewer=False):
    """Replay the pinned sources, then return the exact decoded mesh/probe checked.

    The export audit requires all five files. The viewer also accepts a standalone
    pair with the original section digest. Check any supplied sidecars as well.
    """
    depth = depth_metres(depth_mm)
    if viewer and depth != .04:
        raise ValueError("The Q17 viewer requires the 40 mm demonstration")

    # The generator imports only the depth guards above. Never load code from
    # the trial directory. Replay from the checkout before reading trial JSON.
    from run import generate
    reference = generate(depth_mm=depth_mm)
    directory = Path(directory)
    inputs = {}
    for name in reference:
        try:
            inputs[name] = (directory / name).read_bytes()
        except FileNotFoundError:
            if not viewer or name in ("mesh.json", "probe.json"):
                raise ValueError(f"Missing {name}") from None

    def checked(name, expected):
        try:
            actual = json.loads(inputs[name], object_pairs_hook=_unique)
        except (ValueError, RecursionError) as exc:
            raise ValueError(f"{name}: {exc}") from exc
        _match(actual, expected, name)
        return actual

    if "sections.json" in inputs:
        checked("sections.json", json.loads(reference["sections.json"]))
    mesh = checked("mesh.json", json.loads(reference["mesh.json"]))
    expected = json.loads(reference["probe.json"])
    # Whitespace and object order can vary. Bind both hashes to the raw files
    # only after all their values have matched the independent source replay.
    for stem in ("sections", "mesh"):
        name = stem + ".json"
        expected[stem + "_sha256"] = sha256(inputs.get(name, reference[name])).hexdigest()
    probe = checked("probe.json", expected)
    if "wheel.json" in inputs:
        checked("wheel.json", json.loads(reference["wheel.json"]))
    if "wheel.svg" in inputs and inputs["wheel.svg"] != reference["wheel.svg"]:
        raise ValueError("wheel.svg differs from the pinned trial")
    return mesh, probe


def render_page(template, mesh, probe):
    """Substitute each original script placeholder once, never inside JSON."""
    values = {"@@MESH@@": mesh, "@@PROBE@@": probe}
    if any(template.count(tag) != 1 for tag in values):
        raise ValueError("Expected one mesh and one probe placeholder")

    def literal(match):
        text = json.dumps(values[match[0]], separators=(",", ":"), ensure_ascii=True,
                          allow_nan=False)
        return text.replace("<", r"\u003c")

    return re.sub(r"@@(?:MESH|PROBE)@@", literal, template)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--depth-mm", required=True, type=parse_depth_mm)
    args = parser.parse_args()
    try:
        validate_trial(args.directory, depth_mm=args.depth_mm)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    print(f"Q17 trial verified, {args.depth_mm:g} mm. Five files in {args.directory}")
