# Q19 · 39 Lenina · 129703213

**Use the isolated camera correction for review. Keep the September 2024 property on hold.** The original Blender source, visual and solid GLBs, material maps, placement, terrain and runtime camera stay intact. No parcel registration in the active index. No proxy removal.

## Camera correction

The archived generator inferred integer storage for three all-integer vectors. Assigning rotated coordinates dropped fractional metres. The one-line patch selects float storage before rotation. It changes two overhead vectors and one garden vector. All 13 other vectors, eight world poses and lenses remain unchanged. The maximum round-trip discrepancy across all 16 is 5.69 × 10⁻⁸ m.

| Camera | Archived eye error | Cover bottom before | Cover bottom corrected |
|---|---:|---:|---:|
| Overhead, 59 m span | 1.021984 m | 606.71 px | 594.37 px |
| Garden, 27 mm | 1.191302 m | 729.64 px | 704.92 px |

The overhead target had the same offset as the eye. Numbers are vertex projections at 960 × 600, with Y measured down from the top. The corrected overhead covers the full strip with 5.63 px to spare. Use that view to check its extent. The garden view still crops the south end. The house fits all four projections. A separate check on the original editable parts agreed with the TVD1 projections. All eight archived Blender previews were inspected. No new render or occlusion check is claimed. Keep the original views file with its archived images.

## Registration and the wrong-origin test

At Base `308c627be6149702612258d82ec5e3fb83acad2b`, use metres, X east, Y up, Z south, scale 1 and yaw 0. GLB rotation is baked. Add `[-1255.9257421486934, 20, -981.5434744167821]` once. The original eight layout corners match the frozen Q19 survey exactly. Offset the first corner 16.63 m along the first edge and 7.76 m inward. The vertex mean assigns B2 ownership only.

Substituting that mean shifts the lot by 3.031823 m. The collider still clears the road by 0.076310 m. However, 417 visual triangles touch the road in plan, with 2.014636 m² of projected overlap. The shifted collider also overlaps 3.754717 m² of shoulder. Test shoulders separately and reject that transform. The [replay](replay.json) keeps this counterexample separate from the [actual registration](findings.json). The test never rewrites the pose.

| Offline result | Visual | Solid |
|---|---:|---:|
| Triangles | 122,288 | 116 |
| Degenerate or opposed | 0 | 0 |
| Minimum normal cosine | 0.99999981 | 0.99999999 |
| Road or path gap | 0.120715 m | 0.590039 m |
| Shoulder gap | 0.030703 m | 0.519999 m |
| Nominal service edge gap | 0.068600 m | 0.571114 m |

The nominal 3.6 m width of way 1583910387 overlaps the original mapped outline by 0.022733 m². Ground trimming reduces that to 0.000000752 m². Both exports clear the rendered road. Recheck southwest hip trim at visual TVD1 faces 62974 and 62972 after any road or terrain change. The 31 mm shoulder gap is a digital measurement, far below imagery uncertainty.

Q19 contains ground only. No duplicate ID in 24 manifests or checked study indexes. Eleven adjacent non-ground cache bounds and twelve existing parcel bounds are disjoint in plan. The nearest bounding box is 137.243 m away. Signed volume is positive for every position-connected group and directed edges balance per node. The 158 coincident triangle pairs have opposite winding at roof and ground-cover prism joins. No identical same-facing triangle was found. All 16 base-color and normal pairs match the authored PNGs. There are 29 distinct payloads after shared normals. Use sRGB albedo, linear normals and scalar roughness and metallic.

Only the solid GLB supplies collision. Both four-rise stairs match at 24 paired probes. Rays from the gap hit the side walls of the stairs 1.256 m away on each side and the recessed building wall 2.500 m ahead. The hull ends at the eaves and excludes rails. Minimum sampled footing burial is 0.210 m. Maximum ground-to-walk difference over 1,160 probes is 0.000000264 m. All five eye-level views meet 1.72 m within 1 mm. The front eye is 1.719999833991789 m above the walk. Retain the default 46° vertical FOV at 1600 × 900. These are offline mesh checks. Runtime shading, cooking, traversal and switching require HQ tests.

## Evidence still on hold

The 20 September 2024 overhead supports the location and hip roof. The 15 April 2021 capture provides a separate comparison. Reported accuracy is 5 m. Historic control errors range from 1.40 to 6.80 m. Translating by the four-control mean worsens the fifth check from 1.588 to 2.908 m. Do not shift the lot. The estimated 414.17 m² wall footprint projects 1.014108 m² past the north recess of the mapped 476.46 m² outline. Verify the north returns and shallow south inset with independent evidence.

- **House** — Housing record 7200338 supports two timber storeys and two common entrances. The 22 July 2026 street view is obstructed by the front row. No dated match establishes entrances, windows, stacks, finish or exact height. Match a north-court view against the lane bend and three roof rows, then check the south face and both ends.
- **Yard** — November 2026 service ways represent the baseline ground edition only. The 2024 tonal cover does not confirm individual trees, a vehicle, utilities or fence runs.
- **Vegetable garden** — G01 is a tonal region. G02 lies beyond the lane. Beds, crops, greenhouses and ownership remain unresolved.

Evidence and licensing records under the local Tavda-Map root include `Model16/Q19/evidence.md`, `materials.md`, `web.json` in that same folder, and `Q19/registration.csv`, `Q19/detail-gaps-129703213.md`, `Q19/pass2/source.json`. No new web lookup or third-party imagery is included. [Way 129703213](https://www.openstreetmap.org/way/129703213) © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). Preserve [terrain attribution](../../District15/Sources/Q19/TERRAIN_ATTRIBUTION.md).
