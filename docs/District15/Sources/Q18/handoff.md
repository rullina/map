# Q18 | Offline handoff to Astra High

Use the matching pair q18_ground.bytes and q18_override.json. Ground only. Base 8c99b0e6cc8c983e0667c72e6f687e17587fa1df. The original Q18 survey and lot supplement stay frozen. This pass supersedes earlier Q18 ground previews, including the ce36bd5b hash in Q17 and Q19. Both seam files remain identical to the earlier pair. [Replacement IDs](replacement.json) · [Measurements and limits](evidence.md) · [Licence](licence.md)

## Integration in an isolated copy

1. Check the archive against Q18-pass2.zip.sha256, then verify SHA256SUMS inside. Confirm the module hashes in district_check.json and peer contracts in neighbors.json before combining. Repeat checks after any input change.
2. Install q18_ground.bytes and q18_override.json under Assets/StreamingAssets/quarters. Put seams.csv and border_heights.csv under docs/Q18. Keep one Q18 ground and no duplicate road or collision layer. Preserve existing independent non-ground modules if merging into a richer manifest. No houses, vegetation, vehicles or property IDs are replaced.
3. Use binary coordinates unchanged, identity rotation and scale 1. Add origin_world [−919,20,−956] once to local render or walk vertices. Bounds include the perimeter for geometry. Ownership includes minima and excludes maxima. Q18 owns north and west seams. The OBJ filename is export metadata. Only the OBJ converter mirrors X and reverses winding. Retain all seven surface groups, including q18_crossing_band RGB b2afa0.
4. Use tools/assemble.py with Q18 Q05 Q19 Q17 and an unused output folder to reproduce the exterior check. Rebuild the district's single walk mesh from native planes, clipping the district perimeter only. Extend the district selection and nodes with Q18's source.json window at column −104 and row −163 offsets from Terrarium indices, so the first sample is i=15, j=−30. Verify overlapping codes. Rebase to the combined Q01 origin. Keep one welded collider under the district loader. Do not attach another floor to Q18. The stock five-cell district selection excludes Q18.
5. In the combined Player and Editor, test reloads, cooking, both directions across all exits and corners, the oblique Lenina edge, crossings, school entrance and Zavodskaya descent at eye level. Compare shader and paint appearance, physical contact, vehicles, shadows and performance. No Unity run, publication or owner approval here.

## Offline results

[Saved geometry](tests.json) covers 90,000 m² with zero measured gaps or overlaps, upward faces and identical walk and render triangles. The 1,364 profile points come from actual border segments, including metre anchors. [Independent pairs and combined assembly](district_check.json) passed 17,928 exterior triangles through the unchanged district writer using read-only path mapping. [Full interval data](neighbors.json) use Δ = Q18 minus peer for X, Z, ground Y, surface Y and width, followed by heading opposition error and both surface names.

| Edge | Peer | Paired exits | Profile knots | Mesh intervals | Max mesh gap mm | Material difference m |
|---|---|---:|---:|---:|---:|---:|
| South | Q05 | 6 | 383 | 42 | 0.000239 | 0 |
| West | Q19 | 7 | 351 | 51 | 0 | 0 |
| East | Q17 | 2 | 337 | 37 | 0.000120 | 0 |

Q39 north is open at way 275893981, X −778.335560, Z −1106, Y 14, width 3.6 m plus 0.65 m shoulders. No reciprocal mesh was supplied. Q19_plan.csv compares the older survey only. The paired tests use the newer binaries. These checks establish digital continuity. Actual ground registration remains open.

An independent four-cell native floor test at the local Q18 origin produced 2,044 upward faces, 1,176 vertices, 360,000 m² and zero open interior edges. At 15,069 render points the greatest floor discrepancy was under 0.0013 mm. This in-memory test is separate from the actual district collider.

[Spanning footprints](spanning.csv) samples ground extrema over all face intersections for seven outlines in fourteen cell portions. Preserve osm-way-129127852 once under Q18 across Q05 and Q19. Terrain varies by 0.182 m across that footprint. Parts of 273447636, 273934396 and 273934416 extend outside these four meshes. Building bases, stairs and wall contact require actual building geometry.

## Reproduction

Use the existing D:/Unity/Projects/Tavda-Q06-draft/env/Scripts/python.exe with -B and one numerical thread. In the original folder layout run replay.py to regenerate and verify all data twice. It expects the sibling district tools, Q05 root, Q17/pass2, Q19/pass2, frozen Q18 files and the local Terrarium source. [Replay](replay.json) pins versions and 22 data hashes. Standalone build.py needs only source.json, observations.py, NumPy and Shapely to emit the ground, override, exits and measurements. check.py extracts border_heights.csv from the binary. reduce.py is an optional provenance step requiring the original private XML. No network access or installation is needed.
