# Kirova · Q01.12

Local district preview, 26 December 2026. Based on 144db6b and the Q02 artist handoff 397586e901314ed311f2f2493cc1ba7ed3ba6f4e. All 18 Q02 site IDs enter the joined five-cell scene. The worker's standalone notes describe earlier test runs. This report covers district integration only.

## View the street

Open TavdaMain in Play Mode or launch Tavda.exe. The first view faces the eastern candidate for 57 and the construction study at 59. Press **K** to compare the previous street and the property studies without moving the camera. **Tab** opens 24 new views, including a view of each site. Right mouse rotates. WASD moves. Left Ctrl slows movement. **G** follows the ground. **M** switches between the district and Q01 alone. V affects shared vegetation. B affects optional street detail. Site-specific planting is part of each individual model.

| Previous street | Dated study |
|---|---|
| ![Before](kirova-23a.png) | ![After](kirova-23b.png) |

| Western candidate | Eastern candidate | Construction at 59 |
|---|---|---|
| ![West](kirova-24b.png) | ![East](kirova-25b.png) | ![59](kirova-26b.png) |

## Evidence limits

The owner flagged repeated generic houses around 57 and 59. Review [three frontage records](estates/EVIDENCE.md) and [the two-block survey](estates/ROW.md). June 2019 supports the northern construction study, including an open roof frame. July 2018 informs the southern row. The intended 20 September 2024 state remains uncertain. Both 274846200 and 274846201 carry 57. Keep the western address unresolved. Do not attach a plaque or infer an extra dwelling at 55. Site 274469332 is represented as an open, overgrown lot. There are 17 house studies and no visual approvals.

The property materials were authored procedurally by Q02. [Input hashes and texture scales](row-inputs.json) cover the mesh, placement, source studies and materials. Background terrain uses [Grass Ground by Charlotte Baglioni](https://polyhaven.com/a/grass_ground), [CC0](https://polyhaven.com/license), with a 2.51 m base repeat, a second rotated sample and a tint for visual review. The lighting direction follows the existing static sky. Neither the grass color nor the sun establishes the weather or capture time. Separate blade clumps, rear elevations, setbacks, fences and wire spans are partly inferred. Some short wire ends, sparse yards and simplified boulevard trees remain visible. No new depth measurements or permanent parked cars were inferred.

## Integration and replay

- The district retains the same terrain and common walk collider. The baseline group and the detailed group are mutually exclusive. The new boulevard retains lane markings, curbs, vegetation, signs and median lamps. Its generator excludes the old property fences, utility poles and service wires. K toggles both renderers and colliders using parent visibility. The detailed mesh archive is loaded by stable feature ID. Q02 and the road module still use local X east, Y up, Z south.
- Run `python tools/kirova.py` to check the runtime package against the pinned source records. To rebuild it from the worker export, use `python tools/kirova.py --source PATH_TO_ROW`. This requires the original Q02 Row export, including raw Q2P and Unity/poses.csv. The Unity project runs directly with the included package. The Blender review folder preserves the editable scenes, original materials and placement notes. Shared source attribution follows [Q02](SOURCES.md).
- Run `python tools/verify.py`. In Play Mode run **Tavda 3D → District - Check joins and both loading modes**. The test checks both comparison states, 18 ground anchors, 68 side hits on 17 houses and no solid on the open plot. It verifies 1,545,142 property triangles, 200 site colliders and 25 PBR materials. It visits 47 poses. The physical controller passed all 36 legs with 8,640 steps and 0.0001 m worst horizontal miss. School geometry matched 2,494 ground heights on both rebuilds. The original camera rotation had squared length 0.99979836. After normalization the Editor reported 1 and no new rotation assertions.
- Other cells retain their district preview geometry. Their later standalone Blender deliveries are distinct from this integration. Next work with Astra High or equivalent should check frontage identification, the 2024 state and measured yard boundaries. Validate adjacent ownership, profiling and LOD before enabling more high-detail rows. Physical traversal tests cover shared exits, not every path between objects.

## Windows check

The first Player test logged 200 failed collision meshes. The importer discarded CPU geometry while the district was still inactive. Solid parts now retain readable meshes. Only visual parts release their CPU data. Rebuild for Windows and run `Tavda.exe -checkKirova -logFile PATH_TO_LOG` in a visible desktop window. Keep the camera still for the first five seconds after loading. The check switches both layers, validates every solid and all four sides of each house, verifies the open plot, then captures two frames beside the log.

The corrected Player logged 68 of 68 hits and no collision mesh errors. Both comparison frames share the same pose. The K key was exercised in both directions. The machine logged a D3D12 diagnostic info queue query failure at startup. Rendering continued. Build warnings and errors were zero. Full performance, manual driving and visual acceptance remain open.
