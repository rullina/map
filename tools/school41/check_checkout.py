"""Check the portable Unity inputs without opening the Editor or changing the checkout."""
import argparse
import json
from pathlib import Path
import re
import sys

from check_release import verify

ROOT = Path(__file__).resolve().parents[2]


def require(value, message):
    if not value:
        raise ValueError(message)


def inspect_project(root):
    project = root / "ProjectSettings"
    version = (project / "ProjectVersion.txt").read_text(encoding="utf-8-sig")
    expected = "6000.3.30f1"
    require(f"m_EditorVersionWithRevision: {expected} (2fdaaa454674)" in version, "Recheck the Unity version")
    builds = (project / "EditorBuildSettings.asset").read_text(encoding="utf-8-sig")
    scene = "Assets/Scenes/TavdaMain.unity"
    guid = "8da4c6cf1d862b80259f51f5eab479d3"
    require(re.search(r"- enabled: 1\s+path: " + re.escape(scene) + r"\s+guid: " + guid + r"\b", builds),
            "TavdaMain is missing or disabled in Build Settings")
    require((root / scene).stat().st_size > 0, "Empty TavdaMain scene")
    require(f"guid: {guid}" in (root / (scene + ".meta")).read_text(encoding="utf-8-sig").splitlines(),
            "Scene GUID differs from the build entry")
    packages = root / "Packages"
    manifest = json.loads((packages / "manifest.json").read_text(encoding="utf-8-sig"))
    direct = manifest["dependencies"]
    locked = json.loads((packages / "packages-lock.json").read_text(encoding="utf-8-sig"))["dependencies"]
    require(direct.get("com.unity.render-pipelines.universal") == "17.3.0", "Unexpected URP version")
    require(direct.get("com.unity.ugui") == "2.0.0", "Unexpected uGUI version")
    for name, version in direct.items():
        entry = locked.get(name)
        require(entry and entry["version"] == version and entry["depth"] == 0, f"Unpinned dependency {name}")
    for name, row in locked.items():
        require(row["source"] in ("builtin", "registry"), f"Local or unreviewed package {name}")
        if row["source"] == "registry":
            require(row["url"] == "https://packages.unity.com", f"Unexpected registry for {name}")
        require(re.fullmatch(r"\d+\.\d+\.\d+", row["version"]), f"Unpinned version for {name}")
        for child in row["dependencies"]:
            require(child in locked, f"{name} needs {child}")
    print(f"Unity {expected}. TavdaMain enabled. {len(direct)} direct dependencies, {len(locked)} resolved.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT, help="Map repository root")
    args = parser.parse_args()
    root = args.root.resolve()
    try:
        inspect_project(root)
        verify(root)
    except (OSError, ValueError, KeyError, TypeError, RuntimeError) as error:
        sys.exit(f"Checkout check failed: {error}")


if __name__ == "__main__":
    main()
