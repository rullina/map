# Q14 · 81 Kirova · 274846259

**July 2026 inspection available.** The [Editor checks](../Desktop.md) covered one renderer, a 644-triangle collider, wall and roof hits and final reset. No prior lot needs suppression. Use the revised collision and editable Blender file with the original full visual. [Machine results](findings.json) include full-precision world rays, surface normals, closest XZ pairs, contact extrema and input and output hashes. [Read-only replay](../../../tools/District19/Q14/check.py) targets 308c627be6149702612258d82ec5e3fb83acad2b.

## Placement and evidence

A2, X [−769, −469), Z [−206, 94). The four distinct mapped corners average to X −700.4898429072097, Z −44.27176148844417. Add world XYZ (−700.4898429072097, 36.999008, −44.27176148844417) once in metres, yaw 0, identity scale. The facade bearing is baked. The single existing Q14 house is 274846255. Retain 79, its six solid groups, paint, yard, road surfaces and both carriageways.

[OSM 274846259](https://www.openstreetmap.org/way/274846259/history) identifies 81 east of 79. The 81A alias remains unresolved. Model16/Q14/evidence.md and trace.json document Yandex Mirrors on 8 July 2026, frames 96 and 98–100, and the 20 September 2024 Vantor WV03 plot interpretation with 5 m reported accuracy. The older 15 April 2021 WV02 capture corroborates the roof pattern. Keep the older garden interpretation provisional. No new imagery, survey or ownership determination. © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), database under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). Retain [terrain attribution](../../District15/Sources/Q14/TERRAIN_ATTRIBUTION.md).

I inspected front, detail, verge, side, west, overhead, rear and garden CPU previews from Model16/Q14. The pale fence ends before the entrance, the blue panel is closed, and the dormer rises above the main slope. The rear remains plain. The renders omit 79 and T14. The narrow road margin requires a joined view. No visible edits.

## Clearance in metres

Distances use the nearest projected triangle pair, including vertical edges. Positive gaps exclude XZ overlap. The pairs for T14's dated 3D studies are conservative distances to recorded per-part boxes. The 2024 study uses the traced polygons. The FBX transforms are untested.

| Opposing layer | Visual | Revised solid |
|---|---:|---:|
| Kirova asphalt | 0.670899 | 6.806716 |
| Shoulder | 0.020906 | 6.156723 |
| Sidewalk | 22.693152 | 28.827196 |
| 79 yard terrain | 2.931670 | 2.931499 |
| 79 property, all groups | 3.019142 | 3.019143 |
| 79 active solid groups | 5.857918 | 7.268116 |
| T14 W14, September 2014 | ≥35.488 | ≥35.487 |
| T14 F19, June 2019 | ≥23.545 | ≥24.856 |
| T14 Plan24, September 2024 | 2.205863 | 2.205774 |
| T14 Front26, July 2026 | ≥29.398 | ≥30.219 |

The closest edge is the weathering at (−704.204844490309, −26.66350610209163), 20.906 mm from the shoulder. The main east apron clears by 22.502 mm and the west strip by 841.324 mm. The 18 mm and 12 mm finishes are visual only. Keep the ground walk. These are digital margins. Do not trim, shift or claim survey accuracy.

Leave [T14](../../../Studies/T14/handoff.md) off. E24 represents foliage or shadow in plan. Never combine dates. A separate Front26 review would need its own parent shrub removal per [replacement rules](../../../Studies/T14/replacement.csv). Adding 81 requires none. Reserve the uncertain E01–E03 and C04 blue panel and canopy for reconciliation with a future eastern neighbor.

## Collider correction and replay

The original C01 triangle prism missed the dormer, west wing roof and projecting eaves. Both C03 sheds used level tops. The meter ray struck the wall behind the cabinet. The revised collision reuses authored roof shells, flashings, supporting gables, sloped shed tops and cabinet pieces. Ten unaffected nodes retain identical indexed triangle coordinates. The source visual stays at 81,804 triangles. Collision increases from 368 to 644 in one physics batch.

| Downward probe | Original solid below visible surface | Revised |
|---|---:|---:|
| Eave above door | 3.463293 m, struck step | 0 |
| Dormer | 2.212600 m | 0 |
| West roof | 1.018087 m | 0 |
| Front slope | 0.173823 m | 0.014186 m |
| Back slope | 0.146706 m | 0 |
| Second shed, low to high samples | −0.086681 to +0.395956 m | <0.001 mm absolute |
| Canopy control | 0 | 0 |

At origin XZ, cast from Y 71.999008 down 35 m. Both surfaces hit Y 43.10250344631884. The worst absolute difference on ten roof samples is 14.19 mm at a fine rib. A 30 mm diagnostic allowance applies only to those probes. The cabinet at eye height now hits at 4.746 m in both meshes, previously 5.000 m on collision. No claim of exact agreement for trim or every point.

The walk is flat at Y 36.999008 across the model bounds. Render ground is 36.999008163576946. House, shed, pier and canopy supports extend into grade. The closed door ray hits at 11.046 m visually and 11.050 m on the offline collider. Pad and threshold tops match at +63 and +146 mm. Both surfaces clear the approach prism 0.58 m wide by 9.68 m long between heights 0.23 and 1.72 m. The west ray clears. Pier distances match at 6.804 m. Fence and closed gate collider faces precede the tested visual faces by 18.8 and 29 mm. The controller still needs a physical route test.

Both TVD1 payloads have zero opposed or degenerate triangles. Minimum corner normal dot products exceed 0.9647. All 20 original 512² base and normal map pairs match source bytes and scalar settings. Keep opaque, single-sided materials, sRGB base and linear normals. Use geometry_only for the solid. Compare lit surfaces and culling in Unity.

## Further checks

Preserve eye (−708.5104751714642, 38.719008, −18.432642459931415), target (−703.30485524343, 39.789008, −37.179485425210984) and source vertical FOV 47°. Eye height is 1.72 m with no correction. The center ray reaches H03. The [inspection list](../../../Assets/StreamingAssets/Details/parcels.json) retains the six earlier views, including the June 2024 view of 57 at index 5, and places 81 at index 6. The desktop probe checks 26 inspections by ID. Verify one renderer, one 644-triangle collider, direct switching and reset, inactive-root mesh cooking, shoulder and cabinet contacts, gate, doorstep and both approaches in Editor and Windows Player. House, yard and vegetable garden remain separate open reviews.
