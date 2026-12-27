# 67 Kirova · Q03 B1 · 274846228

**Grouped inspection available.** The [Editor checks](../Desktop.md) confirmed that selecting 63, 65 or 67 loads all three September 2024 lots together, with a separate camera for each. Comparing the previous neighborhood releases the group.

Offline baseline 308c627be6149702612258d82ec5e3fb83acad2b. Reuse the pinned Model16/K67 assets unmodified. Physical access and owner review remain open.

## 67 Kirova within the group

1. Load the Q03 studied state. Resolve TavdaNeighborhood.Sites[274846228]. K67 identifies a pack in Q03. The [inspection loader](../../../Assets/Scripts/Tavda/TavdaParcels.cs) uses neighborhood sites for Q03 and retains the separate Q02 path for 57.
2. Bake K67-274846228.glb as building and K67-274846228-solid.glb as collision. Parent the inactive lot beside the old root under Q03 studied. Use the placement world origin once, metres, unit scale and zero yaw. The older 161.4° belongs only to the paired prefab. Use September frame 0 and the recorded 53.6893° vertical FOV. No camera translation needed. Keep the target. Match the 1024 × 640 reference before wider desktop comparisons.
3. Disable Q03/Q03 studied/Q03-274846228 as a whole alongside the original 63 and 65 roots. Enable both new layers together and sync physics. The visual mesh has no collision. Preserve CPU data on the collision mesh through cooking. On leaving the group, remove both new layers for each site and restore all three old roots. Clear selection before J switches to Q03 previous and before TavdaNeighborhood.Check. Verify neighborhood and study settings after each transition. Do not overlay the old proxy state.
4. Test direct switches, date changes, B/V/J, rollback and rebuild in Editor and Player. Confirm the prior and new sites never collide together. Probe both closed garage leaves, door, treads, trunk, three fence runs and frame. A down ray hits the frame cap below the visual roof. Check physical controller access and the near fence view. Check 65 in the same edition as 67. Preserve 296, 69 and median visibility and collision throughout.

## What changes

| Old subtree | Renderers | Boxes | Scope |
| --- | ---: | ---: | --- |
| reference2024 | 103 | 20 | House, wing, entrance, treads, garage, pickets and returns, antenna, concrete pole, fruit crown, east shrub, weeds and tall grass |
| garden2024 | 22 | 21 | Grit wear 0, Loam northern plot, two estimated boundary runs, auxiliary structure and crowns 0/1 |

The old and new collider hulls touch in plan for only 13 of 20 reference boxes and none of the 21 garden boxes. Spatial filtering would leave 28 stale boxes. Use the root ID. Keep the ground, paint and district walk. The new verge overlays only the local obsolete drive, faces 64–74 and 79 in paint_q3_drive (zero based). Across the 16.76280266905087 m² strip, projected shell residual and shoulder overlap are each below 0.000001 m². The same holds for upper faces alone (4.36e−7 and 6.55e−8 m²). No terrain cuts. Grade patches sit about 5 mm above grade and wear 8 mm. The nearest solid clears shoulder by 6.581 m and asphalt by 7.231 m.

The previous state contributes 138 triangles touching the visual node hulls. Material-local start/count pairs are wall_plaster_blue 82/12 and roof_green 33/4 in q03_houses, door_dark 74/2, trim_window_white 2100/48, glass_s1 1050/24, q3_post 1480/40 and q3_wood 176/8 in q03_estimates. These describe conflicts, not a deletion list. Keep the previous state intact for rollback. The paired retained caches, shared q03_details and Details/median.bytes have no such contact. Keep the retained estimates parent, its district patch with collider and Q03-KM01 through KM10. Preserve the intervening 274846296 and 69 (274846233). The 65 rearward sheet clears individual K67 grass triangles by only 19.8 mm despite overlapping hulls. Check this in the joined view.

## Evidence and limits

Model16/K67/evidence.md distinguishes September 20, 2024 overhead imagery from June 2019 frontage observations. The latter do not establish 2024 fittings. The alternate overhead date and independence are unknown. OSM way 274846228, © OpenStreetMap contributors, ODbL 1.0. Retain docs/Q01/TERRAIN_ATTRIBUTION.md. No third-party imagery supplied. Original procedural maps use sRGB albedo and linear normals.

Inspected the supplied Blender before/front, garage, rear, overhead and separate CPU culling previews. The driveway reaches the garage and the tree partly covers the second window. Rear openings, east face, planting, soil boundaries and roof chronology remain uncertain. Keep the sharp patch edges, roof aliasing and possible coplanar garage/eave trim flicker open for URP checks. No confirmed visual fault warranted moving or rebuilding this asset. The garage doors and porch stay closed. No playable interior, climbable roof, far LOD or separate vegetation toggle in this export. House, yard and vegetable garden need separate owner review.

Run tools/District19/K67/check.py with Python -B, one numerical thread and arguments Base, Model16, Tavda-Q03-draft and a writable scratch folder. It compares findings.json against the pinned inputs and temporary TVD1 imports. The checks use projected hulls conservatively and individual grass triangles at the closest return. Historical source geometry supplements the prefab and is not a Unity result. Astra High is recommended for joined visual review.
