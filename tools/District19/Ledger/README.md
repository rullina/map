# Field Atlas ledger

District 19 reconciles **41 records from 36 Model16 handoffs**. Progress shows 27 Unity studies, zero drafts and 14 holds. The studies comprise 26 optional inspections and the historical June 2019 replacement at 59 Kirova. The June 2024 yard at 57 Kirova is optional. The motorcycle and gate tree bring the separate [viewer](../../../docs/District18/FieldAtlas.md) total to 29 meshes.

## Audit a bake

Run after each inspection bake. Use Python 3.11+ and Node.js from the repository root. The PowerShell 7.4+ example uses the original Model16 archive plus a sibling `Inputs` directory containing the reviewed revisions. Adjust both paths to match your local copies. Keep audit output outside the checkout.

```powershell
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
$tool = 'tools/District19/Ledger'
$env:LEDGER_PROJECT = (Get-Location).Path
$env:LEDGER_HANDOFFS = (Resolve-Path 'D:/Unity/Projects/Tavda-Map/Model16').Path
$env:LEDGER_OVERRIDES = (Resolve-Path '../Inputs').Path
$audit = '../ledger-audit'
$sources = @('--project', $env:LEDGER_PROJECT, '--handoffs', $env:LEDGER_HANDOFFS, '--overrides', $env:LEDGER_OVERRIDES)
python -B "$tool/test_field_ledger.py" -v
node "$tool/test_progress.cjs"
python -B "$tool/field_ledger.py" @sources --write $audit
python -B "$tool/field_ledger.py" @sources --check $audit
```

The Python tests read the three environment variables. The CLI receives explicit arguments. With no action it verifies inputs and prints counts and the SHA-256 of the UTF-8 LF ledger. Choose one action per invocation.

| Action | Result |
|---|---|
| `--write DIR` | Creates the audit directory if needed and replaces only `field-ledger.json` after validation. |
| `--check DIR` | Compares the audit file byte for byte with a fresh ledger. |
| `--check-cards DIR` | Compares the ledger embedded in the packed viewer’s `cards.js` with freshly verified rows. |

HQ runs the [full assembly and desktop tests](../../../map/FieldAtlas/README.md) with the same sources. The packer recomputes the ledger before copying files. The District 19 card check reported SHA-256 `60925db5f0f4081a00db3a47c6b406f0ebd3e075063eb5ef8a88944c426995a9` for the serialized ledger.

## Evidence contract

- Preserve the [A01 inventory](../../../map/FieldAtlas/work/teams/A01/ledger.json), its validator, IDs, dates, draft notes and holds. Store generated reports separately. Extend the inventory separately for new IDs.
- Join [parcels.json](../../../Assets/StreamingAssets/Details/parcels.json) by full ID. The prefix before the first hyphen selects one [source pin](../../../docs/District16/sources.json) and team folder. Several teams can share terrain and a cell. Each pin covers one visual and collision mesh pair. In a multi-object placement, only the selected object can match.
- An existing `Inputs/TEAM` replaces the entire original team folder for source verification. Include the complete revised handoff and `READY.txt` with the `placement.json` SHA-256. Preserve ID, address, cell and epoch. Archived images still come from original Model16 and project docs. For a bake pinned entirely to original sources, clear `LEDGER_OVERRIDES` and omit `--overrides` and its value everywhere. The District 19 integration uses revisions.
- [fire59.json](../../../Assets/StreamingAssets/Details/fire59.json) uses only the [historical source pin](../../../docs/District18/fire-sources.json). Stop on unknown or duplicate IDs, duplicate JSON keys, missing historical matches, held promotions, unpaired pins, date or cell conflicts, terrain or source drift, broken textures or invalid mesh headers.
- At 22 Lenina, compare the 244 source collision faces with the 340 baked faces. The four 24-face supports must match the pinned render and solid hashes. [Probe details](../../../docs/District19/Q20/review.md).
- For Pushkina, verify the suppression pin and three retained Q01M meshes per inspection. For 50 Pushkina, preserve the exact LF bytes of [clearance.json](../../../docs/District19/Q01/clearance.json) and check the fitted sources. The Q04 East replacement retains two meshes. Check origins, source and remainder hashes, headers, face counts and declared cut totals. District16 checks still own physical classification and geometry.
- The packer requires one unique address match per verified property using cell, epoch and title, allowing omission of the final word `Street`. Each verified row opens its matching 3D mesh. Holds lead to a square or mask study. Archived captions and pictures retain their own dates. A card cannot promote a record.

The ledger verifies source and bake consistency. The integrator checks geometric clearance, replacement behavior, camera alignment and Player behavior separately. Owner approval remains independent.
