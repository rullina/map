# School41 district in Map

A normal checkout contains the Unity project and the game data. No adjacent personal folder, third-party photo archive, Git LFS setup, Python preprocessing or local Unity cache is needed to play. Open the repository root with Unity 6000.3.30f1, resolve the manifest and load `Assets/Scenes/TavdaMain.unity`. The desktop tour starts in a Windows player. In the Editor the map detail layers load, while the automatic tour startup is player-only.

## Source checks

From the checkout root with Python 3.12 run

```text
python -B tools/school41/check_checkout.py
python -B tools/school41/check_seams.py
python -B -m unittest discover -s tools/school41 -p "test_*.py" -v
python -B map/build.py --check
```

The school checks use the standard library. The checkout check validates the Editor revision, scene, package lock and the release inputs. The release check validates the fictional catalogue, route and camera counts, Unity metadata pairing, game data digests and every record in the vegetation stream. The seam test includes exact metric and angular boundary cases. The [full district suite](../verify.py) includes the release and seam checks in `--final` mode. Run it in a disposable checkout because it regenerates assets.

The file name `school40` is part of the runtime contract. The near vegetation stream spans four consecutive files. The first contains the unmodified table. All 358 stems retain their original absolute offsets. A record and both of its mesh batches always lie in a single part. The loader maps the offsets once, seeks directly into the required part and keeps at most one of those files open per swap. Legacy single-file data remains readable. No data is unpacked into the user's project.

## Editing the district data

Run from the repository root in PowerShell with Python 3.12. Use an unused working path outside the project. The commands write candidates to new paths. All three tools use the standard library.

```powershell
New-Item -ItemType Directory -Path D:\MapWork -ErrorAction Stop
$src = 'Assets/StreamingAssets/school40'
python -B tools/school41/blocks.py unpack "$src/blocks.bin" D:/MapWork/sectors
python -B tools/school41/blocks.py pack D:/MapWork/sectors D:/MapWork/blocks.bin
python -B tools/school41/props.py export D:/MapWork/props.csv
python -B tools/school41/props.py import D:/MapWork/props.csv D:/MapWork/props
python -B tools/school41/vegetation.py unpack $src D:/MapWork/grove
python -B tools/school41/vegetation.py pack D:/MapWork/grove/near.bin D:/MapWork/parts
```

Before editing, all eight outputs must match the original SHA-256 digests. The unit tests verify this on the shipped data.

- `blocks.bin` covers 415 buildings in 72 sectors. Edit the vertex and triangle rows in `sector-000.csv` and its peers. Keep `index.csv` counts aligned. Collision triangles and rendered triangles are independent. Check both in the game.
- The props CSV contains 850 records for `q01_g1_school1.bin`, `q01_optional.bin` and `q01_floor_1.bin`. Keep one-based indices and the declared group counts consistent. Sizes must be positive. Rotation is around Y in degrees. Material IDs and keys must match.
- `near.bin` is a **binary** editing intermediate. Preserve the first 12,892 bytes, both meshes per plant, every record length and the 184,383,020-byte total. Pack it into four parts for Unity. This tool does not reconstruct a Blender scene or generate new tree topology.

Use fresh output paths on each pass. Review the candidate before replacing any tracked file. Retain the associated Unity `.meta` files. These commands do not change the release digests. For intentional geometry changes, rerun collision and visual checks and update the reviewed digest records alongside the new assets. Keep the dated variants separate.

### Local coordinates in a baked TVD1 mesh

For a mesh with one matching shape in the adjacent Details JSON, export its vertices and import a new candidate. Example for K59 in the June 2019 study, with the scratch folder created above.

```powershell
$original = 'Assets/StreamingAssets/Details/K59-274846205.bytes'
python -B tools/school41/mesh.py export $original D:/MapWork/K59.csv
python -B tools/school41/mesh.py import $original D:/MapWork/K59.csv D:/MapWork/K59.bytes
```

Keep the first two rows and the zero-based ID order. Edit only local x, y and z in metres. Use decimal points. Keep the original binary beside its JSON. The importer verifies the original file and shape digests before changing positions. It preserves topology, normals, UVs and material ranges. Recheck normals, bounds, seams and any separate collision mesh after an edit. The tool does not update JSON or release pins. Q01M is a different format.

## Play Mode verification

Close the Editor for this checkout. Use a fresh log directory and run the Editor from a Windows session with graphics. The review enters Play Mode and exits on its own. Omit `-quit` and `-nographics` for this command.

```text
Unity.exe -batchmode -projectPath "<absolute root>" -buildTarget Win64 -force-d3d11 -executeMethod MapReviewRunner.Run -job-worker-count 2 -desiredWorkerCount 1 -standbyWorkerCount 0 -idleWorkerShutdownDelay 1000 -logFile "<new directory>/native.log"
```

Require exit 0, `Review/result.txt` and `Review/district.txt` next to the log, both containing `PASS`. Check the desktop images and logs. The district test loads school-only mode, rebuilds Q01 twice, and checks every crossing in both directions. The runner yields frames for deferred object destruction between rebuilds.

For a machine with limited memory, launch two sequential Editor processes with separate fresh log directories. Add `-mapReviewDesktop` to the first command and `-mapReviewDistrict` to the second. Require both exit codes and the respective markers. The menu commands still run synchronously.

## Windows verification

Use the Editor with `-batchmode -nographics -quit -projectPath <absolute root> -buildTarget Win64 -buildWindows64Player <new output>/Tavda.exe -logFile <build log>`. Use a new log directory for each test. Launch the player windowed with `-screen-fullscreen 0 -screen-width 1600 -screen-height 900 -force-d3d11 -job-worker-count 2 -logFile <new directory>/native.log` and one of the following argument sets.

| Arguments | Check |
| --- | --- |
| `-school40Visit -school40Reload` | Normal startup marker, 49 stops, room and district restore |
| `-school40Capture -r28` | Vegetation, parking, dates, optional details and collision guards |
| `-school40Capture -r28 -r28all` | Extended checks for the additional detail cameras |
| `-school40Capture` | 257 original 1600 × 900 player captures |
| `-school40Routes -batchmode` | Room routes, ground samples and park kerb |
| `-school40Walk` | Character controller walk both ways |
| `-verifyTavda` | District regression pass. Read `Review/result.txt` |
| `-verifyTraction` | Separate vehicle test scene. Read `Traction/result.txt` |

Expect exit code zero and a PASS marker. School checks write `passed.txt`. Confirm the near vegetation log reports 358 plants in four files. Review rendered frames, not only process exits. `-mapBase` disables the School41 presentation layer, retaining the current exported geometry. Experimental exposure `-school41R26` stays opt-in.

[Review and limitations](../../docs/Q01/SCHOOL41.md) · [Asset attribution](../../docs/Q01/SCHOOL41_SOURCES.md)

## Original review snapshot

`verify_preview.py` and `sources.json` preserve the pre-publication comparison with the original single-file build. Use those historical checks only in a checkout of `eb083ddf50c2c25afac0a682ec1ae59a2898772d` alongside the original private review files. Current checkouts use `check_release.py` instead.
