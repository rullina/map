"""Run only walking logic on a flat union of selected map cells. No Unity or package restore."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent


def replace_once(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f"Review changed test double: {old}")
    return text.replace(old, new)


def fixtures(root, work):
    ids = json.loads((root / "tools/District15/bake.json").read_bytes())["cells"]
    ids = set(ids) | {"Q32"}
    if len(ids) != 25 or "Q13" in ids:
        raise ValueError("Expected the District 19 selection plus Q32, without Q13")
    with (root / "map/cells.csv").open(encoding="utf-8-sig") as stream:
        cells = {r["id"]: [int(r[k]) for k in ("xmin", "zmin", "xmax", "zmax")]
                 for r in csv.DictReader(stream) if r["id"] in ids}
    expected = {(x, z, x+300, z+300) for x in range(-1969, -169, 300)
                for z in range(-1106, 94, 300)} | {(-469, 94, -169, 394)}
    if {tuple(r) for r in cells.values()} != expected or cells["Q32"] != [-469, 94, -169, 394]:
        raise ValueError("Review the selected footprint and grid before testing")
    rows = [name + " " + " ".join(map(str, cells[name])) for name in sorted(cells)]
    (work / "cells.txt").write_text("\n".join(rows), encoding="ascii")
    with (root / "docs/Q33/seams.csv").open(encoding="utf-8-sig") as stream:
        lines = [" ".join((r["x"], r["z"], r["outward azimuth degrees"]))
                 for r in csv.DictReader(stream) if r["neighbor"] == "Q32"]
    if len(lines) != 7:
        raise ValueError("Expected seven Q33 approach axes")
    (work / "axes.txt").write_text("\n".join(lines), encoding="ascii")
    doubles = (root / "tools/District19/U01/WalkProbe.cs").read_text(encoding="utf-8-sig")
    doubles = doubles.split("static class WalkProbe")[0]
    doubles = replace_once(doubles, "MathF.Abs(p.x)<=10 && MathF.Abs(p.z)<=10", "RimCheck.Contains(p)")
    doubles = replace_once(doubles, "if (slide) p.x=9.9f;", "if (slide) p=RimCheck.Resolved;")
    (work / "Doubles.cs").write_text(doubles, encoding="utf-8")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--map", type=Path, default=HERE.parents[2])
    p.add_argument("--walk", type=Path, help="Override the source to check a staged candidate")
    p.add_argument("--district", type=Path, help="Use projected 25-cell district.json walk triangles")
    p.add_argument("--work", type=Path, required=True, help="Existing scratch directory")
    args = p.parse_args()
    root = args.map.resolve()
    walk = (args.walk or root / "Assets/Scripts/Tavda/TavdaWalk.cs").resolve()
    dotnet = Path(shutil.which("dotnet") or "dotnet").resolve()
    sdk = max((dotnet.parent / "sdk").glob("*/Roslyn/bincore/csc.dll"),
              key=lambda path: tuple(map(int, path.parents[2].name.split("-")[0].split("."))))
    runtime = sdk.with_name("csc.runtimeconfig.json")
    version = json.loads(runtime.read_bytes())["runtimeOptions"]["tfm"]
    refs = list((dotnet.parent / "packs/Microsoft.NETCore.App.Ref").glob(f"*/ref/{version}"))
    if not refs:
        raise RuntimeError(f"Missing .NET reference pack for {version}")
    with tempfile.TemporaryDirectory(dir=args.work.resolve()) as folder:
        work = Path(folder)
        env = dict(os.environ, DOTNET_PROCESSOR_COUNT="1", DOTNET_CLI_TELEMETRY_OPTOUT="1",
                   DOTNET_CLI_HOME=folder, TMP=folder, TEMP=folder)
        fixtures(root, work)
        files = [f"/reference:{path}" for path in sorted(refs[-1].glob("*.dll"))]
        subprocess.run([dotnet, sdk, "/noconfig", "/nologo", "/nostdlib", "/langversion:9",
                        "/parallel-", "/preferreduilang:en-US", "/out:Rim.dll", *files, walk, "Doubles.cs", HERE / "RimCheck.cs",
                        HERE / "ProjectedFloor.cs"],
                       cwd=work, env=env, check=True)
        inputs = []
        if args.district:
            data = args.district.read_bytes()
            print("Projected floor SHA256", hashlib.sha256(data).hexdigest(), flush=True)
            (work / "floor.json").write_bytes(data)
            inputs.append("floor.json")
        result = subprocess.run([dotnet, "exec", "--runtimeconfig", runtime, "Rim.dll", *inputs],
                                cwd=work, env=env)
        raise SystemExit(result.returncode)


if __name__ == "__main__":
    main()
