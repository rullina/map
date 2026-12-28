# Q20 | Integration handoff

Open Preview.html locally in desktop Chrome. Use the arrow keys for ten Blender views. The chart switches between equal scales and fourfold vertical exaggeration. The geometry always uses metres. The terrain-only Before view uses the Corner pose. No prior Q20 Blender scene existed.

**Hold the house.** Verify the wall and footpath at both borders before placement. Q20 owns the full stepped building, with 51.707 m² in Q21 and 16.456 m² in Q07. Q21 records the same owner. Ground ends at the Q20 boundaries, so the exposed base in isolated renders is deliberate. Compare seating.csv against actual neighboring meshes. Q07 and Q20 cover 146 perimeter samples. The remaining 53 currently use grid elevations only. The highest model wall base has at least 0.13 m embed by design. The base is a visual support, with no engineering claim.

## Contents and transforms

- Q20.blend contains the ground, separate plinth, walls, roof, six yard overlays and a garden observation. Edit these directly or regenerate from study.json and site_mesh.py. Keep manual changes separately. The overlay shapes are observations with unknown heights. Omit them from collision. Openings, finishes, vehicles, planting and drainage remain open.
- q20_override.json and q20_ground.bytes form the ground-only Q01M v1 candidate. No buildings activated. Add (−1519,20,−956) once to local XYZ. Mesh and walk triangles match. No new Unity assets, loader edits or collider assets. Omit any competing base surfaces.
- 129703800.glb contains only the three house meshes. Apply glTF node translations then add (−1661.241631,22,−815.813237) once to raw glTF XYZ. Blender local (x,y,z) maps to district (x,z,−y) plus this origin. Verify importer reflections, front wing on the south and narrow rear to north. See placement.json and cameras.json. Ensure unique ID and disable any matching proxy and collider only after approval.
- The survey CSVs preserve dates, aliases, estimated widths, native grid profiles, drainage gaps, registrations, cross-border fences and owner records. Links and access logs contain no provider photographs. Retain all notices in evidence.md and TERRAIN_ATTRIBUTION.md.

## Offline checks

- Local district reference at 8c99b0e6cc8c983e0667c72e6f687e17587fa1df, clean district/school at inspection. No writes to district, Atlas or neighbors. No shared generator or verify.py runs, since they rewrite shared outputs.
- Q07 south passed district check_pair at 343 combined stations. Four exits agree. Both actual mesh buffers agree over 43 material and RGB intervals, maximum height delta 0.000239 mm. For ways 135152563 and 135152564 apply Q07/Q06's two-decimal source endpoint convention only to the respective crossing segments. The raw cuts differ by 7.99 and 2.72 mm. Preserve both in raw_exits.csv.
- Q19 east matched 384 profile stations and eight survey crossings including both cuts of 1583910394. Q21 west matched 369 preview stations and four plan crossings. Neither comparison proves complete mesh, material or width agreement. Q41 north still needs five reciprocal exits and a profile. See neighbors.json for standard files and qa.json for the additional Q21 preview. Corners, shoulders, fences, collision and joint traversal remain open.
- Path 129101945 is 0.758516 m from the wall at its closest. A 1.70 m strip overlaps 1.5833 m² across three cells. The Q20 and Q07 mesh intersections match source predictions. The western value is predicted only. See path_conflict.csv and skill-improvements.md. Do not move the wall or unilaterally shrink the path.
- Blender 4.3.2 reopened with ten packed original textures, three closed outward solids and seven upward survey overlays. GLB passed position, winding, UV and embedded image checks on 94 triangles. Terrain passed all 2,894 triangles, 755 route and 1,384 boundary probes. All eight selected files reproduced exactly in replay.csv. Chrome desktop checked ten images, keyboard cycling, chart toggle and final station.
- Atlas proposal for the integration lead only. Record the Q20 terrain and property study, import local access failures with unique WEB IDs, keep house, yard, vegetable garden, georeferencing, ditches and integration open. No acceptance claimed.

## Reproduce

Use the existing Tavda-Q06-draft/env/Scripts/python.exe with -B and Tavda-Tools/blender-4.3.2-windows-x64/blender.exe, both under D:/Unity/Projects. Set TEMP and TMP to a scratch directory inside Q20 and OPENBLAS_NUM_THREADS to 1. From Q20 use the supplied source.json. Optional reduce.py takes a private OSM response file and requires the local pinned rasters. A new request may differ.

1. Run survey.py, ground.py, site_mesh.py, register.py and preview.py in sequence.
2. Run Blender with --background --factory-startup -t 2 --python-exit-code 1 --python blender.py. Append -- skip only to omit the renders on an unchanged repeat.
3. Run Blender with --background --factory-startup -t 2 Q20.blend --python-exit-code 1 --python reopen.py. Run tests.py with the adjacent project and survey folders available, then check_preview.py with local desktop Chrome. Review qa.json, reopened.json and the hold separately. Test success preserves the known conflict.
4. The integration lead should compare actual Q21 terrain, measure path width and wall clearance across Q07/Q20/Q21, then run the isolated district rebuild, Atlas checks, Unity 6000.3.30f1 URP 17.3.0 Editor and Player tests. Check culling, contact, openings, route traversal both ways, loading, LOD, material response and performance before owner review.

**Recommended continuation · Astra High.** Resolve the corner clearance and obtain scaled ditch sections plus dated views of No. 17 from both approaches and the rear. Preserve the three separate owner decisions.
