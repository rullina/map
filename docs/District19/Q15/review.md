# 63 Kalinina Street · Q15-273447653

**Undated inspection available.** The [Editor checks](../Desktop.md) covered roof and wall hits, the 864-triangle collider and final reset. Offline baseline `308c627be6149702612258d82ec5e3fb83acad2b`. Retain the Model16 source and both exports. Keep `epoch = "unknown"`, `replace = []`, and the original pose. Physical traversal and owner review remain open.

## Import once

The [Q15 entry](../../../tools/District19/Q15/sources.json) is included in the [joined sources](../../District16/sources.json). Preserve the original six entries in order, including House57 at index 5. The desktop probe now checks 26 inspections and identifies House57 by ID.

Use the existing parcel path with the Model16 parent directory. Place both meshes at **[-642.715556, 29.922091, -390.54217] m**, yaw 0°, scale 1. X east, Y up, Z south. Never add the Q15 ground origin [-619, 24, -356] again. Q15 B2 lies inside X [-769, -469), Z [-506, -206). The override contains only ground and no house IDs. No matching feature in baseline StreamingAssets JSON. At the baseline, bounds cleared the 49 detail objects and six optional parcels. Projected visual and solid hulls clear other mapped buildings by at least 3.80 m. Repeat duplicate checks whenever the roster changes.

Both GLBs passed the actual District16 parcel builder and District15 TVD1 bake in memory. Visual 213,185 vertices / 92,594 triangles / 24 materials. Collision 1,705 / 864 / one geometry-only batch. No rejected faces, opposed corners or collapsed UVs. Minimum signed normal dots 0.99999823 and 0.99999997. Positive signed volumes per opaque primitive. All 48 decoded maps match the original procedural PNGs. Roughness, metallic values and white tint passed. Only `63 | needles` needs double-sided leaf shading with cutoff 0.42. The linear project loader requests sRGB albedo and linear normals. Verify derivative-based relief, color and mask edges in daylight and oblique light in Player.

## Replay

[Findings](findings.json) include hashes, unrounded world coordinates, ray origins, unit directions, limits and nearest front-face hits. Retain the 1120 × 690 Blender framing, vertical FOV 48.53017689535997°, and district reflection. Eye **[-656.264617, 32.952381, -375.901833]** looks toward **[-642.894594, 32.592091, -385.900602]**. Yaw 126.790970°, pitch 1.236270° down. Welded walk Y 31.23238067605189 gives 1.7200003239481134 m. All four street eyes are within 0.000001 m of 1.72. No correction. Center ray meets the front sash.

| Probe | World origin XYZ (m) | Direction | Visual hit (m) | Collider hit (m) |
|---|---|---|---:|---:|
| Roof | −643.002366, 37.922091, −390.630147 | down | 2.956072 | 3.068166 |
| Brick wall | −647.942325, 31.722091, −385.608015 | inward | 1.380000 | 1.380000 |
| Closed double gate | −640.427952, 31.432091, −382.518551 | inward | 2.247000 | 2.203000 |
| Closed wicket | −642.129692, 31.402091, −383.040546 | inward | 2.247000 | 2.203000 |

Inward ≈ [0.293255754, 0, −0.956034028]. The simplified roof is 112 mm below the visible tile here. Gate and wicket colliders start 44 mm before the panels. Each ray clears when its own leaf collider is excluded in memory. Keep both closed. The wall probe avoids the sash. Verify the active 864-triangle collider after switching directly from another parcel, then switch away and confirm no Q15 hits or renderers remain. Reopen and repeat in Editor and Win64.

## Approach and ground

- Both hulls clear road and path triangles by 0.150699 m visual and 0.768530 m solid. Buffered source axes also clear. Solid geometry clears the shoulder by 0.118530 m. Visual shoulder projections include the apron (1.188 m²), overhead lamp (0.087 m²) and grass (0.265 m²). Preserve these contacts.
- Follow the 9.75 m line in `approach.ends_xyz` from gravel to just before the threshold. The 0.32 m radius plus 0.03 m skin fits on one 2.823° walk triangle. Minimum centerline distance to solids 0.520 m. Road, shoulder and apron cover the entire strip. The apron overlaps the shoulder by 0.230 m along the line and ends 0.397 m short of the lane. Test a 1.8 m controller both ways and confirm the closed leaves stop further travel.
- Triangle overlays put the apron top 33.0–38.5 mm above the walk and its underside 46.5–52.0 mm below. Keep it visual only. The solid sill rises 0.156–0.233 m above walk, 6 mm below its visible top. The visible concrete base has only 0.4 mm burial at its shallowest point. Recheck after any terrain revision.
- All 368 base vertices of 46 fence posts lie 166–174 mm below walk. Sampled foundation, lean-to, wing, cover and stem bottoms penetrate terrain. The collider base checks cover masonry, wing, timber, mesh, threshold, trunks, poles and cover. No export fault established.

## Evidence and limits

Reviewed the six Model16 Blender previews. Front and detail show recessed windows, dish, meter, closed red leaves and a continuous approach. The west view shows paired windows, diamond brickwork and gutter. East separates pole and conifer but crops the crown. Rear and plan show the lean-to, plank enclosure and provisional cover. These isolated views omit neighboring structures.

Model16/Q15/evidence.md records [OSM way 273447653](https://www.openstreetmap.org/way/273447653/history), six undated street views and the 2024-09-20 Esri WV03 roof and junction check. The latter cannot date the facade. Four control residuals span 6.86–9.57 m and the withheld junction differs by 3.40 m. Preserve the mapped origin. House dimensions and hidden east and rear surfaces remain estimates. Yard boundaries, trees and utility runs remain provisional. Bare soil and the segmented cover do not establish cultivation. Keep house, yard and garden reviews separate.

© [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). Preserve the Q15 source data and Terrain Tiles attribution in Q15/pass2/TERRAIN_ATTRIBUTION.md. No third-party images included.
