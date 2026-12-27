# 65 Kirova • Q03 A1 • 274846224

27 December 2026 · District 19 · baseline 308c627be6149702612258d82ec5e3fb83acad2b · September 2024 study

**Grouped inspection available.** The [Editor checks](../Desktop.md) confirmed that selecting 63, 65 or 67 loads all three September 2024 lots together, with a separate camera for each. Comparing the previous neighborhood releases the group. Six gate probes also passed.

Keep K65 inactive beside the old Paired 63. Its garden division crosses the proposed west boards and narrow shed. Both borders clear the pinned Model16 neighbors. Check the joined fence and shed visually. No neighbor edits, property moves or visual changes.

## 65 Kirova within the group

Resolve `TavdaNeighborhood.Sites[274846224]` in Q03 studied. Disable the entire `Q03/Q03-274846224` resource instance, both reference2024 and garden2024 with 44 BoxColliders. The isolated baseline comparison kept 35 other sites unchanged. The group replaces 63 and 67 as well, retaining the other 33. Attach the visual and the revised collision-only mesh once under the studied state. Roll back by disabling the new pair and restoring that instance before showing the previous state. The [inspection loader](../../../Assets/Scripts/Tavda/TavdaParcels.cs) resolves this site by Q03 cell and ID. Test direct switching and rollback for the whole group.

The previous house and estimate modules have 16 and 122 triangles touching the conservative K65 plan hull. Keep them exclusive to the previous state. Preserve filtered Paired/Q03 houses and estimates, shared q03_details, the active median replacement, ground and walk. All four tested non-ground retained or replacement modules have zero footprint hits. Keep the existing estimates/median switch.

Use metres, +X east, +Y up, +Z south. Add [−997.8025649175295, 36.99900816357671, −127.57238176992325] once at unit scale and yaw 0. The old 162.55° prefab yaw applies only to the old instance. The OSM ownership point differs by under 0.4 mm in plan. The new geometry stays at least 36.206 m within Q03.

## Gate and access

The fixed posts in Blender object `31 Posts` lacked matching solids. All three centre rays reached the bay back through visible timber. The isolated revision adds the three unbevelled post bodies from that object, 36 triangles in one mesh. All original 21 collision nodes retain identical triangle coordinates. The three panel probes still hit their own doors. Post probes now hit within a micrometre of the visible faces. Both sides of all six post edges were tested at 1 mm. Seven fence rays and a main-wall ray also hit.

The three doors are closed. No through route is available. With only their collision panels excluded for diagnosis, the two spans between fixed posts measure 3.563 m and 1.479 m. The driveway paint measures 6.699 m across at local v −15 and 4.992 m at v −9.44. The visible strip is not a vehicle clearance test. In the findings, u runs along the frontage 17.45° south of east, v toward the rear. Distances are model dimensions.

## Borders and utilities

| Neighbor | Paired baseline | Pinned Model16 candidate |
|---|---|---|
| 63 · 274846219 | 0.113727 m² shed and 0.010600 m² board overlap with garden division boxes | 0.017695 m visual gap to F3 caps, 0.096029 m solid gap to F4 |
| 67 · 274846228 | 1.491703 m solid gap. Weeds flag the blue return in plan | 0.166570 m visual gap to grass, 1.489416 m solid gap to garage jamb |

The checks use conservative plan hulls per node, baked FBX vertices and the Paired local box records transformed to world space. The two western box intersections also overlap vertically. Visual flags alone do not establish 3D penetration. Keep the western division with 63 and the blue return with 65. Internal fence solid gaps range from 3.6 mm at the drive corner to 201 mm between the drive cheek and jamb. The north/east gap is 22.7 mm. Leave uncertain ends intact.

The two Paired 63 pole boxes clear K65 solids by 40.557 and 13.738 m. The concrete pole at 67 clears by 20.988 m. Shared q3_pole geometry clears by 19.885 m visually and 29.064 m against solids. No pole or wire is assigned to 65. The Model16 neighbors omit estimated utilities. Preserve unrelated utilities and review continuity across the group.

## Import and ground

The District15 importer baked 90,064 visual and 804 solid triangles without rejected faces or opposing normals. Minimum signed corner cosine exceeds 0.831. All 38 source maps match the baked files. Keep 19 original surface sets, sRGB base, linear normal, identity tint, scalar metallic and roughness. Mark only 65 Needle, 65 Shoot and 65 Tuft as two-sided leaf masks at cutoff 0.5. Use building mode with these flags and collision mode for the material-free solid.

At 709 samples, q03_ground and the district walk agree within 0.000000505 m. The front eye is 1.720000163576941 m above walk. Keep it unchanged. Match the Blender front preview at 960 × 588 and vertical FOV 61.207303090657035°. Check final horizontal reflection in Unity. The deepest solid point is 0.611271 m below grade under the narrow west shed. Review its slope contact in scene. Do not raise the lot. Visual drapes follow grade at +4 mm.

For Kirova W, way 132733471, width 7.5 m, both the half-width and mesh tests clear. Nearest road surface is 0.610558 m from visuals and 7.417643 m from solids. Only paint reaches the shoulder, chiefly 0.073375 m² of approach. Solid shoulder clearance is 6.767642 m. Check the painted junction and distant flicker.

## Evidence and limits

Inspected ten existing K65 Blender views. The matched before/front pair shows the approach redirected from palings to the decorated doors. West and gate show the fixed divider. East shows the blue return. Window, side, rear, overhead and yard show screening, plain hidden walls, repetitive ground and abrupt plot edges. Isolated previews omit neighbors. The earlier comparison is a separate study, not a Unity capture.

[District observations](../../District15/Q03/OBSERVATIONS.md) and [Q03 sources](../../Q03/SOURCES.md) document June 2019 street evidence and September 2024 overhead evidence. Model16/K65/evidence.md records undated supplementary imagery and registration uncertainty. No new imagery. © OpenStreetMap contributors, ODbL 1.0. [Terrain attribution](../../Q01/TERRAIN_ATTRIBUTION.md). House, yard and garden remain separate open reviews. Hidden openings, exact boundaries, vegetation identity and cultivation remain uncertain.

[Findings and SHA-256 pins](findings.json) · [Replay](../../../tools/District19/K65/check.py). Pass Base, Model16, the K65 asset overlay and an empty scratch path as four arguments with Python -B and one numerical thread. Compare the resulting checks.json byte for byte with findings.json. This tests static geometry. Player and traversal checks remain separate. Only the owner can accept the appearance.
