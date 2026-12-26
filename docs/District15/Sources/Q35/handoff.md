# Q35 · Integration handoff

**Use the root pair for isolated review.** Astra High. District 8c99b0e6cc8c983e0667c72e6f687e17587fa1df, district/school, clean at intake. The worker directory is outside Git. No shared changes or publication.

- Load q35_override.json with q35_ground.bytes, Q01M v1. The OBJ name is a manifest convention. Binary and walk positions are local Unity XYZ. Add origin_world [−319,24,−656] once. No reflection. +X east, +Z south, H = 44 + Y. Bounds from map/cells.csv are X [−469,−169), Z [−806,−506). North and west own seams.
- The static surface covers 90,000 m² with 3,154 upward triangles and 1,667 welded walk vertices. Exact triangle equality between render and walk meshes. Use one ground collider. No building claims, vegetation, other objects, Unity metadata or imported scene. Keep [credits](evidence.md) and [terrain notices](TERRAIN_ATTRIBUTION.md).
- Ground SHA-256 6a5bc707ef0fae2666de107012799b28474287fb550e9b203d2e1036e9cdeb9b. See [pins](pins.json) for district, source and neighbor revisions and [repeat hashes](repeat.sha256) for outputs.

## Way 132401373

[OSM v6](https://www.openstreetmap.org/way/132401373/history) uses the same 12 ordered nodes and projected coordinates in Q15/pass2, Q16 and Q35. Both crossings fall inside the segment from 1450316730 to 1450316743. The 12 m test is centered halfway between the crossings and follows the source toward 16.18458°. Width follows both neighbors at 1.7 m. No diagonal shortcut through the cell corner. The nominal ribbon clears Q34 by 0.2014 m.

| Station | Ground pair | World X | Mesh Y | World Z | Sidewalk span on both edges |
|---:|---|---:|---:|---:|---:|
| 4.036118 m | Q15 N / Q16 S | −470.094796 | 21.227236 | −506 | 1.770157 m |
| 7.963882 m | Q16 E / Q35 W | −469 | 21.041228 | −509.772102 | 6.099045 m |

The oblique spans agree with the projected width to 0.012 mm. Both complete edge pairs match in decoded height, material and RGB. [363 hits](corner_samples.csv) cover the axis and ±0.849 m at 0.1 m steps. [Corner QA](corner.json) reports zero axis gap, −0.419 m net change and 0.0000189 m² nominal width residual over 20.4 m² from float32 edges. The 1 mm inset remains covered for 27.928 m, including 12 m beyond each crossing. Q16 has ground geometry but no separate walk arrays in the inspected override. Q15 and Q35 walk triangles match the relevant sidewalk faces. No Unity traversal claim.

## Other checks and holds

| Border | Identical source ways and paired exits | Mesh knots | Peak decoded height gap | Different material or RGB |
|---|---:|---:|---:|---:|
| Q16 west | 6/6 | 41 | 0 | 0 |
| Q34 south | 4/4 | 48 | 0 | 0 |
| Q36 north | 4/4 | 41 | 0.0002384 mm | 0 |
| Q62 east | 6 pending | — | — | — |

[Profile checks](qa.json) use all metre anchors, breakpoints and corners. [Mesh comparisons](comparisons.csv) test both ends of every material interval. [Raw vectors](vectors.csv) independently reconstruct 20 crossings. All 361 Q01 codes reproduced. No missing area, overlaps or protrusions in plan. The 2,734.666 m of axes have 0.01682 mm total endpoint residual. Maximum full roadway and path boundary discrepancy 0.00803 mm. Grade checks cover 2,784 stations. These are digital agreement measures only.

**Next check for Astra High.** Retain Q16 root, Q15/pass2, Q34 and Q36 at the pinned hashes. Check Q62 when available, including the off-axis service 236035111. Resolve Q16's walk loading path and unrelated Q05/Q16 hold with the lead. Test load, unload, rebuild and physical crossings in both directions in the integration copy. Follow the route from (−471.219794, −502.123839) to (−467.875002, −513.648263) XZ. Inspect the west verge, curbs, parking aprons and crossing paint against [dated poses](street_views.csv). Street widths, current paint, drainage, absolute elevations and owner review remain open.

## Reproduction

In the Q35 directory run python -B replay.py. Uses Python 3.12.2, NumPy 1.26.4, Shapely 2.1.2 and Pillow 9.5.0 from the existing Q04 library path. Runs the five generators and checks twice against the saved hashes. Requires the pinned read-only district, neighbor and elevation files. A source change requires review before accepting new hashes. freeze.py reduces the exact XML response and Terrarium tile to inputs.json and notices. Live OSM responses can differ. The shipped derivative suffices for normal replay. Generation and checks adapt Q15/pass2 and Q16 conventions, with independent Q35 projection, road selection, shoulder masks and crossing tests.
