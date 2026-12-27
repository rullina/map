# S01 • School approach

27 December 2026 · Q01 exterior · baseline `308c627be6149702612258d82ec5e3fb83acad2b`

**Offline checks and two [Play Mode probes](../Desktop.md) passed.** Both ran in School District with study 1, vegetation and details enabled. Each covered 293.08 m in 7,338 advances with eight face hits and four blocked approaches. The maximum support gap was 0.1596 m and the largest vertical step was 0.0418 m.

The front walk is almost level. The grade test follows Pushkina west to Rabochaya. The walk returns to the same point on Pushkina after the porch and again after the grade.

## Run on desktop

1. In the project root, use the Q01 Python environment with NumPy and Shapely. Run `python -B -I tools/District19/School/check_school.py`. For a staged overlay in PowerShell, set `TAVDA_BASE` to the clean baseline and append `--root $env:TAVDA_BASE`. The script reads coordinates from the adjacent [C# probe](../../../tools/District19/School/TavdaSchoolProbe.cs). It writes nothing. Require exit 0, four rejected controls and the offline PASS.
2. In a disposable Unity 6000.3.30f1 integration copy, copy only `TavdaSchoolProbe.cs` into `Assets/Scripts/Tavda/Editor/` before import. Open `Assets/Scenes/TavdaMain.unity`, enter Play Mode and let the exterior load. Leave illustrative details and vegetation enabled. Run separately from any other review.
3. Choose **Tavda 3D / School - Probe gate, porch and Pushkina** or invoke `Tavda3D.TavdaSchoolProbe.Run()` on the main thread. Save the complete `[School S01]` log for each run. Run twice in the same state, then check School Only and the restored district separately using the existing M toggle between runs. Wait for loading to finish. Record the actual mode and study index each time. For variant coverage, repeat with parking (0), gate tree (2) and disputed shoulder (5) as separate runs.
4. Require a final PASS per invocation, eight face hits, four blocked approaches, two gate half-widths and both returns. Inspect the first exception on failure. Preserve position, support triangle, direction, flags and miss where reported. Verify no temporary controller remains and no camera, view or study changed during the invocation. Keep the temporary Editor copy out of the production checkout.

The probe has no startup or review hooks. The temporary capsule uses the district check dimensions in metres. Height 1.80, radius 0.32, center Y 0.90, skin 0.03, step offset 0.25, slope limit 45°, minimum move 0. It starts once for the entire walk. Each advance requests up to 0.05 m horizontally toward a target spaced at most 0.04 m away along the route, plus 0.06 m down. A lost stair contact allows one vertical 0.15 m settle. No height assignment or waypoint respawn occurs during the walk. Blocking attempts spawn separately afterward.

## Model measurements

World metres, +X east, +Z south, Y up. H = 44 + Y. The binary vertices take the module origin once. The live support ray uses `q01_ground` and the highest `q01_g1_school1` hit below ground + 0.85 m to exclude the canopy. The welded district floor and independent Q01 floor use different triangle indices.

| Checkpoint | X | Y support | Z |
| --- | ---: | ---: | ---: |
| Pushkina, 46033690 | -1234.4967 | 35.8811 | -299.6989 |
| Path, 163764145 | -1230.8700 | 35.9992 | -312.6100 |
| Gate, 2047562343 | -1229.5000 | 35.9992 | -316.4600 |
| Apron | -1226.5979 | 35.9992 | -326.3579 |
| First tread | -1226.3936 | 36.0892 | -327.0848 |
| Fourth tread | -1226.1094 | 36.4342 | -328.0956 |
| Porch, 1 m outside entrance 1754460608 | -1225.6506 | 36.5642 | -329.7273 |
| Pushkina crest sample | -1289.9634 | 35.9992 | -315.2794 |
| Descent | -1308.4522 | 35.2323 | -320.4730 |
| Rabochaya junction | -1345.4300 | 34.4081 | -330.8600 |

- Approach 31.312 m each way. Four 0.35 m treads and the landing rise 0.090, 0.115, 0.115, 0.115 and 0.130 m. Total 0.565 m. The closed door ends the test outside.
- West leg 115.227 m each way. The last 57.613 m drop 1.5912 m for a mean grade of 2.76%. Total planned XZ distance 293.078 m.
- Gate opening 4.300 m at Y 37.920. Separate rays target each post, high and low fence rails, the porch railing, facade, plaque and door. The plaque face is 0.195 m ahead of the wall. Optional printed glyphs are non-solid. The controller must stop at both posts, the fence and the door with side contact and 0.24–0.44 m remaining along the approach normal.
- The probe requires grounded contact after each advance and any allowed settle. Maximum XZ miss 0.035 m, marker support error 0.005 m and face error 0.006 m. Foot clearance is capped at 0.065 m off stairs, 0.14 m at tread markers and 0.18 m during transitions. A rounded capsule can meet the next lip before its center crosses. Largest allowed vertical change per advance is 0.065 m off stairs or 0.21 m on stair legs.

## Evidence and limits

[Offline verifier](../../../tools/District19/School/check_school.py) sampled 11,043 positions per floor across the center and ±0.36 m offsets, including repeated endpoints. Maximum floor difference 0.00400 mm. The 0.36 m XZ corridor cleared the projected triangles of Q01 exterior obstacles within each leg's height range, including the alternative plant meshes, parking replacements and seven V01 cars. Variants are screened together for clearance only. They represent separate dates. Porch support is sampled independently. Negative controls rejected a gatepost crossing, a missing plaque, a removed second tread and a 2 mm floor shift.

Managed compilation used the pinned editor reference assemblies, 15 baseline runtime files excluding the unrelated URP renderer feature, then the probe as a separate Editor assembly. The scripted Editor checks cover this route and configuration only. Other study modes, Player, manual input and owner acceptance require separate evidence. Offline checks use exported triangles and a Q01 material filter. Recheck the filter against `TavdaQuarterMesh.Solid` if loader rules change. The measurements describe this reconstruction. Step dimensions, ground datum and capture dates remain uncertain. No accessibility or interior route is inferred.

[Source record](../../Q01/SOURCES.md) · [Terrain credits](../../Q01/TERRAIN_ATTRIBUTION.md) · [Desktop baseline](../../District18/Desktop.md). Geometry © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/).
