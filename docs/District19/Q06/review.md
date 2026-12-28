# Q06 · 60A 9 January Street · July 2026

**July 2026 inspection available.** The [Editor checks](../Desktop.md) covered roof and wall hits, release on neighborhood comparison and reinspection. Use only Model16 feature `129704237`. The switch uses the Q06 site ID. Keep the existing 35 Kalinina prefab. Its Model16 revision `274846137` remains on hold and has no role in this bake.

## Switch contract

1. Inspection enables the Q06 studied root. Record the starting state for comparison. Resolve `TavdaNeighborhood.Sites[129704237]` by cell and ID. Its resource is `Q06/Q06_129704237`. The stored root rounds Y to 29.95275. Place the new sibling under `Current` at world XYZ **(−1274.675, 29.952748358192995, −653.49) m**, unit scale, identity rotation. Add the origin once. No mirroring.
2. Prepare the inactive pair. Use the visual as renderer only and the dedicated solid as a readable MeshCollider. Disable the complete old site before activating the new pair, then sync physics. The old root owns 14,845 active visual triangles across Building, Planting, Sheds and Surfaces, 5,168 inactive Optional triangles and 3,240 collision triangles across BuildingCollider and ShedsCollider. Stacking produces 16,998 XZ solid triangle pairs, of which 2,925 also overlap in height range. These are broad-phase candidates.
3. Preserve all 18 other prefab roots, the six baseline holds, the three Paired/Q06 modules and their visibility settings. Keep ground and the district walk. Leave the raw quarter fallback under `Original` alone. Raw vegetation would overlap the study. Do not stack both roots, cut a fence, suppress the whole optional layer or let a second terrain collider load.
4. On exit, direct parcel switch, J, study change or rebuild, deactivate the candidate before restoring the original site. Check the destination mode explicitly. Check exactly one old/new pair, then sync physics. Run `TavdaNeighborhood.Check` outside inspection or account for the replacement in its all-sites-active assertion. Verify restoration with the same camera, roof and wall probes.

At `308c627` the District16 builder assumed a single object per pack and accepted only the special Q02 replacement. The [inspection loader](../../../Assets/Scripts/Tavda/TavdaParcels.cs) now resolves the Q06 replacement through neighborhood sites. Zero would stack the prefab. Keep the single-object replay fragment separate from the joined index. Keep the July 2026 observation independent of the Kirova street date.

## Evidence and checks

The authored pack and its images stay local. [Findings](findings.json) pins inputs, gives full-precision world probes and records all three track centerlines. Pair counts use triangle projections including vertical faces, then Y intervals. Raw conflict counts are [visual, solid] pairs passing both filters. Clearance distances are in plan. The offline checks do not simulate controller width, gravity, PhysX cooking, shader transparency or visibility through masked leaves.

- Both GLBs passed District15 TVD1 bake and readback. 128,716 visual and 256 collision triangles. Zero rejected or opposed triangles. All 12 collision groups have paired directed edges and positive signed volume. The roof is elevated by design. Remaining solids reach the walk at sampled low vertices. Ground varies 0.556 m across the wall corners.
- All 72 embedded visual maps match authored pixels. Use sRGB base color, white tint, linear normal data and the importer's UV flip once. Preserve 36 material batches, including six double-sided cutouts at 0.419 with leaf shading.
- The projection check found no conflict with Paired modules or the two neighboring prefab bounds requiring triangle checks. Road, path and slab clearance is 0.074999 m visual and 2.131551 m solid. The nearest retained fence is 61.799 m from the visual. All 237 road_worn triangles retain their exact coordinates and remain visual only. The shared q6_fence still stops controls P058 and P059 at 0.584626 and 1.241983 m. P002 stays clear. These controls check preservation only.
- Southern lane and west track centerlines clear the projected solids by at least 1.598 and 2.796 m. The north footpath meets the bottom steps over 0.31044 m. Only the landing collider projects onto it. Three tread tracks rise at most 0.16004 m per step. Nine approach rays pass above the stairs, nine strike the closed building. Pole and four modeled trunk rays hit. No new gate is established.
- Keep the original front eye and target at 46° vertical FOV, 1280 × 800 for source comparison. The front eye is 1.72000012 m above the district walk. Eight street poses agree within 0.001 m. The roof probe starts 14 m above the origin. The previous solid lies 4.264818 m below the start and the candidate 4.0 m. Verify actual root identity too.

## Appearance and limits

I inspected the Model16 software previews A60_prior_front, front, overhead, landing, rear and shed. The earlier plain panel gives way to a fitted illustration, grouped upper windows and a weathered corner. The front tree masses screen much of the entry. The landing view shows the steps meeting the worn path between the rails. The overhead and rear show the curved lane next to the shed row. These previews omit wider district context.

- House evidence in Model16/Q06/evidence.md includes Yandex Mirrors southbound frames 17 and 20 on 9 July 2026 at Rabochaya and 9 January. The north entry, rear openings, secondary stacks, dimensions and bank profile remain estimates.
- Yard evidence includes Maxar WV02 on 15 April 2021 and Vantor Vivid WV03 on 20 September 2024 plus undated overhead comparison. Verify shed ownership, pole, wire anchors, trunk locations and screening in the joined scene. No dated vehicle or gate inferred.
- Vegetable garden rows are unresolved beyond the southwest roofs. No planting or ownership claim. Owner review remains open for all three categories.

Original procedural maps by the Model16 Q06 study. No source imagery redistributed. Map geometry © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL 1.0. See [terrain credits](../../Q01/TERRAIN_ATTRIBUTION.md). H = 44 + Y, unknown survey datum.

## Reproduce

Use Python 3.12 with NumPy, Shapely 2 and Pillow. From a writable scratch directory outside the checkout, set OMP_NUM_THREADS, OPENBLAS_NUM_THREADS, MKL_NUM_THREADS and NUMEXPR_NUM_THREADS to 1. Set `TAVDA_REPO` to the project root, `TAVDA_BASE` to the clean baseline and `MODEL16` to the archive containing Q06. In PowerShell run `python -B "$env:TAVDA_REPO/tools/District19/Q06/check.py" $env:TAVDA_BASE "$env:MODEL16/Q06"` and compare the JSON on stdout with findings.json. The script imports District15 from the supplied baseline. It requires the pinned local pack. Use `--stage <empty-external-folder>` to retain both TVD1 buffers, Textures and a single parcel.json object for HQ. Default mode removes temporary outputs. The map digest hashes concatenated lower-case SHA-256 strings in sorted source path order on Windows.
