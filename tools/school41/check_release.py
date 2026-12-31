"""Check the playable School41 inputs directly in a Map checkout (standard library only)."""
import argparse
import hashlib
import json
from pathlib import Path
import struct

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TOTAL = 184_383_020
DIGEST = "42292e9cbe344a3a1789c635b591b3f43e12f1bd1008e3bcd4889add78d01ff3"
RECORD = struct.Struct("<iiffffiii")
COUNT = 358


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def checksum(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def grove(folder):
    """Replay the independent per-plant seek used by SchoolGroveLod."""
    paths = [folder / f"near.{i}.bin" for i in range(4)]
    require(set(folder.glob("near*.bin")) == set(paths), "Missing or stale near vegetation parts")
    data = hashlib.sha256()
    start = index = 0
    for part, path in enumerate(paths):
        size = path.stat().st_size
        require(0 < size < 48 * 1024**2, f"Bad part size {path.name}")
        end = start + size
        previous = index
        with path.open("rb") as f:
            if not part:
                require(f.read(4) == struct.pack("<I", COUNT), "Wrong plant count")
                rows = list(RECORD.iter_unpack(f.read(COUNT * RECORD.size)))
                require(len(rows) == COUNT and len({row[0] for row in rows}) == COUNT, "Invalid plant table")
                offsets = [row[-1] for row in rows] + [TOTAL]
                require(offsets[0] == f.tell() and offsets == sorted(set(offsets)), "Bad offsets")
            while index < COUNT and offsets[index] < end:
                require(offsets[index] == start + f.tell() and offsets[index + 1] <= end,
                        f"Split record at plant {index} in part {part}")
                kind = rows[index][1]
                require(f.read(4) == struct.pack("<I", 2) and kind in (0, 1), "Wrong mesh count or type")
                for batch in range(2):
                    slot, vertices, indices = struct.unpack("<iii", f.read(12))
                    require(slot == 2 * kind + batch and vertices >= 3 and indices >= 3 and indices % 3 == 0,
                            f"Wrong mesh header at plant {index}")
                    f.seek(48 * vertices + 4 * indices, 1)
                require(start + f.tell() == offsets[index + 1], f"Length mismatch at plant {index}")
                index += 1
            require(previous < index and size == f.tell(), f"Bad end of part {part}")
            f.seek(0)
            while chunk := f.read(1 << 20):
                data.update(chunk)
        start = end
    require(index == COUNT and start == TOTAL and data.hexdigest() == DIGEST, "Vegetation data changed")


def verify(root):
    assets = root / "Assets"
    streaming = assets / "StreamingAssets"
    school = streaming / "school40"
    catalogue = read(streaming / "q01_game_homes.json")["views"]
    views = read(school / "views.json")
    ids = {f"H{i:02d}" for i in range(1, 42)}
    require(len(catalogue) == len(ids) and {v["id"] for v in catalogue} == {"fiction-" + i for i in ids}
            and all(v["pin"] is False and v["parts"] for v in catalogue), "Game homes must remain fictional")
    require(len(views["routes"]) == len(ids) and {r["home"] for r in views["routes"]} == ids
            and sum(len(r["goals"]) for r in views["routes"]) == 225, "Room routes changed")
    require(len(views["views"]) == len({v["key"] for v in views["views"]}) == 257, "Missing or duplicate views")
    require((school / "local-preview.txt").is_file(), "Startup marker missing")
    require(len(read(streaming / "interiors.json")["views"]) == 105, "Original interior catalogue changed")
    grove(school)
    manifest = read(HERE / "payload.json")
    for name, expected in manifest.items():
        path = (assets / name).resolve()
        require(path.is_relative_to(assets.resolve()) and path.is_file(), f"Missing game file {name}")
        require(path.with_name(path.name + ".meta").is_file(), f"Missing Unity metadata {name}")
        require(checksum(path) == expected, f"Incorrect game data {name}")
    for folder, pattern in [(school, "*"), (assets / "Resources", "School*.bytes")]:
        for path in folder.rglob(pattern):
            if path.is_file() and path.suffix in {".bin", ".bytes", ".jpg", ".png", ".rg"}:
                require(path.relative_to(assets).as_posix() in manifest, f"Unlisted payload {path.name}")
    print(f"School41 OK. {COUNT} plants, 4 parts, 41 homes, 225 routes, 257 cameras, {len(manifest)} verified files")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    verify(parser.parse_args().root.resolve())
