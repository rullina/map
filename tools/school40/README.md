# School40 private runtime review

The local review branch contains the C# and shader changes and the updated Atlas. It does not contain the private level data, third-party packages, the local preview marker or the player. The complete Unity project is the sibling directory `../Unity` relative to the repository root. Keep all material notices with that project. No public redistribution is implied.

From this repository root with Python 3.12 and the sibling School40 folder intact

```powershell
python -B tools/school40/verify_preview.py
python -B map/build.py --check
```

The verifier reads the two SHA-256 inventories in `../00-HQ`, checks runtime sources against both checkouts and validates Q32. It never writes to either checkout. Runtime review normalizes line endings, final newlines and whitespace on empty Unity metadata fields. Player and private source hashes are byte-exact.

Open the sibling Unity project with 6000.3.30f1. For a standalone rebuild, use a new output folder and invoke the Editor with `-batchmode -nographics -quit -projectPath <absolute Unity path> -buildTarget Win64 -buildWindows64Player <output>/Tavda.exe -logFile <build-log>`. The embedded packages stay outside the Git branch. Do not build over the verified player or an owner session.

The private marker starts the tour on a normal desktop launch. The checks use one process per mode, `-screen-fullscreen 0 -screen-width 1600 -screen-height 900 -force-d3d11 -job-worker-count 2 -logFile <fresh-folder>/native.log`, plus one of these argument sets.

- `-school40Visit -school40Reload` exercises the tour, study visibility, room entry and district restoration.
- `-school40Routes -batchmode` checks the ground, kerb and rooms.
- `-school40Capture` writes actual Player frames. Keep the windowed renderer active.
- `-school40Walk` runs both legs with the standard character controller and a fixed simulation step.
- `-verifyTraction` checks a separate physics scene. Expect `Traction/result.txt` to contain PASS.

All checks must exit zero. Other than traction, each mode writes `passed.txt`. The owner report records the assumptions. Read `docs/Q01/SCHOOL40.md` and the dated material records before accepting or publishing any assets.

## Doorway capture

The F2/F3 tour has 37 stops. The standard capture uses 142 views. For the separate 225-room gallery, the private folder contains `00-HQ/doorways.json` and the corresponding `00-HQ/plans.json`. Use a disposable rebuild for this check. In that rebuild only, save the original `Tavda_Data/StreamingAssets/school40/views.json`, substitute the doorway list, and run `-school40Capture` once. The same walker follows each hallway to the selected doorway. Restore the original bytes before repeating other checks. The main executable, assemblies, mesh inputs and room catalogue stay identical. Verify the SHA-256 of the restored file against the source inventory. The archived frame log includes the actual position and field of view per room.

The sibling `00-HQ/receipts.json` identifies this local commit and lists the logs, PNGs, exact comparisons, route and traction tables for this revision. Run `python -B tools/school40/verify_preview.py --evidence` after producing the report. This validates the actual checks and raw media along with the player, source and terrain. Session-specific file paths in 00-HQ are local to the workstation.
