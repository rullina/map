# Integration and final checks · 26 December 2026

**Local Q02 Kirova strip only. District assembly blocked.** Review against d67e0dc and the Q01 lead’s final checklist from 5fe256f. No publication, remote claim, global Atlas change or shared code edit. Local cells/Q02/status.json carries zero complete sectors.

## Edges

Read [seams](seams.csv), [profiles](border_heights.csv), [Copernicus](copernicus_edges.csv) and [measured fragments](continuations.csv). The latter reports clipped coordinates in source direction. From/to node IDs anchor the source subline. Outer arms are truncated reference lengths. Only Q02 rows enter integration. Endpoint rings of adjacent cells touch at the common edge. All dimensions in meters.

| Handoff | Result |
|---|---|
| Q08 and Q01 | From Rabochaya north, Q08 takes 11.388 m to X −1369, Q01 takes 36.913 m to Z −206. No direct Q02/Q08 edge. Do not add 274846171 even though it overlaps by 0.456 m². |
| Q01 south | Native preview compared at 361 union knots, max 0.0048 mm. Copernicus diagnostic fails at 1636.260 mm over 331 knots. Neither profile proves survey control. Narodnaya exit matches. Way 245779802 raw X −1333.6639014 vs cache −1333.6616, Z −206, Y 35.010471 vs 35.0104, width 7.5, outbound 286.80836° vs 106.81°. X difference −2.3014 mm exceeds 1 mm. No fitting. |
| Q09 west | South axis needs 21.988 m and walk 16.807 m west of the tile. Rabochaya connector spans Q09 and Q08. No neighbor profile or assembled traversal available. |
| Q03 west | 353 combined knots, maximum 0.00005 mm in native preview. Five exits agree within 1 mm and 0.1°. Q02 east links from Zavodskaya are 3.930 m north, 15.640 m south and 9.550 m footway. Zavodskaya reaches X −1069 at Z −140.9465553, width 5.8 estimated. Q03 starts there. Owner extension supersedes the previous deferral. Uritskogo 46033689 at Z +29.7402319 connects to Zavodskaya node 586497391 with 6 m gravel and 0.65 m soft shoulders. See the extension record below. |
| Q02 south | Terrain profile only. No continuity claim for the remaining tile, approaches, utilities or lots. |

## Final replay

The lead's REGRESSIONS.md was consulted at final review. Results apply to the private Kirova preview only. Two cache builds in separate directories matched byte for byte. Visible mesh triangle counts 60,148 clipped after the Uritskogo extension and 74,178 private. Q02 standalone OBJ assembly passed. 59 existing tests passed across draft terrain, border, attribution, local live feed and desktop progress import. The live test uses a disposable local Git remote. Baseline tools/verify.py passed. See the two unresolved shared checks below.

| Existing ID | Result |
|---|---|
| MAP-01 | PASS for isolated Kirova. Pinned editor, Play, two successful Win64 builds, fresh final Player in both modes. Final compiler, console and build reported zero errors and warnings. Initial editor import created URP global settings in private clone. Player D3D12 logged info queue query failure 0x80004002. Rendering continued. 45 full / 44 tile materials checked, no unsupported or transparent queue detected. |
| MAP-02 | PASS for the analogous tile check. One hierarchy, five modules per mode. No legacy backdrop. Q01 school variant N/A. |
| MAP-03 | BLOCKED for manual keyboard and mouse. Map reflection, both signed strafe vectors and north-up view 11 checked in editor and Player. Physical input and manual approval pending. |
| MAP-04 | PASS for selected lines including footway and junctions. 1109.599 m clipped after the Uritskogo extension and 1207.155 m review. Raw uncovered length below 0.000001 m after float32 conversion. |
| MAP-05 / MAP-10 | N/A. School door and vehicles belong to Q01, neither added here. |
| MAP-06 | PASS for sampled Kirova routes. Final Editor and full Player 4,232 rays each. Clipped Player 3,884. No blocked capsule probes. Each passed 20 CharacterController legs, both ways on axes, junctions, walk and two lateral edges. Maximum change in one 0.25 m interval 15.34 mm on the sloping surface. No Q01–Q02 joint traversal. |
| MAP-07 | School lettering N/A. Priority diamonds oriented against eastbound travel. No textual sign claims. |
| MAP-08 / MAP-09 | PASS for 18 owned and 24 standalone IDs, exterior normals, roof projected areas, decorative switches, vegetation and opaque shells. No car, speculative shed or excavated defect. |
| MAP-11 | PASS for automatic eye-level poses, replicated grade sections and native collider traversal. R toggle, 50 m readout and mouse remain pending manual use. |

## New defects and retests

| ID | Reproduction and cause | Repair and evidence |
|---|---|---|
| K02-01 | Initial view 1 showed the median on the right. Custom camera lacked the renderer feature marker. | Use the existing map view component with controller disabled, invert strafe and horizontal yaw. Views 1/2/4/5 now show the median left and 11 east right. Scripted retest PASS. |
| K02-02 | Initial triangle uniqueness test found 294 clipped and 320 private coincidences at consecutive curb beam caps. | Omit internal caps and taper the ends into ground. Both exports now have zero duplicate triangles. PASS. |
| K02-03 | Raw review axis subtraction at the southern Zavodskaya node found a 0.824 mm gap on the approach. Separate flat buffers left a wedge. | Union round ends before material partition. Residual along all review lines under one micrometer. Welded floor union exact in both modes. PASS. |
| K02-04 | Reproduce with python tools/verify.py in the patched clone. Q01/validate.py lines 34 and 131 count every .bytes file and expect 12, now 17. | FAIL after repeatable generation. Q01 baseline passes in the clean control copy. Integrator should scope both checks to q01_*.bytes and verify other manifests separately. Shared files unchanged. |
| K02-05 | Reproduce with python tools/assemble.py Q01 Q02 --out ../new-pair. Rounded Q01 vs raw OSM causes unmatched exit 245779802. | BLOCKED. Independent comparison in edges.py confirms the raw residual. Agree one source precision and regenerate adjoining geometry. Do not loosen tolerance. |

RTX 3060 desktop only. Captures are 1600 × 900 offscreen renders. Matching poses do not imply pixel identity. No FPS, frame pacing, collision budgets, multi-tile runtime, physical controls or owner acceptance measured. The camera inspection path does not block passage through objects.

**Next task · Astra High.** Coordinate Q01 source precision and per-cell validation. Rebuild shared profiles and road polygons, check both directions with a capsule in the integrated scene and recheck keyboard and mouse in Player. Obtain independent elevations on S2 station 68–81 and the corresponding north grade before approving geometry. Keep unsurveyed sectors open.

## Uritskogo scope extension · 26 December 2026

Owner assigned the missing Q02/E leg after 89c5401. The earlier Kirova Player results above predate this extension. The original strip omitted 46033689. The tavda-map preflight reproduced the unpaired Q03/W exit. Build the original node-to-node tangent first, then clip the road and shoulder polygons at the tile edge. The 48.58908 m road ends at the actual shared Zavodskaya node. No additional Zavodskaya arm or unrelated blocks. The single native collider already spans this footprint, so the ground material partition changed while the welded floor stayed identical.

Two bakes matched. Serialized gravel along X −1069 spans Z 26.5965271 to 32.8839417. Paired shoulder limits 25.9153900 and 33.5650787. Oblique widths exceed transverse widths. Boundary profile unchanged. All five exits now pass the installed check_handoffs.py against Q03 aad0638 across 353 knots, maximum 0.00005 mm. No full tile clearance. The Q01 integrator owns northern precision and shared checks. Suggested shared test for the lead only — require actual material sections and physical travel in addition to CSV completeness. When checking an angled crossing, clip expected buffers to the tile too. An initial test counted 1.40944 m² beyond the tile. Corrected test passes.

## Actual edge audit after the extension

K02-06. On 8f7dc53 both CSV checks passed, but tools/Q02/compare_edge.py against Q03 edge_materials.csv found 3.556 m of mismatched surface near 95543832. The 55 m study limit cut the oblique shoulder. Buffer the original segment through node 586497403 before clipping integration geometry. Repeated bakes match. Across 89 combined section knots the sum of differing material lengths fell below 0.046 mm and maximum midpoint height error below 0.0003 mm. Recheck with the same command and Q03 CSV path as its argument. This tests the ground layer only. The latest lead Q01/S handoff also passes at 361 knots, maximum 0.0048 mm. K02-05 above refers to the unchanged base checkout.
