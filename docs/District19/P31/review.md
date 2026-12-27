# Q01 C3 | 31 Pushkina | 274846129

**September 2024 inspection available.** The [Editor checks](../Desktop.md) covered the shared mesh swap, roof and wall hits, release in gate and legacy modes, and reinspection. The gate ray hit the fitted solid during inspection and the original detail before and after.

Offline baseline 308c627be6149702612258d82ec5e3fb83acad2b. Keep the original scene available. Physical passage and owner review remain open. Do not combine dates or infer cadastral ownership.

## Exact replacement

Use [building.py](../../../tools/District19/P31/proxy/building.py) and [the verified intervals](../../../tools/District19/P31/proxy/building.json). The selector replays the pinned generator through the house loop with its original random sequence. It matches the ordered positions, winding and normals of all 1,836 triangles in q01_g3_ne_row.bytes, including eight neighboring IDs. On any pin, range or material mismatch stop before activation. All intervals use zero-based triangle numbers, stop exclusive. Never apply original intervals to a residual.

| Original buffer | Visual removed | Collision removed | Keep |
| --- | ---: | ---: | --- |
| Q01/q01_g3_ne_row | 172 | 88 | 1,664 visual, 704 solid and 3,292 vertices |
| Q01/q01_static_details | 112 | 112 | Both terminal posts and 11,846 visible triangles |
| One current vegetation buffer | 271 | 19 | Tree 252, hedges outside the six selected records and specialist edits |

Keep the building selector independent. Its 14 glass_s1 and 70 trim_window_white faces never entered the original collider. Feed the compact residual back through TavdaQuarterMesh.InstantiatePart with colliders enabled and the original module origin [-1140.698,35.999,-264.558]. Never delete the entire row. A complete lot additionally needs [yard.py](../../../tools/District19/P31/yard.py) and its [material ranges](../../../tools/District19/P31/yard.json). Merge any other selectors on pinned originals before compaction. Rebuild each affected collider from the same residual. Across the three active buffers this removes 555 rendered and 219 collision triangles. Leave the continuous walk, ground, road, shoulders, neighboring buildings and all other elements intact.

- Way 93323567 spans beyond the lot. Remove only fence_grey [600,618), fence_steel [1032,1056) and metal_fence_dark [5476,5546). Preserve dark posts east [5466,5476) and west [5546,5556). Keep fence_steel [1056,1062).
- Resolve plant lines 250, 303, 314, 316, 378 and 379 by exact source row and world triangle hash. Only the trunk is solid. Use q01_vegetation.bytes with studies off, plants-gate.bytes at enabled frame 2, plants-strip.bytes for other enabled frames. Match the active source even when switching directly between modes. Keep the vegetation toggle and specialist children functional. The three variants are alternatives.
- While active, replace each original renderer and collider together. Attach the visual TVD1 at [-1138,36,-288.63] m once, yaw 0, +X east, +Y up, +Z south. Use its separate solid TVD1 for collision. Retain CPU geometry through Player cooking. The [inspection loader](../../../Assets/Scripts/Tavda/TavdaParcels.cs) handles P31-274846129 as a Q01 module swap. On exit disable both new meshes and all residuals, then restore visibility and collision for the destination frame.

## West joint

The [original survey](../../../tools/District19/P31/courtyard/contacts.json) flags an overlap at [-1144.2922574527674,36.18481285870075,-283.56823033332824]. Model16 F01 collision [760,772) and the west post overlap by 0.00048902668 m² in plan over 1.35 m of height. The proxy is open underneath. These are prism envelopes. Deleting that post breaks the adjoining steel span by 43.23 mm to the next collider. The [local fit](../../../tools/District19/P31/fit.py) trims 7.756 mm from the west face of P31's upright and 17.256 mm from its cap. Both independent uprights remain. Only eight unique rendered and four collision positions change, with every height, other node, pose, UV and material preserved. The nominal closest clearance is 0.400 mm. This fits the generated join only. Do not infer survey precision or PhysX clearance. The thin Y04 surface still meets the foot.

The east post clears P31 by 1.680 m and P31A by 26.5 mm visually. Preserve the pale strip. P31A owns tree 252 whose foliage projects onto Y04 with at least 3.463 m of vertical separation. The original combined hull clears P31A by 0.908 m, P33 by 23.350 m, Q01 by 7.718 m and Q01P by 19.751 m. These four proposal masks share zero selected faces with P31. No east fence extension or shared utility removal.

## What the offline checks establish

Both GLBs passed tools/District15/geometry.py, including TVD1 serialization with output redirected to memory. The 78,494 visible and 1,916 collision triangles have no opposed or degenerate faces. Eleven structural node sums have positive signed volumes in each mesh. This does not certify every individual shell. The 26 original sRGB base maps and 26 linear normals match their embedded bytes. Use neutral tint, scalar roughness and metallic, opaque glazing and two-sided folded foliage only. Verify URP shading in the Player.

At 61,230 distinct serialized XZ positions the largest terrain-to-district-walk difference was 0.00000414 m. Yard overlays sit about 15 mm above the walk. Projected visual clearance is at least 0.832 m to roads and paths and 0.182 m to shoulders. Collision clears both by more than 4.45 m. Retain the measured front pose. Its eye height is 1.7199515593964207 m. For exactly 1.72 m use [-1139.9441,37.49404844060358,-271.8907] with the placement target. Keep the separate 1200 × 675 close comparison and its original 52.91519898948601° vertical field of view. The machine findings preserve both poses.

Original previews show the change from a hipped proxy to a steep gable with a covered passage, paired green gate, east wing and two pale covers. The west split window is visible, the rear doors and steps are modeled conjectures. Legacy imagery is observation only. Model16/P31/evidence.md links September 2014 oblique street views, an obstructed June 2019 view, April 2021 spring imagery and the conditional 20 September 2024 overhead reference. Ground registration can differ by several metres. Front openings, actual gate operation, rear service structures, garden use, crop rows, shrubs and northeast boundary remain unverified. Keep house, yard and garden reviews independent.

Derived geodata © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). Retain [terrain attribution](../../Q01/TERRAIN_ATTRIBUTION.md). No third-party imagery included. HQ owns Atlas, Unity, builds and publishing.
