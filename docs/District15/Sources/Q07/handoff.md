# Q07 | Northwest slopes · 2026-12-26

Open **Preview.html** on desktop. Arrow keys cycle six renders. The two level street cameras use a 1.72 m eye height. The ground view retains the yard surface patches. No earlier Q07 scene was supplied. These are Blender studies. One property modeled, 47 individually screened, no owner approvals. See evidence.md, sources.json, properties.csv and sectors.csv.

## Deliverable

D:/Unity/Projects/Tavda-Map/Q07. Read-only integration source D:/Unity/Projects/Tavda-District, district/school df7487d449f81b68b2f398eefe7f2eb424cbd953 with existing local changes. No shared writes, stage, push, Atlas edit, Unity run or deployment. Use this folder as a local addition for the integration lead.

- **Q07.blend** contains the cell terrain and one property. One metre per unit. X east, Blender Y north, Z up. The origin is the center of OSM 873129326 at project Y 28. Edit H, Y and P collections independently. The third property layer contains the optional facade. See placement.json for transforms.
- **q07_override.json** and four **q07_*.bytes** files are the static district Q01M v1 candidate. Origin (−1519, 28, −656) once per module. The manifest includes only the modeled building ID. Use the ground as the single walk surface. The terrain already holds the yard colors. Keep P, Y and H together for the illustrated version. Omit the details module for conservative testing. No object collisions supplied.
- **873129326.glb** is the alternative textured property, including provisional details. Use it with ground only. Apply node transforms, then use raw XYZ offsets at (−1425.313144, 28, −699.771017). Check any automatic importer reflection with the light west roof, darker east end and south court. Hide any matching existing proxy, fence and collider together before testing. Do not combine the property GLB with its Q01M equivalents.
- For source regeneration use survey.py, plotdata.py, ground.py and property_mesh.py. Preserve direct Blender edits separately before regenerating. site.json contains named vertices and faces in Unity world XYZ. In terrain.json the walk vertices are local to the ground module. The GLB omits ground. Read cameras.json for poses. The base view and facade toggle use the Corner camera.

## Cross-border checks

| Edge | Result | Follow-up |
|---|---|---|
| East Q06 | District check_pair passed 366 knots, maximum 0.000223 mm and four reciprocal ways. Actual buffer heights, material names and RGB agree across 39 intervals. | Retain Q06 cut-segment rounding. Raw east exit shifts reach 6.93 mm. |
| South Q08 | District check_pair passed 384 knots, maximum 0.000072 mm and four reciprocal ways. Q08 source grid agrees at 343 stations. Projected material order agrees across 13 runs. | Check final neighbor mesh, junction paint and props before integration. |
| North Q20 | Four exits supplied. | Two service cuts differ from raw by 7.99 and 2.72 mm due to east-edge controls. Coordinate input precision. |
| West Q22 | Three exits supplied. | Await reciprocal profiles. |

See neighbors.json, south_check.json, south_sources.csv, south_material_sources.csv, materials_Q06.csv, fence_exits.csv, seams.csv and raw_exits.csv. Digital agreement does not establish survey accuracy. The southeast corner matches Q01 northwest within 0.004 mm. At Z −506, 134206848 and 161150732 share one fence point at X −1369.964826. Avoid duplication. No crossing fence is instantiated in this property study. Q07 owns 273451522 extending 7.94 m² south and 129704234 extending 171.35 m² east. Keep 274846177 and 273451523 with Q08, 243743668 and 129704236 with Q06.

## Reproduction and QA

On the owner's machine use the existing Tavda-Q06-draft/env/Scripts/python.exe with -B, Python 3.12.2, NumPy 2.3.5, Shapely 2.2.0, Pillow 13.0.0. Run from Q07. WORK is an existing private scratch directory in the assigned chat workspace. The checked-in source.json is sufficient for geometry. Optional reduce.py takes the original OSM map response path, reads the local pinned rasters and checks the 361 Q01 codes. A new response may change the snapshot.

1. Run survey.py, ground.py, property_mesh.py, register.py and finish.py in sequence. The latter prepares material swatches.
2. Run portable Blender 4.3.2 with --background --factory-startup -t 4 --python-exit-code 1 --python blender.py -- WORK. The editable scene and GLB go here. Intermediate triangles and renders go to WORK.
3. Run finish.py bake WORK, preview.py WORK, qa.py and south.py. The last two use the read-only district and neighbor folders. Check the pair fields in neighbors.json after every change. Reopen the scene with --background --factory-startup Q07.blend --python-exit-code 1 --python check_blend.py.

Two Blender passes produced identical Q01M hashes listed in qa.json. Reopened 86 closed property meshes and 21 packed textures. All 13,340 GLB triangles and 15,738 district triangles passed finite geometry, normal and winding checks. The 2,398 ground triangles match the walk array. Splitting shared edge segments before float32 conversion eliminated small gaps at T junctions. Uncovered plan area 0 m². Centerline residual about 0.00000125 m after export. Maximum model mismatch below 0.001 mm across 2,145 profile and 1,366 border points. Sixteen perimeter controls show 0.14 m embed. These are software tests. Six preview images decoded in Chrome and the keyboard cycle passed.

**Next review · Astra High.** Verify the conflicting street numbers, wall extent, fence and roof using an authorized street view or field measurements, then compare both approaches and the yard in isolated Unity 6000.3.30f1 URP 17.3.0. Recheck seam colors, culling, contact, gate clearance, collision, controller traversal, loader behavior, LOD and performance in Editor and Player. The lead owns shared validation and Atlas. Record house, yard and garden approvals separately. No journal or live claim commands were used.
