# 50 Pushkina · Q01-274846178

**September 2024 inspection available.** The [Editor checks](../Desktop.md) covered the shared mesh swap, roof and wall hits, release in gate and legacy modes, and reinspection. Keep the Model16 source, both exports and pose intact. Use the three generated replacements together. Both fence joins still need visual review. Physical access and owner review remain open. Preserve the earlier field evidence.

[Matched local projections](comparison.png) · [Inputs, exclusion ranges, world probes and contacts](findings.json) · [Replay](../../../tools/District19/Q01/check.py)

## Identity and evidence

The Q01 source lists 274846178 at 50 and 274846129 at 31. Their plate centers are on opposite sides of Pushkina 46033690. The Model16 pivot (−1136.19, 36, −249.92) m lies 5.885 m east and 1.27 m south of the old center. Scale 1, yaw 0, X east, Y up, Z south. Rotation is baked. Apply each world origin once. The 15.8° frontage frame serves clipping and tests only.

Model16/Q01/evidence.md identifies the hip and west cover from the [September 20, 2024 overhead observation](../../Q01/SOURCES.md) and a separate undated comparison. The local fit has 1.09 m RMS on four controls but misses the old plate by about 6 m. Preserve metre-scale uncertainty. April 2021 is a separate observation. No verified frontal photograph supports the window schedule. The entrance, roof heights, fence alignment, west cover use, low vegetation, bed cover and soil interpretation remain provisional. House, yard and garden each await owner review. No new imagery, private material or plate details.

## Swap contract

1. Activate only with Q01-274846178 in September frame 0. Use the pinned Model16/Q01/placement.json object. Keep replace = ["274846178"] in source. Do not pass this ID to street.Lots, which addresses Kirova. The [inspection loader](../../../Assets/Scripts/Tavda/TavdaParcels.cs) treats Q01 as a modular replacement.
2. Read findings.parts. Within each source material, remove the listed zero-based inclusive **triangle** intervals before compaction. Regenerate from the matching input hash only. Load the outputs as Q01M with their recorded origins and Solid filter. Swap each MeshRenderer and MeshCollider together. Never hide the whole parent of the plant studies or instantiate a second terrain.
3. Swap Q01/q01_g3_ne_row (172 faces removed, 88 solid), Q01/q01_static_details (170 removed, 40 added, all solid) and Q01/q01_vegetation/plants-strip (151 removed, 19 solid). Keep the underlying q01_vegetation renderer and collider disabled in this frame. Preserve vegetation visibility controls, parking-clear, the six parking studies, roads, shoulder, ground and other dates. Use the active strip indices below. Original plant indices apply only to the unmodified source.
4. Attach the new visual with no collision. Use the separate solid export for collision only. Preserve CPU data until cooking completes. On exit or direct switch remove both new layers and all three replacements, restore the correct original state for the destination frame, and sync transforms. Check twice in Editor and Player. Validate the independent Q01 scene and an untouched property.

| Frame 0 source | Material | Inclusive indices | Action |
|---|---|---|---|
| static details | fence_wood | 438–443 | Clip at −19.8 m, retain west |
| static details | fence_grey | 174–221 | Remove |
| static details | fence_grey | 222–227 | Clip at +9.29 m, retain east |
| static details | metal_fence_dark | 2566–2675 | Remove |
| plants-strip | bark_trunk | 1653–1671 | Remove line 142 trunk |
| plants-strip | foliage_dark | 1734–1835 | Remove line 142 crown |
| plants-strip | bush_green | 3300–3329 | Remove line 345 |

## Checks and limits

Both outside spans of way 93323537 retain nine clipped triangles each. Each gets an eleven-triangle return ending inside its F04 post. The two post contacts project to about 0.00255 m² each. The east retained edge and return also overlap the start of F05 by about 0.00115 and 0.00326 m² in plan. The unchanged District16 overlap test cannot accept these joins. Keep the threshold. Review the join geometry explicitly, including from the rear. No other positive-area overlap with the checked Q01M solids remains. Projection alone cannot establish a three-dimensional collision.

All 171 sampled entrance segments clear the residuals and the new solids without F02/F03. Both closed drive leaves and the closed wicket stop their respective segments. These samples avoid hinge margins and the 30 mm center gap. Opening is a diagnostic exclusion only. Recheck with a controller, the three steps, narrow metalwork, gate clearances and both post returns in Unity.

At the former house center the old first hit at Y 40.96844 m disappears. The new roof there hits at 39.72432 m. At the pivot, the visual ridge reaches 42.787 m and the solid roof 42.65 m. At 31 all five hits are unchanged, first Y 40.91973 m. The visible hull clears the actual shoulder by 0.184 m and the solid hull by 5.154 m. Yard patches are about 15 mm above the district walk at 5,153 vertices and centroids. No ground or camera height adjustment is warranted.

All eight isolated previews were inspected. The front fence masks the lower windows, the court exposes the west steps, and the garden view shows the provisional cover. Use cameras.json for the matched front, 1080 × 640, vertical FOV 57.004899888545694°, with final display reflection. The parcel fallback of 46° crops this comparison. All six eye-level views check against the district walk at 1.72 m. The supplied comparison uses local depth-tested geometry at half resolution and includes T11 near geometry. Its flat colors do not predict final rendering.

Geodata © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL 1.0. Preserve [elevation attribution](../../Q01/TERRAIN_ATTRIBUTION.md) and original source notices. No external imagery is bundled.


## Replay

From the repository root, set `TAVDA_BASE` to the clean baseline and `MODEL16` to the archive containing Q01. Use a fresh output directory outside both inputs. Use one numerical thread. The script creates three Q01M files and findings.json. With the same checkout, pack and environment, compare their SHA-256 values across runs. Byte-level source pins are sensitive to line endings. No change to the shared scene or Atlas.

```powershell
$env:OMP_NUM_THREADS=$env:OPENBLAS_NUM_THREADS=$env:MKL_NUM_THREADS=$env:NUMEXPR_NUM_THREADS='1'
$out = Join-Path ([IO.Path]::GetTempPath()) ([guid]::NewGuid().ToString("N"))
python -B tools/District19/Q01/check.py $env:TAVDA_BASE "$env:MODEL16/Q01" $out
```

Run the gate probes again after activating the parcel, then after switching directly to another inspection and returning to the original district. The offline negative controls restore one stale layer at a time. The three source geometries each trigger a failure. Check actual cooking, culling, visual contacts, normal maps, daylight and performance separately in Unity.


## Western margin and materials

The original generated tree at plants.csv line 241 reaches Y05. In 21 crown triangles at least one edge crosses the outbuilding visual. The same count crosses its solid. This is a visual intrusion. The trunk clears the new solid and the old crown has no collider. Keep 241 for adjoining review. The alternative in findings.west_margin was tested by excluding its complete trunk and crown in memory only. If ownership is resolved, choose the indices for the correct input stage. Line 287 remains visible in the west approach and retains its original contacts. No real stem location or species inferred.

The two GLBs bake to 96,347 and 1,780 triangles. All 44 authored maps match the embedded bytes. Use sRGB albedo, linear tangent normals, neutral tint and authored roughness and metallic. Three two-sided leaf materials are opaque. The building bake leaves leaf shading off. Do not mark them as alpha masks. Check their lighting in URP. The simplified house collider closes recesses, and the divider blocks gaps between pickets. The closed leaves and wicket are static.

## Dated foreground

In a temporary directory the baseline generator ran with seed 290924. Capturing house, fence and plant calls before baking tied the selections to their IDs. Replaying rounding and degenerate filtering reproduced every position in material order for the original building row, static details and plants. Plant numbers count the CSV header as line 1. Applying all 24 existing strip exclusions reproduced the frame 0 vegetation buffer face by face. The gate study uses a different buffer.

- **Keep frame 0.** T11-N1 projects onto Y03 and Y04. T11-W1 projects onto Y04. They clear all new solid footprints by approximately 2.004 and 5.503 m respectively. Preserve all other T11 and T13 studies. No individual planting inference follows from these decorative overlaps.
- **Keep the aerial diagnostic separate.** In frame 6, T12-N1 and T12-W2 have vertices inside F05. See diagnostic_vertex_in_F05 in the two records. The latter also projects over G01. These objects have no colliders. Do not trim the measured foliage or activate the parcel in that frame.
- **Keep the parking switch intact.** The old six-car hull clears the visible parcel hull by 67.12 m. The 2,952 car triangles are absent from parking-clear and all other faces match. The six September 2024 vehicle hulls clear by at least 64.68 m after yaw. The disputed seventh clears by 61.81 m in frame 5. The June 2019 sidecar and July 2026 truck clear by 48.24 and 71.20 m respectively in their own frames. No car mask or vehicle addition at 50 is justified.

The replay checks all 23 relevant TVD1 studies at their indexed transforms. None has a lower mesh. Conservative radius bounds reject the remaining 30 near and lower meshes. Hull gaps are plan-view lower bounds. Counts in over_yard and over_solid refer to projected indexed vertices, not plant counts or contact areas.
