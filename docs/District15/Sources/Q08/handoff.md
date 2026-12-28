# Q08 pass 2 · Median sidewalk

**Astra High integration handoff, 2026-12-26.** Replace Q08 ground once in an isolated integration copy. Pair with Q09/pass2. Owner acceptance, physical traversal, Editor and Player remain open.

## Evidence

Q08 dropped the first nearby segment of [OSM way 128818929 v10](https://www.openstreetmap.org/way/128818929/history/10) when it selected only centerline segments that intersected the tile. The bend at node 1425046502 is 0.448560 m south of Z = −206. Node 1450344115 lies farther east and south. The connecting centerline misses Q08, but its 1 m half-width crosses back into Q08. Both sides use an estimated 2 m width here. Q09 switches to 2.4 m farther east under the paved crossing. No measured width or capture date inferred from the 2013-07-26 edit.

[Source delta](bend.json) retains the coordinates from the original [OSM map extract](https://api.openstreetmap.org/api/0.6/map.json?bbox=65.2457,58.0451,65.2515,58.0482). The order 1450344115 → 1425046502 → 1450344117 agrees with Q09/pass2/source.json. Q08 still includes the western continuation. Project into the district grid, buffer the complete local bend with flat ends and mitred joins, then clip. The [1.7 m spur](https://www.openstreetmap.org/way/129101940) stays on the original Q08 alignment. Its axis differs from Q09 by 0.0913 mm and 0.01044° within the district limits. Both original profile and exits passed before correction.

At Z = −206, the original sidewalk ended at X −1394.698502. The rebuilt sidewalk reaches −1393.681801. In the Q09 comparison the original two differing segments split at −1394.244102, totaling 1.016700745 m. The Q09 owner archived these in frozen-material-differences.csv and independently reported zero difference with this candidate. See [before and after intervals](intervals.csv), [21 exit comparisons](reciprocal.csv), [results](tests.json) and [source hashes](inputs.json). RGB 909087 replaces grass 94a365 over 0.134570 m². The analytic estimate before 0.1 mm partition snapping and float32 storage was 0.134589 m².

| Neighbor | Exits | Peak buffer height gap, mm | Differing base material length, mm |
|---|---:|---:|---:|
| Q09 south | 5 | 0.00012 | 0 |
| Q01 east | 6 | 0.00707 | 0.43440 |
| Q07 north | 4 | 0.00239 | 0.31186 |
| Q23 west | 6 | 0.000005 | 0.20028 |

All four 300 m borders passed the unchanged 1 mm and 0.1° criteria. The other three edge sections and profiles are identical to baseline. Seven triangles were replaced by eleven. All 2,347 other triangles match including vertex normals. Changed faces lie entirely within Z [−206.500306,−206]. The native terrain stays continuous over 90,000 m² with zero holes, overlaps or uncovered transport axes. These are digital checks only.

## Apply and verify

1. Verify [frozen.sha256](frozen.sha256) against the original Q08 root. The ten G08/replacement.json pins, including original ground and manifest, apply to that frozen state. Do not overwrite or repin the originals. Confirm [replacement.json](replacement.json) and the paired input hashes before applying the delta. Stop on changed inputs and rerun the relevant checks.
2. In the integration copy substitute q08_ground.bytes and q08_override.json, plus border_heights.csv and the byte-identical seams.csv. If the target manifest already includes specialist work, preserve that work and replace only the matching ground record after confirming its baseline. The new ground has 5,172 vertices and 2,358 triangles. Q01M v1 uses metres and Unity XYZ directly, east/up/south. Add origin_world [−1519,34,−356] once with identity rotation and unit scale. H = 44 + Y.
3. Keep all original property modules and ID 274846141. The pass supplies no house, lot or vegetation replacements. G08 remains an independent overlay. Validate it against its original pins first, then recheck contact on the integrated terrain. No new tree or shrub geometry. The rejected blobs behind Kirova 57–59 are outside this assignment. Frozen planting earns no individual review credit.
4. Verify one common floor and no duplicate colliders. Walk the median and linked spur both ways in Unity near (−1394.2,35.02,−206), including a low oblique view across the sidewalk edge. Check ground material, separate marks, collision and transitions. No Unity or shared edits performed.

## Replay

Run in Q08/pass2 with the parent source and paired folders in place. Use a local PowerShell session. The build reproduces the original cache in memory first. Two candidate builds matched by SHA-256 on the four delivery files. The offline checker reads neighboring files only.

~~~powershell
$env:TEMP = $env:TMP = $env:BLENDER_USER_CONFIG = $env:BLENDER_USER_SCRIPTS = (Get-Location).Path
$env:OPENBLAS_NUM_THREADS = $env:OMP_NUM_THREADS = '1'
$env:PYTHONDONTWRITEBYTECODE = $env:PYTHONUTF8 = '1'
$py = 'D:/Unity/Projects/Tavda-Kirova-Review/env/Scripts/python.exe'
& 'D:/Unity/Projects/Tavda-Tools/blender-4.3.2-windows-x64/blender.exe' -b --factory-startup -t 1 --python-exit-code 1 -P ./bake.py -- $py
& $py -B verify.py
~~~

## Licence

Vector data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright). Supplied derived data under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). Retain the parent source.json, native [Terrain Tiles](https://s3.amazonaws.com/elevation-tiles-prod/terrarium/12/2790/1232.png) attribution and [full notices](../TERRAIN_ATTRIBUTION.md). No new textures or restricted imagery. This is a local delta for the frozen handoff.
