# 63 Kirova · Q03 A1 · 274846219

**September 2024 inspection available.** The [Editor checks](../Desktop.md) confirmed that selecting 63, 65 or 67 loads all three September 2024 lots together, with a separate camera for each. Comparing the previous neighborhood releases the group.

Keep the two Model16 GLBs, Blender source, 12 original materials and measured pose intact. Keep the existing paired view as default. K63 represents a cleared footprint. The old cottage and its 2019 archive stay out of this inspection. Physical passage and owner review remain open. This inspection grants no publication approval.

## Group switch and 63 Kirova

1. Match the [pinned inputs and probes](findings.json) at `308c627be6149702612258d82ec5e3fb83acad2b`. Read `Model16/K63/placement.json` as K63 in cell Q03. Preserve the key `K63-274846219`. Apply `[-1047.1547117425, 37.87453857540521, -141.926784785]` once in world metres, yaw 0°, unit scale. The old FBX yaw 159.7567° belongs only to the old pair. No resnap or reflection.
2. Use District15 `geometry.bake` with `building` for the visible mesh and `collision` for the material-free solid (`geometry_only=true`). The [inspection loader](../../../Assets/Scripts/Tavda/TavdaParcels.cs) reserves `street.Lots` for Q02. Resolve 63 through `TavdaNeighborhood.Sites[274846219]` under its studied root. Require the studied state with the previous root inactive. Prepare the visual and solid layers of all three lots before switching.
3. For 63, disable `Assets/Q03Pairs/Resources/Q03/Q03-274846219.prefab` as one instance. This withdraws reference2024 (125,446 triangles, 59 boxes) and garden2024 (21,585 triangles, no boxes), including estimated access panels, rear barrier, outbuilding, pole, wires and vegetation. Switch in 138,548 triangles and a separate 516-triangle collision mesh. Net −8,483 visible triangles for this site alone. For this calculation, the other 35 pairs were held fixed. The group also replaces 65 and 67. Keep all 33 unrelated pairs, retained caches, ground, details and district walk unchanged. Full rollback removes both K63 layers before restoring the original pair. Check J, direct parcel switching, reset and failed import. Check the destination mode and prevent duplicate collision.
4. The unfiltered modules already lose exactly 16 house and 122 estimate triangles here in studied mode. All seven ranges match the intersecting triangles, and the retained vertex positions match the complete filtering mask in order. No further cache deletion. Both residuals and common details have zero K63 contact. Keep all ten distant Q03 studies.

## Paired geometry

[Five directly decoded FBXs](paired.json) match metadata bounds to 0.02 mm. In plan, all 21,585 old garden triangles touch Y01 (54.345843 m² union including plants). Of these, 2,816 touch projected solids (1.021427 m²). The old reference has 108,762 triangles touching the new visual projection and 2,766 touching solids. These are XZ contacts only. Keep the complete old pair available for rollback.

No retained FBX projects into K63. The nearest 15 Zavodskaya reference is 0.063093 m from visible geometry and 0.048594 m from K63 solids. Its brace foot box clears K63 solids by 0.077342 m. Its garden mesh clears Y01 by 0.443864 m. Paired 65 Kirova clears K63 visually by 6.204744 m. Old gate left, center and right axes hit the replacement solid 0.986, 1.068 and 1.151 m behind the old plane. These digital checks do not settle the rear boundary.

The old 63 garden outlines project entirely onto Y01. The 22.5433 m² wear strip crosses 0.1363 m² of new solid. The 18.2536 m² light regrowth and 8.7041 m² pale line have zero solid overlap. Removing only reference2024 would leave all three patches and old garden vegetation. The two named 15 Zavodskaya patches clear Y01 by 5.745 and 11.791 m. Do not mask their garden.

The old pair's two estimated access boxes are 0.870 m from the nearest new solid in plan. Its old east frontage and rear outbuilding are respectively 1.120 and 2.286 m away. These are different reconstructions. The measured origin agrees to within 0.000001 m. Do not preserve old fragments as extra gates or infer access from the old approach. The K65 paired west boards differ from Model16 K65. Test the neighbor version actually loaded.

## Terrain, openings and camera

- The 75.9322 m² former building footprint clears every K63 structural face and the nearest K63 solid by 3.7364 m. Downward probes hit the shed and trunk through grade. The open rear spans 37.969 m between fence axes. The midpoint probe across 4 m is clear in K63 alone. This establishes neither access nor ownership at 15 Zavodskaya.
- At world Y 38.25 m, the five fence runs have maximum projected gaps of 10.46 mm visible and 0.00344 mm solid. Midpoint rays at F2 and F3 pass through ~2 mm sheet seams. Both hit solid, and visual rays 25 mm either side hit. Adjacent collider corners overlap. The crown clears F3 vertically by at least 1.995 m.
- The west F5 line crosses 1.442 m of `paint_q3_drive`. Both boards and collider block the center. Its projected solid overlap with drive paint is 0.172 m². Y01 covers 8.772 m² of that strip and 258.532 m² of `paint_q3_yard`. Keep the shared ground and closed fence pending dated gate evidence. The overlay sits 14 mm above both native terrain and district walk at its vertices. It adds no ground collider.
- Minimum visible / solid gaps to actual asphalt are 5.944 / 7.549 m, to unpaved road 5.758 / 6.145 m and to shoulder 5.108 / 5.495 m. Both road axis checks include half-width. F4 remains with K63. Independent Model16 K65 margins along the F4 separating axis are 17.24 mm visible and 96.03 mm solid. These are digital margins for those hashes only.
- All five eye-level poses are within 0.000001 m of 1.72 m above the district walk. Front AGL 1.720000332628409 m. Preserve the front eye and target and set vertical FOV 76.51833552797706° to match 768 × 432. No camera correction. Replay with district reflection and foreground active.

## Evidence and limits

Inspected the source pack's front, west, east, rear, overhead, detail and yard previews. The jog, sheet repairs, closed west boards, isolated shed and sparse regrowth are visible. The rectangular soil edge and west drive ending at the boards merit runtime review. These are isolated previews. All 24 embedded PNGs match originals. Albedo uses sRGB and white tint, normals use linear data. Verify culling, shader response, omitted utility spans, physical passage and performance in Editor and Win64.

[Q03 observations](../../District15/Q03/OBSERVATIONS.md) and [source register](../../Q03/SOURCES.md) document the 2024-09-20 V1 image (5 m provider accuracy, additional 1–3 m manual uncertainty), undated overhead comparison, earlier 2014/2019 cottage and later July 2026 repair clues. No new imagery. Fence finish, demolition date, tree identity, shed, yard access and rear boundary remain provisional. No confirmed crop rows. House, yard and vegetable garden remain separately open. © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). [Terrain credits](../../Q01/TERRAIN_ATTRIBUTION.md).

## Replay

Use Python with assertions. Set `TAVDA_BASE` to the clean baseline and `MODEL16` to the archive containing K63 and K65. Run from the repository root.

```powershell
python -B tools/District19/K63/check.py $env:TAVDA_BASE "$env:MODEL16/K63" --check docs/District19/K63/findings.json
```

The compact replay verifies hashes, both bakes, gate rays, garden patch areas, former footprint clearance and walk eyes. Other measurements are pinned observations. For the FBX comparison use the same command with `paired_fbx.py` and remove only the `--check` flag. Compare its output with `paired.json`. The catalog uses LF for placement hashes. The findings also pin the actual checkout bytes. Hash and floating-point comparisons target the same environment. A pass reproduces the recorded conflicts. Astra High is recommended for the remaining visual review.
