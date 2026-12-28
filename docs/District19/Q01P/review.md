# 52 Pushkina · Q01P · 274846184

**September 2024 inspection available.** The [Editor checks](../Desktop.md) covered the shared mesh swap, roof and wall hits, release in gate and legacy modes, and reinspection. Use the pinned Model16/Q01P pair unchanged with frame 0 and its existing filtered vegetation. Keep the original district available. No change to measured placement, maps, 52S, the held 52N study or neighboring lots. Physical passage and owner review remain open.

## Replace once

[Findings](findings.json) record input SHA-256 values, per-buffer masks, TVD1 digests, world probes and sample heights for 308c627be6149702612258d82ec5e3fb83acad2b. Resolve Q01P as the pack name and Q01 as the tile. Add XYZ [−1095.665, 35.5, −238.405] once in metres, east/up/south, yaw 0°. Use the placement target and eye unchanged. The district walk gives 1.7200040083732588 m. Exact 1.72 m would put Y at 36.719466. No correction warranted.

Use original Q01M order, zero-based triangle spans [first, stop). Each findings row gives material, first, stop and the separate flat collider span or null. Multiply by three only for scalar index offsets. Verify the pinned input and each world-coordinate hash in Model16/Q01P/suppression.json. Combine masks before deleting or compacting anything. Q01's neighboring 50 file uses inclusive ends.

| Original buffer | Remove visible / physical | Retain visible / physical |
|---|---:|---:|
| q01_g3_ne_row | 172 / 88 | 1,664 / 704 |
| q01_static_details | 382 / 382 | 11,576 / 11,552 |
| plants-strip, frame 0 | 30 / 0 | 35,702 / 4,028 |
| plants-gate, alternate only | 30 / 0 | 31,173 / 3,477 |
| q01_vegetation, diagnostic only | 30 / 0 | 37,332 / 4,218 |

- Only the row spans identify the house. Replace the listed sections of fence 93323537 separately with the yard. Preserve the western join post and returns past the east edge. The nearest retained fence is at least 0.02097 m from the visual envelope and 0.08290 m from the solid projection. These small joins need a close view.
- TavdaQuarterMesh.Solid omits 14 glass and 70 window-trim triangles and all bushes. Use one active bush_green span for generated shrub 286. The raw buffer still places T13 shrub 324 over 0.90555 m² of solid footprint and trunks over 0.23941 m² of the surface treatment. Keep the raw state separate. The existing strip and gate buffers already exclude 324. No additional deletion authorized or needed.
- Preserve the vegetation parent and child studies. Switch only the relevant renderer and collider pair or the appropriate residual. Keep T15-52S non-solid in outline frame 6. Its 380,744 triangles clear the house hull by at least 0.13255 m in plan. Leaves over F2 clear its physical top by at least 0.49806 m and visible boards and posts by over 0.51 m in the static mesh. This does not test shader motion. T13-A and T13-B hulls clear the solid footprint by 0.3887 and 1.5857 m. [Historical crown evidence](../../District15/Sources/T15/evidence.md) leaves the stem unresolved.

## Import and checks

The District15 baker consumed both GLBs in memory. Use building for the visual and collision for the solid. The 98,289 visual and 376 solid faces have positive signed normal agreement. Closed nodes have positive aggregate volume and balanced directed edges. G1 faces point up. All 20 materials match their original 512 px albedo and normal pairs, neutral vertex tint and metallic and roughness scalars. Use sRGB albedo and linear normals. The G1 overlay lies approximately 16 mm above the welded walk. Footing and post samples extend below it. Render and solid margins to the cached gravel exceed 5.98 m and 6.05 m, respectively. Shoulder margins exceed 5.33 m and 5.40 m.

The four house sides, roof and two fence runs return front-face hits. The west probe clears the solid plan by 1.06 m. The east shell-to-divider plan gap is only 0.139 m including eaves. Do not count it as a walk route. A downward center ray should hit Y 40.71340982818604 before switching, 40.519038407517826 during inspection, then the original again. An unchanged ray at 50 Pushkina hits Y 39.95834909756379. Use the full segments in findings.json. The new north fence also has a distinct hit. Tests check source triangles, with no PhysX cooking or traversal claim.

From the repository root, set `TAVDA_BASE` to the clean baseline and `MODEL16` to the archive containing Q01P beside Q01.

```powershell
$env:OMP_NUM_THREADS='1'
$env:OPENBLAS_NUM_THREADS='1'
$env:MKL_NUM_THREADS='1'
$py = (Get-Command python).Source
$base = $env:TAVDA_BASE
$pack = "$env:MODEL16/Q01P"
& $py -B tools/District19/Q01P/test_masks.py $base $pack
& $py -B tools/District19/Q01P/check.py $base $pack
```

The first command compares five buffers to findings.json and rejects 20 altered cases. The second prints the complete replay. Compare its JSON to the saved result before use. Hash changes require review.

## Evidence and next check

Inspected the pack's offline old-front, front, east-approach and review sheet. The brick hip roof gives way to an offset timber gable and a single east transom. The frontage ends before the unresolved access. The rear oblique and overhead show the crosswise roof, pale cover and garden divisions. These views omit neighboring context. Replay the 1120 × 760 front at 39° vertical to match the pack, preserving district reflection. The default parcel camera uses 46°.

Model16/Q01P/evidence.md and registration.json document the WV03 capture of 20 September 2024, WV02 comparison of 15 April 2021 and September 2014 east wall. The earlier wall and inferred north finish, entry, rear, plot use and heights remain uncertain. Allow at least 2 m local registration uncertainty, potentially over 5 m absolute. Inspect the future 54 join independently. House, yard and garden remain separate owner decisions. Original authored maps only. Geodata © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). Preserve [terrain notices](../../Q01/TERRAIN_ATTRIBUTION.md). No source imagery included.

The [inspection loader](../../../Assets/Scripts/Tavda/TavdaParcels.cs) separates Q01 module swaps from the Q02 street lookup. Retain CPU data until cooking, test switching to another parcel and back, and check reset in Editor and Player. Inspect the west passage, F1 and F2 joins, crown visibility and the old and new roof probes. HQ handles Atlas and publication. Only the owner can accept appearance.
