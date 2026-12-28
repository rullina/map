# Q01 QC3 · 31A Pushkina · 274846130

**September 2024 inspection available.** The [Editor checks](../Desktop.md) covered the shared mesh swap, roof and wall hits, release in gate and legacy modes, and reinspection. Use the unchanged Model16/P31A pair and editable source. The baseline at 308c627be6149702612258d82ec5e3fb83acad2b requires a reversible Q01 mesh substitution. The baseline loader alone would leave the original geometry active.

## Identity and sightlines

[Building register](../../Q01/buildings.csv) separates 31 (274846129), 31A (274846130) and 33 (274846134). Retain “31,31A” as an unresolved address reference only. The [address check](../../Q01/addresses.csv) places the 31A pin inside its outline, 5.1 m from the centroid. No shared-entry claim. The September 2014 evidence supports a pale wall, red-brown surrounds and a red hip between 31's green-trimmed gable and 33's blue roof. WV02 2021-04-15 and WV03 2024-09-20 support the paired roof fields. The labeled Google overhead date is unknown. Neither exact wall registration nor uninterrupted finish continuity to 2024 is established. Preserve utility geometry. The closest Q01 metal_pole projections were over 172 m from the pivot at the school and over 235 m in static details. This is a cache check only. Foreground poles do not identify a private pole, light, span or service drop. See Model16/P31A/evidence.md for station URLs, rights and roof picks.

I reviewed the Model16 CPU comparison, west, rear, Zavodskaya and Kirova views and P33's context-panorama-S3. The pale east wall shows three openings. The dark wing and closed gates are on the west. The rear cover and planting are provisional. The isolated Zavodskaya view omits 33. Ray tests in [findings](findings.json) keep the foreground versions separate.

- The placement target hits H02 South at 15.301 m. From the P31A Zavodskaya eye, the proxy at 33 occludes the northern east-window sample. With the Model16 33 study, cladding intercepts east samples 1 and 2 and foliage intercepts 2 and 3. Aim Y is 37.12 m. The south wall sample clears both versions.
- From P33's separate S3 eye, all three east samples and the south sample clear its detailed geometry. This matches the distinct context preview. These front-face rays test Q01 geometry and individual aim points. They cannot identify every visible wall pixel or exclude Q04 and other foreground occlusion. Keep registration and shared utility placement open.

## Replacement

An isolated trace of generate.house(274846130, …) reproduced all 196 faces in 11 material spans. All generated row positions matched the current cache after the original rounding and degeneracy filter. District15 tree_parts independently reproduced the retained vegetation indices.

Use [exclusions](exclusions.json) against hash-matched original buffers only. Rows are material, zero-based first triangle, exclusive stop, and whether the material contributes collision. Apply all selected masks once before compacting. Combine other approved masks by original index. Never reinterpret triangle offsets as vertex indices. The retained fingerprints assume P31A alone and ascending original vertex order.

| Original module | Visual removed | Solid removed |
|---|---:|---:|
| q01_g3_ne_row | 196 | 88 |
| q01_static_details | 176 | 176 |
| One vegetation buffer | 574 | 76 |
| Total | 946 | 340 |

Keep static metal_fence_dark [5346,5356) and [5466,5476) once. The new fence ends clear these posts in XZ by about 26 mm. Check the west return visually. Preserve the rest of enclosure 93323567, all utilities, terrain, roads and adjacent buildings. Plant rows 165, 207, 219, 252, 333, 343, 371 belong to this substitution. Use q01_vegetation for the original, plants-strip for enabled non-gate studies or plants-gate for the gate study. Preserve earlier specialist masks. Retained foliage from 247 (P33) and bush 303 (P31) project over ground patches only. No P31A exclusion extends to them. Four adjacent Model16 masks share no active face with this set.

The [inspection loader](../../../Assets/Scripts/Tavda/TavdaParcels.cs) handles P31A as a Q01 feature. Hide the matching source renderers and colliders and install their filtered equivalents plus one visual and one collision-only TVD1 under the parcel transform. A zero replacement key alone would leave the Q01 proxy active. Preserve vegetation children, visibility modes and the welded floor. Restore original state on direct swaps, hiding and rebuild. Never feed 274846130 to street.Lots.

## Measurements and limits

Use numeric glTF XYZ in metres east, up, south. Add [-1109,36,-282.18] once with yaw 0 and unit scale. The 15.4° frontage rotation is baked. The old plate mean [-1108.68,-279.365] is an ownership control. Keep the recorded placement eye. The exact 1.72 m equivalent is Y 37.074132662401205, a 0.033 mm increase. Use vertical FOV 52.83042409199261° at 1176 × 672 for the front preview, accounting for the final horizontal flip. Preserve the 2.42 m Zavodskaya station separately.

Both GLBs passed District15 bake and TVD1 readback. The 135,671 visual and 960 collision triangles had no degenerates or opposed normals. Signed volume sums are positive for 29 modeled solid visual groups and all nine collider groups. Seven draped patches face up. All 22 original JPEG and normal PNG pairs matched the map files and Blender color-space record. Use sRGB base, linear normals, neutral tint and two-sided rendering only for folded leaves. No local export correction justified.

- At 8,460 patch samples the maximum ground versus district walk difference was 0.00489 mm. Patches sit about 15 mm above the walk. House, wing, cover and 12 post bottoms penetrate terrain. The rendered hull clears the gravel by 1.727 m and shoulder by 1.077 m. The physical hull clears them by 6.895 and 6.245 m.
- Nearest projected P33 visuals clear by 0.05851 m. Collider hull gaps are at least 0.17875 m east and 1.06543 m west. Source registration uncertainty exceeds these clearances. The P33 visual hash differs from the old neighbors.json snapshot. Use the current pins.
- Ten directed probes hit closed collision. Two center rays pass through board spacing on the left gate leaf and fixed fence. Both flanking rays at ±40 mm hit boards. The continuous collider blocks those narrow slots. Removing only gate and wicket leaves clears their three short rays. No operable-gate or physical traversal claim.

HQ should test complete terrain and foreground, joins, retained posts, camera reflection, alternate vegetation and the 57–59 Kirova skyline in Editor and Player. Confirm successful collision cooking, closed gates, return to baseline, daylight materials and performance. House, yard and garden each remain open for owner review. No utility assignments, inferred legal boundary, or private material included.

Derived geodata © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL 1.0. Retain [terrain attribution](../../Q01/TERRAIN_ATTRIBUTION.md). Photographs and overhead imagery are observation references only.
