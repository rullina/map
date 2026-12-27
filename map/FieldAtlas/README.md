# Field Atlas · District 20 desktop build

To view the offline edition, extract the entire folder and open its `index.html`. See the [desktop guide](../../docs/District18/FieldAtlas.md). The repository root `index.html` is the separate planning Atlas.

## Inputs

HQ assembles the viewer from the **baked** [District 20](../../docs/District20/README.md) checkout. A checkout alone lacks the external artist handoffs and captures. Keep these inputs together by revision, even when relocating them.

- Use the current root `index.html`, `Assets/StreamingAssets`, `docs` and `tools`. The terrain generator reads the embedded Atlas data and joined walking mesh. Regenerate the planning Atlas first if its inputs changed.
- Keep the complete original `Model16` tree, including card images, K59 and the ten `Research18/**/E??.md` reports. Supply the matching revised team folders in `Inputs` for the 26 inspections. The [ledger](../../tools/District19/Ledger/README.md) verifies source pins, placement, terrain and visual and collision meshes.
- Supply the District16 capture root containing `Fire59` and `Street18`. Keep the project’s District15–17 capture folders. Archived image paths resolve against the supplied project and original handoffs. Leave their source records intact.
- Use Python 3.11+ with NumPy and `mapbox-earcut`. Python 3.12 with NumPy 1.26.4 and mapbox-earcut 1.0.1 supports terrain generation. Leave Python assertions enabled. Desktop checks require Node.js, the `playwright` module and installed Google Chrome.

## Rebuild outside the checkout

Run both blocks in one PowerShell 7.4+ session from the repository root. Adjust the three input paths and choose a new sibling output folder for each run. Stop on any failed step. Never reuse a previous `dist` or viewer after changing inputs.

```powershell
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
$repo = (Get-Location).Path
$wave = (Resolve-Path 'D:/Unity/Projects/Tavda-Map/Model16').Path
$inputs = (Resolve-Path '../Inputs').Path
$checks = (Resolve-Path 'D:/Unity/Projects/Tavda-District-Checks/District16').Path
$run = Join-Path (Split-Path $repo -Parent) 'Field20-run'
if (Test-Path -LiteralPath $run) { throw "Choose a new directory for $run" }
$src = "$run/src"
$dist = "$src/AtlasModels/dist"
$viewer = "$run/Tavda-Atlas"
$field = "$repo/map/FieldAtlas"
$ledger = "$repo/tools/District19/Ledger/field_ledger.py"
New-Item -ItemType Directory -Path $run | Out-Null
Copy-Item -LiteralPath $field -Destination $src -Recurse
if (Test-Path -LiteralPath $dist) { throw 'Start with a clean FieldAtlas source tree' }

python -B "$src/AtlasTerrain/generate.py" $repo
python -B "$src/AtlasTerrain/generate.py" $repo --check
python -B "$field/AtlasModels/pack.py" --details "$repo/Assets/StreamingAssets/Details" --out $dist
python -B "$field/AtlasModels/pack_kirova.py" --project $repo --out $dist
python -B "$field/work/atlas/pack_atlas.py" $src $viewer --project $repo --handoffs $wave --overrides $inputs --checks $checks
python -B $ledger --project $repo --handoffs $wave --overrides $inputs --check-cards $viewer
```

Run only the terrain generator from the copy. It writes beside its script. The packer locates the ledger module and UI files relative to its own repository path. The nine core models and 20 additions share one output directory. The legacy filename `drafts.js` carries the new inspection meshes. The packer checks all 29 model keys and each property’s source ID, cell and evidence date.

## Check the offline edition

Make `require('playwright')` available to the test scripts through Node’s module search path. For a separate installation, set `$env:NODE_PATH` to its absolute `node_modules` directory. The scripts launch the desktop `chrome` channel and save captures in `$run/outputs`.

```powershell
New-Item -ItemType Directory -Path "$run/outputs" | Out-Null
Push-Location -LiteralPath $run
try {
    node "$field/work/test-flight.cjs" $viewer
    node "$field/work/test-atlas.cjs" $viewer --all
    node "$field/work/test-wave.cjs" $viewer
} finally {
    Pop-Location
}
```

Expect 25 squares and 1,005 outlines, including 31 new outlines in the Q32 ground study. Retain 112 unique packaged images, ten reports, 29 rendered meshes and 41 ledger records. Check the [test results and limits](../../docs/District18/FieldAtlas.md#desktop-checks). Keep the full viewer together, including `credits.html`, terrain and map attribution, and `THREE-LICENSE.txt`. The bundled Three.js 0.160.1 classic build from npm has SHA-256 `170c6789f43217c96b3170f4b42fafe135de7f7cd48497a4218f9757ee1d49fa` with LF line endings. Review image captions, evidence dates, redistribution rights and the report inventory separately before sharing.
