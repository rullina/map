# Q24 | Ground handoff

Astra High for district integration. Base 8c99b0e6cc8c983e0667c72e6f687e17587fa1df, district/school. Work confined to Tavda-Map/Q24. Offline candidate only.

## Use

1. Verify SHA256SUMS and compare [source pins](pins.json) with the intended Q23 root and Q09/pass2 pair. Review the [plan](plan.svg), [evidence](evidence.md), and [checks](checks.json). Recheck after either neighbor changes.
2. In the integration copy place q24_ground.bytes and q24_override.json under Assets/StreamingAssets/quarters and the two profile CSVs seams.csv and border_heights.csv under docs/Q24. Keep Unity metadata stable. The manifest's OBJ filename is a loader convention. Only the binary cache is required for the module. Register Q24 once. No house IDs, props, trees or replacement claims.
3. X [-1969,-1669), Z [-206,94) m. The north and west sides own the boundary. Use origin_world (-1819,34,-56) once for the Q01M v1 mesh and its local welded walk vertices. Identity transform, unit scale and Unity axes. Use one collider surface. If welding the district floor, omit the redundant standalone collider. Read grid.window_col, grid.window_row and grid.codes in source.json for this window.
4. Keep Uritskogo and Sverdlova at 6 m and retain the matching 0.65 m shoulders. Kirova crosses Bazhova and Chapaeva in Q23. Do not introduce an extra Q24 crossing. See kirova.csv. The Bazhova path remains distinct. Widths and shoulder treatment are estimates.
5. Recheck Q25 north against four south exits and Q47 east against two west exits when available. Test eye-level approach, markings, contact, cooked collider continuity and drive/walk transitions in both directions at all intersections and corners in Editor and Player. Owner acceptance, final integration, Atlas and publication remain with the lead.

## Verified offline

- 90,000 m², 2,030 triangles, 6,090 render vertices, 1,095 welded walk vertices. Upward faces, single coverage, no interior open edges, identical walk and mesh positions, all 1,712.09 m of mapped axes covered. Minimum triangle area 0.000106 m². Confirm small faces survive Unity cooking. [Material areas](areas.csv) and [cross sections](width_checks.csv) use binary readback.
- Native DEM control matches all 361 Q01 codes, 72 Q09 and 76 Q23 common codes. Peak deviation across 14,210 vertex, edge midpoint and triangle center probes is 0.00258 mm or less. This tests digital continuity only.
- Q23 south passes four exits with 377 profile knots and 40 mesh knots. Q09 west passes two exits with 338 profile knots and 39 mesh knots. Maximum CSV and mesh differences are 0.00177 and 0.00012 mm or less. [Every interval](intervals.csv) agrees on material and RGB. [Exit details](exit_checks.csv) include both Y values and opposing headings. Q09's source stores short segments, so the raw source comparison uses its shared edge only. All Q24 sides are independently exported.
- District assemble.validate, reciprocal check_pair, check_border_profile and district_edges.check passed. The district OBJ writer accepted 6,320 ground triangles in memory for the three cells. Q23's other modules were excluded from that geometry test. [CSV preflight](handoff_checks.txt) passed separately. [Two builds](repeat.sha256) matched for 16 outputs. No Unity session or runtime approval.

## Replay on this PC

Run from the Q24 directory in a separate candidate copy with the same relative paths to protect this snapshot. The original GIS environment used NumPy 2.3.5, Shapely 2.2.0 and Pillow 13.0.0. No network or source imagery is needed for replay. The optional freeze.py extraction step needs the original local work files and is outside replay. The package excludes work/.

~~~powershell
$py = 'D:/Unity/Projects/Tavda-Kirova-Review/env/Scripts/python.exe'
$env:PYTHONUTF8 = '1'
& $py -B replay.py
~~~

replay.py restricts its process to one available CPU. ground.py alone rebuilds the cache, override and measurement CSVs from source.json. Full replay reads the pinned neighbor folders, district scripts and native DEM. If a pinned source changes, retain the previous report and resolve differences before joining.
