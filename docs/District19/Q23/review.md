# 19 Bazhova · Q23-274254813

**July 2026 inspection available.** The [Editor checks](../Desktop.md) covered roof and wall hits, the 624-triangle collider and final reset. Physical travel and owner review remain open.

The source GLBs passed two isolated district bakes at 308c627be6149702612258d82ec5e3fb83acad2b. Preserve the July 2026 study intact. The [source pins](../../../tools/District19/Q23/sources.json) add an explicit vertical field of view and select the geometry-only collision path. [Findings](findings.json) contain SHA-256 values, world XYZ in metres, unit rays and nearest front-face distances. These are offline checks.

## Placement and coexistence

- Parent once under Q23. Add (−1694.9446482241142, 36.999008, −209.32238750036203) once, scale 1, yaw 0. X east, Y up, Z south. The mean of four original outline corners is in QC3. Q23 owns X [−1969, −1669), Z [−506, −206). Both meshes cross the southern and eastern limits. Check containment in the union of Q23, Q24, Q08 and Q09 with those exact four terrain hashes. No clipping or additional roots.
- No existing 274254813 in the four manifests. Leave replace empty. Keep [17 Bazhova](../../District15/Sources/Q23/handoff.md) (274254811), its collider, soil, sheet fence, piles and tree switch. Keep q23_trees as the earlier renderer and parent of Q23-T01/T02 with both LOD1 files. The existing district selector hides the parent renderer while showing the studies. Do not enable both editions together or assign collision to that vegetation.
- Minimum XZ separation from 17's yard is 1.632115 m visual and 3.684113 m solid. Soil clears by 6.082655 and 6.059895 m. The nearest tree study clears by 13.490625 and 15.571859 m. All other tested modules clear. The JSON lists visual then solid for each pair. Recheck U1 and F3–F5 against any new layers outside this baseline.

## Replay

From a fresh writable staging folder, set `TAVDA_REPO` to the project root, `TAVDA_BASE` to the clean baseline and `MODEL16` to the archive containing Q23. Use Python 3.12 with NumPy, Shapely 2 and Pillow. The [check](../../../tools/District19/Q23/check.py) runs District16 parcels.build on this one entry, redirects the generated files to a temporary directory and reads both TVD1 buffers through check_parcels.payload. Keep assertions enabled. Compare the JSON with findings.json on the same environment.

```powershell
python -B "$env:TAVDA_REPO/tools/District19/Q23/check.py" $env:TAVDA_BASE $env:MODEL16 > replay.json
```

- 144,250 visible and 624 solid triangles. Zero opposed or degenerate faces. Minimum signed face-to-corner normal dot exceeds 0.999999 on both. All single-sided groups have positive signed volume. The visual mesh has 22 materials and 44 embedded 512² maps. Lace and Shade share a byte-identical normal map, yielding 43 unique texture files. The collider has one index range and needs no textures. Use sRGB albedo, linear normals, neutral tint, scalar roughness and metallic. Only Dark, Lime, Willow and Reed are two-sided. No alpha masks. Verify daylight, oblique light and backfaces in the FieldSurface shader.
- Keep the supplied front eye and target. The joined walk places the eye 1.719998963934927 m above grade. Exact 1.72 m would add about 1 µm. Preserve 83° horizontally. The default 46° narrows the view. The isolated source replay uses 56.79711436469377° vertically at 1152 × 704. The [integrated Q23 entry](../../District16/sources.json) uses 52.91519898948601° at 1600 × 900. For that desktop comparison, crop 28 rows from each vertical end of the source and scale by 25/18. Both finished images already include the intended horizontal orientation. B3 is a separate elevated approach.
- Checked all eight source CPU previews. Front and close show both window bays above the closed blue run. Side and B3 show the northern foliage screen. The southern view has real model occlusion by U1. Keep its pose. Repair shows the exposed ridge band. Overhead and rear separate the visible roof, yard and two soil patches. The previews omit the joined foreground and cannot establish hidden construction.

## Runtime targets

Use the start and dir arrays in findings.json on the active parcel. Distances below are metres. The solid names identify source pieces within one combined collider.

| Probe | Expected result |
|---|---|
| F1 / F2 | 1.550177 / 1.707758. All 193 sheet stations hit at 0.22, 1.00 and 1.59 above the pivot. |
| North | All 23 rays clear 2.1, then hit A1 at 2.86. No through entrance established. |
| W1 / W2 | Visible blinds at 1.049, solid front at 0.890. Both windows are closed. |
| Return | Posts at 1.010, recessed wall at 1.870. Deck top 0.45 above grade supports posts. |
| U1 / V2 | Pole 1.076728, bole 0.528465. Asphalt clears solids by 0.982341 and sidewalk by 1.695170. |
| Roof | Downward visual hit at 3.753550, simplified house collider at 6.310000. Use the latter for physics. No walkable pitched roof. |

Base offsets use downward faces with normalized Y below −0.5, clipped against the district walk at every triangle break. Negative values are embedded. F3 is shallowest at 7.415 mm near the Q08 boundary. A3 embeds 0.109–0.300 m. Only V2 projects over the sidewalk, covering 6.107 m² at least 3.248976 m above the walk. Check physical travel both ways, F3, fence ends and the post gap in Editor and Win64. With vegetation on, check 17 and the original trees before inspection. Inspect 19, switch to Q34, return to 19 and release it. Keep 17 and the T01/T02 studies visible throughout this study sequence. Check that the 19 collider disappears on switch and release. Selecting the original tree layer also releases 19. Verify that state separately.

## Evidence and limits

Model16/Q23/evidence.md and inventory.csv document the 27 July 2026 B1–B3 frontage, Vantor imagery of 20 September 2024, Maxar of 15 April 2021 and undated overhead context. Registration uncertainty is metres. House rear and dimensions, yard access, cover and fence ownership, vegetation supports and garden use remain open separately. Retain local evidence and original materials. Exclude restricted imagery and work files. Only the owner can accept appearance.

Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). Retain terrain notices for [Q23](../../District15/Sources/Q23/TERRAIN_ATTRIBUTION.md), [Q24](../../District15/Sources/Q24/TERRAIN_ATTRIBUTION.md), [Q08](../../District15/Sources/Q08/TERRAIN_ATTRIBUTION.md) and [Q09](../../District15/Sources/Q09/TERRAIN_ATTRIBUTION.md).
