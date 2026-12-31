"""Check the private School41 preview without opening a Unity project."""
import argparse
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASE = "ea55667ce9788703cc3e03d08f2e7d652878b6b7"


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def source_hash(path):
    data = path.read_bytes().replace(b"\r\n", b"\n")
    if path.suffix == ".meta":
        data = b"\n".join(line.rstrip() for line in data.splitlines())
    return hashlib.sha256(data.rstrip() + b"\n").hexdigest()


def checked(root, name):
    path = (root / name).resolve()
    if not path.is_relative_to(root) or Path(name).is_absolute() or not path.is_file():
        raise ValueError(f"Missing or unexpected path {name}")
    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, nargs="?", default=ROOT.parent)
    parser.add_argument("--evidence", action="store_true", help="Verify private player and native receipts")
    args = parser.parse_args()
    folder = args.folder.resolve()
    inventory = load(HERE / "sources.json")
    if inventory["base"] != BASE:
        raise ValueError("Wrong preview base")
    for key, checksum in inventory["sources"].items():
        for directory in (ROOT, folder / "Unity"):
            if source_hash(checked(directory, key)) != checksum:
                raise ValueError(f"Runtime source changed at {directory / key}")
    for key, checksum in inventory["private"].items():
        if digest(checked(folder / "Unity", key)) != checksum:
            raise ValueError(f"Local content changed at {key}")
        if key.startswith("Assets/StreamingAssets/") and not key.endswith(".meta"):
            if digest(checked(folder / "Win64/Tavda_Data", key[7:])) != checksum:
                raise ValueError(f"Player content changed at {key}")
    for file in ("q32_ground.bytes", "q32_override.json"):
        key = "StreamingAssets/quarters/" + file
        expected = digest(checked(ROOT / "Assets", key))
        for directory in ("Unity/Assets", "Win64/Tavda_Data"):
            if digest(checked(folder / directory, key)) != expected:
                raise ValueError("Changed Q32 data")
    print("Runtime", len(inventory["sources"]), "private", len(inventory["private"]), "Q32 intact")
    if not args.evidence:
        return
    receipt = load(checked(folder, "00-HQ/receipts.json"))
    if receipt["base"] != BASE or receipt["inventory"] != digest(HERE / "sources.json"):
        raise ValueError("Receipt does not match the preview")
    expected = {"build", "play", "match", "controls", "walk", "physics", "drive", "delivery"}
    if set(receipt["cases"]) != expected:
        raise ValueError("Missing or extra native case")
    for case, row in receipt["cases"].items():
        result = load(checked(folder, row["folder"] + "/exit.json"))
        if row["exit"] != result or result["code"] != 0 or not result["closed"]:
            raise ValueError(f"Unverified exit for {case}")
        if case != "build":
            marker = "Traction/result.txt" if case == "drive" else "passed.txt"
            checked(folder, row["folder"] + "/" + marker)
    for key, checksum in receipt["files"].items():
        if digest(checked(folder, key)) != checksum:
            raise ValueError(f"Changed evidence {key}")
    print("Checked", len(expected), "native runs and", len(receipt["files"]), "files")


if __name__ == "__main__":
    main()
