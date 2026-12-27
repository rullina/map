# 8 Srednyaya Street · Q34-336079959

**September 2014 inspection available.** The [Editor checks](../Desktop.md) covered roof and wall hits, the 348-triangle collider and final reset. Base `308c627be6149702612258d82ec5e3fb83acad2b`, 27 December 2026. Keep the closed gates, road, shoulder and existing district walk. The only Q34 module is ground. No house ID, replacement part or overlapping registered study needs suppression. Place both exports once at XYZ **[−363.86025, 26.0852, −347.55325] m**, yaw 0, unit scale. X east, Y up, Z south. The ground and walk already have independent origins.

[Findings and full-precision probes](findings.json) · [Offline check](../../../tools/District19/Q34/check.py) · [Walk and clearance](../../../tools/District19/Q34/ground.py)

## What changed

- The upper wire ended 87.328 mm from the nearest pole geometry. The generator used the 185 mm house spacing at both ends, while the insulators are 626 mm apart. Raise only the upper wire by 441 mm at the pole, tapering to zero at the house. Both wires intersect the hardware in the revised mesh. The attachment is a provisional interpretation. The lower wire and 45 other visual nodes retain identical triangle positions.
- At local u = 2.665 m, one picket collider joint retained four opposing internal triangles because two corner heights differed by 1.49 × 10⁻⁸ m. Match repeated corners only in `COL Pickets` before the existing cap removal. Exterior displacement is at most 1.49 × 10⁻⁸ m. Front hits at u = 2.664, 2.665 and 2.666 m stayed at 0.1840003 m. All 14 other collision nodes retain their positions. No runtime failure was assumed.

The district importer baked 46 visual nodes into 139,272 triangles and 26 batches. Collision uses 15 nodes, 348 triangles and one geometry-only batch. Both passed TVD1 payload checks, finite bounds, index coverage, balanced edges within each node and positive signed node volumes. Minimum face-to-vertex normal cosine exceeded 0.9999999. These separate shells have intentional contacts, including roofing under flashings. No watertight union is claimed. All 52 baked PNGs matched the original color and normal files. UV areas after V conversion were positive. All materials use opaque single-sided surfaces, white tint and original scalar roughness and metallic values. Keep albedo sRGB and normals linear. Test the linear URP result in Unity.

## Access on the actual slope

The visual apron clears the carriageway by 0.8474 m and shoulder by 0.1974 m. Stored wood is the nearest solid at 1.3680 m and 0.7180 m. The isolated parcel verifier found zero road or path overlap. The maximum walk-to-render difference at checked vertices is below 0.001 mm. These numbers describe the digital surfaces. Footings extend up to 1.169 m below the walk and the apron spans −31 to approximately +16 mm around grade by design. Keep the model height.

| Opening | Fixed width | Header clearance at probe | Smallest leaf gap above walk, visible / solid | Route margin, solid / visible |
| --- | ---: | ---: | ---: | ---: |
| Wicket | 0.967 m | 2.073 m | 53.4 / 55.7 mm | 0.152 / 0.153 m |
| Drive | 3.169 m | 2.265 m | 40.9 / 39.2 mm | 0.977 / 0.980 m |

Both closed routes are blocked. The table gives conservative lateral margins with only the respective leaves removed for diagnosis. A 1.80 m tall, 0.32 m radius upright cylinder follows the welded mesh from the gravel midpoint to v = 11.95 m. The visual check excludes soil, apron and soft planting. Wicket u shifts from 6.682 to 6.420 m over v = 1 to 2.5 m to clear the supports. The drive holds u = 8.6 m. The gates are static. No simulated opening, vehicle fit or physical traversal is certified.

Local u runs north along the frontage, v west from the front wall, h up from the property datum. In metres, the provisional back logs span v = 11.415–11.950. The rear extension spans u = −5.028…5.028 and v = 11.498–14.930 including eaves. Its coarse solid ends at v = 14.570 and u = ±4.840. The visible south privacy run stops at u = −10.608, 0.068 m beyond its solid. The front paling and returns span u = −5.548…5.477. The service wire has 3.355 m minimum sampled vertex clearance. The drop and spare sheets are visual only. These edges establish no property line.

## Runtime probes

Use the exact segment endpoints and hits in `probes`. Cast from start toward end, with length equal to their separation. Each paired exterior ray hit the intended part in both meshes. Distances below are metres from the recorded start.

| Surface | Visible | Solid |
| --- | ---: | ---: |
| Front log | 3.7206 | 3.8550 |
| Rear | 1.5200 | 1.4300 |
| South privacy fence | 0.8333 | 0.6840 |
| Wicket | 3.7010 | 3.6750 |
| Wicket header | 0.6010 | 0.6010 |
| Each drive leaf | 3.7105 | 3.7000 |
| Utility pole | 1.1559 | 1.1663 |

The fence ray meets the coarse solid 149 mm before the visible board. The front ray travels 134 mm farther to the collision shell. Check both at close range. The walk test has no evidence of a blocked aperture with leaves removed.

Preserve the front eye [−343.32281899855207, 28.087400180498847, −340.9594022719458] and target [−356.8716202572727, 28.5652, −345.3094464615708]. Its height is 1.720000048 m above the float32 walk. District16's JSON calculation gives 1.719999742 m. No correction needed. The [inspection list](../../../Assets/StreamingAssets/Details/parcels.json) uses 44.09589492712077° vertically at 1600 × 900. The 46° fallback from the original handoff does not apply. For matched Blender framing use 46.051° at 1152 × 680. North and south also agree with 1.72 m within 0.001 mm. Street and detail are elevated references. Separate pedestrian replays would lower them by 0.425789 and 0.042631 m. Keep rear and overhead elevated. `ground.cameras` records mathematical ground alternatives only.

## Evidence and limits

Reviewed all seven original Blender views. The six blue bays include two infills. North shows a closed wicket, paired gates, timber pole and canopy. South shows the short privacy run. The elevated rear and overhead show a plain provisional extension. Blender previews omit the surrounding district. Review house, yard and garden separately. The [September 2014 street reference](https://www.google.com/maps/@?api=1&map_action=pano&pano=NU1xmiWn6fcnNZGJ_dyBiA&heading=285&pitch=-3&fov=90) and 20 September 2024 WV03 picks in the original survey remain separate. The latter have several metres of registration uncertainty. Rear openings, fence continuation, ownership, utility terminations, planted areas and seasonal wood require confirmation. No garden shapes, vehicles or neighboring trees were inferred from the later image.

Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/), [way 336079959](https://www.openstreetmap.org/way/336079959). Retain [terrain attribution](../../District15/Sources/Q34/TERRAIN_ATTRIBUTION.md). Street and satellite references are viewing evidence only. All texture pairs are original synthetic studies.

HQ should test one activation, both approaches, independent wall and gate hits, return to the prior selection and reactivation in Editor and Win64 Player. Confirm material response, silhouette, culling, collision cooking and physical control. Owner review remains open. Recommended effort is Astra High.
