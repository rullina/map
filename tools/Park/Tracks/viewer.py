"""Build the local 40 mm Q17 demonstration from a checked trial directory."""
from hashlib import sha256
import json
from pathlib import Path
import sys


def viewer(directory):
    path = Path(directory)
    mesh = (path / "mesh.json").read_bytes()
    data = json.loads(mesh)
    probe = json.loads((path / "probe.json").read_bytes())
    if (data["mode"] != "offline_trial" or data["observed_depth_m"] is not None
            or probe["mesh_sha256"] != sha256(mesh).hexdigest()
            or data["depth_m"] != probe["depth_m"] or data["depth_m"] != .04
            or probe["radius_m"] != .30 or data["stations_m"] != list(range(42,79))
            or data["columns"] != 41 or len(data["indices"]) != 8640):
        raise ValueError("Expected the 40 mm Q17 demonstration and matching disk probe")
    page = Path(__file__).with_name("section.html").read_text(encoding="utf-8")
    for tag, value in (("@@MESH@@", data), ("@@PROBE@@", probe)):
        literal = json.dumps(value, separators=(",",":"), allow_nan=False).replace("<","\\u003c")
        page = page.replace(tag, literal)
    with (path/"index.html").open("x",encoding="utf-8",newline="\n") as f:
        f.write(page)


if __name__ == "__main__":
    viewer(sys.argv[1])
