# G08 · Specialist handoff

Open **Review.html** for 11 local Blender renders. Open **G08-274846141.blend** in Blender 4.3.2 for editable metre-scale meshes. Only A24 is visible by default. Toggle both viewport and render visibility for every collection when changing dates. The saved file has no parent geometry, external materials or links to private media. Render context was linked in memory after saving.

## Integration lead · keep disabled until review

1. Pin Q08 by replacement.json. Reject a changed parent and compare the new material groups before import. Q08 owns all of 274846141, including 5.042777 m² of the patch mask in Q01. Do not register a second building or edit terrain. No terrain profile, road exit or shared border changes.
2. Switch **one** variant at a time. A24 is the 2024-09-20 candidate, GU the undated comparison. P14 has historical plant envelopes only and no replacement ground. Keep P14 out of production. Revert by unloading G08 and restoring the exact parent groups.
3. Remove only the 30 objects in remove_ids.json, or filter the corresponding six material groups from the two pinned caches. Remove any corresponding proxy colliders. The buffers do not encode colliders. Never disable the whole yard. No G08 collider or LOD is supplied.
4. Use modules.json with the Q01M v1 caches. Each entry maps stable Blender names to material-local [first triangle, count], zero-based. Add Unity origin_world (−1371.83, 34, −322.755) once, quaternion (0,0,0,1), scale (1,1,1). Vertices already use Unity axes. From Blender apply (X,Z,−Y) after object translation. For trace (u,v), add (11.92u−3.93v, 3.93u+11.92v)/hypot(11.92,3.93) to the XZ origin. Surface Y is native Q08 grid + 0.012 m, as in Q08. H = 44 + Y. No OBJ reflection on binary data.
5. Keep the original movement surface, green breaks, return, gate, drive, front growth and fence. Compare visible gaps from both street approaches and the saved eye poses. Check depth flicker, gate clearance, cross-seam movement, culling, shader response, collision and load/unload twice in Editor and Player before activation. Get owner acceptance separately.

| Parent file | Remove exactly | Count |
|---|---|---|
| q08_patches.bytes | q08_center, q08_west, q08_rear, q08_east | 4 objects, 37 triangles |
| q08_yard.bytes | q08_bed · West stripe &#124; count estimated, unsuffixed and .001–.023 | 24 objects, 288 triangles |
| q08_yard.bytes | q08_pale · Pale strip &#124; use unknown, unsuffixed and .001 | 2 objects, 24 triangles |

## Findings

- Baseline, A24 and GU plans align at the green margin and keep the return open. GU resolves the two pale traces as flat, separate outlines. A24 preserves partial tonal marks without the raised ridges. Distinct color patches and fitted rectangle edges still look schematic at eye level. No proof of bed height or material. The parent cut and terrain are digital constraints only.
- The P14 fitted photo pose reproduces the measured profiles, while the Q08 near fence obscures most of the growth. P14_Sightline hides 105 east fence parts in the unsaved render scene to isolate that obstruction. The historical photograph, unlike the render with the fence, shows soil above the planks. Fence height, camera elevation, slope and changes since 2014 are confounded. Do not lower or delete the real fence based on this test. The green terrain in P14 is preview context. The visible plant solids are measurement envelopes.
- tests.txt records direct readback of Q08 and Q01 ground, normals, names, contact, masks and reprojection. Maximum cut difference 0.000126 m², retained contact below 0.000050 m² due to floating-point partition boundaries. No interior overlap detected. Three caches, modules.json and remove_ids.json matched across builds. No Unity launch, field survey, automatic approval, Atlas edit, publication or owner sign-off. atlas_delta.json is a proposal for the lead only.

## Rebuild in the original layout

Run in G08 with the pinned Q08 sibling and Tavda-District checkout. Protect manual edits first. Scripts overwrite generated G08 files. Keep the scratch folder local. No install needed.

~~~powershell
New-Item -ItemType Directory -Force work,views | Out-Null
$env:TEMP="$PWD/work"
$env:TMP=$env:TEMP
$env:BLENDER_USER_CONFIG=$env:TEMP
$env:PYTHONDONTWRITEBYTECODE="1"
$env:OMP_NUM_THREADS="1"
$env:OPENBLAS_NUM_THREADS="1"
$gis="../../Tavda-Kirova-Review/env/Scripts/python.exe"
& $gis -B prepare.py
& ../../Tavda-Tools/blender-4.3.2-windows-x64/blender.exe -b --factory-startup -t 2 --python-exit-code 1 -P model.py
& $gis -B tests.py
~~~

Astra High should resolve the side-view camera and fence with independent ground control and dated opposite-angle imagery. Recheck which structures are inside the divider, then reassess each seasonal plant and match the current ground material. Q08 or integration alone can adopt a variant.
