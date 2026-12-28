# Q09 integration handoff | Astra High

Use the offline candidate in this directory. The original Q09 reference handoff is separate. Review [evidence](evidence.md), [validation](tests.json), [exits](exit_checks.csv) and [material disagreements](material_differences.csv) before joining. The integration lead owns combined Unity and Atlas work.

## Placement and replacement

1. Verify checksums.sha256. Stage q09_ground.bytes and q09_override.json under Assets/StreamingAssets/quarters in the integration copy. Stage seams.csv and border_heights.csv under docs/Q09. Preserve associated Unity metadata on updates. The single Q01M v1 module is q09_ground. The OBJ filename in the manifest is the district naming convention for the binary cache.
2. Register Q09 once. Replace only an existing Q09 base and its walk surface if already present. Apply origin_world (−1519, 35, −56) once to local X,Y,Z in metres, identity rotation and unit scale. The binary is already in Unity axes. The standalone walk mesh uses the same origin. For a joined floor use one welded native grid for the entire region and omit the coincident standalone floor. The grid window in source.json uses global row and column indices. Include it when extending the common floor.
3. Building replacement IDs are empty. Keep all 60 inventoried building IDs outside this ground manifest. Ground ways are 46033688, 46033689, 46033693, 95543825, 128818929, 129094969, 129101940, 132737938 and 245779803. The repeated road profile ID 128818929 identifies two widths on a single connected way. North and west edges follow the district ownership convention. Adjacent cells own their side of the boundary.
4. Review the paired results below and rerun the checks after either neighbor changes. Test material transitions and paint from both directions, day and oblique light. Test joined ground contacts, walk and vehicle crossings at corners and street exits in Unity. Editor, Player, traversal and visual acceptance remain open.

## Offline result on pinned inputs

- 1,994 upward triangles cover 90,000 m². Mesh readback and welded collider positions coincide. No internal open edges, missing area, overlapping area or uncovered centerline. All 13,958 elevation comparisons are within 0.003 mm of the source planes. The district OBJ writer accepted the cache in memory. Rebuilding produced matching SHA-256 values for both runtime files and all four generated measurement CSVs.
- Q08/pass2 south against Q09 north passes the assembler and all five exits. Profile and binary errors peak at 0.0021 and 0.00012 mm. All 44 combined mesh breakpoints agree in material and RGB across 300 m. The 129101940 plan difference is 0.0913 mm and the heading difference 0.01044° due to Q08's rounded north endpoint.
- The original Q08 cache lacked 1.016701 m of sidewalk, X −1394.698502 to −1393.681801 at Z −206. Q08 restored the 2 m ribbon beyond 1425046502 toward 1450344115. Use the revised cache. See frozen-neighbors.json and frozen-material-differences.csv for the first comparison.
- Q02 west against Q09 east passes the profile and rendered elevation checks at 0.0021 and 0.0023 mm peak respectively. The south Kirova carriageway and median walk match, including widths and headings. The assembler blocks the join on the missing reciprocal 46033688. An exhaustive comparison also finds 46033689 missing. The Q02 base is grass over Q09's two 6 m unpaved roads and their 0.65 m shoulders, Z −62.4824 to −54.8841 and 58.5606 to 66.1411 at X −1369. Keep both exits. The integration lead is adding the missing Q02 continuations. Total differing material spans are 15.178941 m including 0.143 mm of rounding along the matched approach.
- Q10 north and Q24 east await independent checks. Q02 needs new reciprocal and material checks after the integration lead updates its cache.

## Reproduce

Use the existing D: GIS Python from Q09/pass2 on this PC. The generator reads only source.json. The checker reads the district tools, DEM, neighbor caches and original Q09 border.csv. Recheck in a separate candidate copy to preserve this snapshot. For a revised pair supply --q08 PATH_TO_Q08_FOLDER and --q02-district PATH_TO_CORRECTED_CHECKOUT to check.py. Check both join_ready fields in tests.json. A completed diagnostic run records open pairs.

```powershell
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
$gis = 'D:/Unity/Projects/Tavda-Kirova-Review/env/Scripts/python.exe'
& $gis -B ground.py
& $gis -B check.py --q08 'D:/Unity/Projects/Tavda-Map/Q08/pass2'
```
