# Q06 native Unity sites

**Preview only.** Import 19 sites. Hold six complete sites for the adjacent owners. All 25 prefabs preserve the original OSM IDs. The set includes apartments, detached homes, schools and garages. No scene, runtime script, district loader, ground tile, shared roads or proxy cache is included. No property has visual approval. Keep the default Q01 startup unchanged.

## Import in a district test copy

1. Extract the archive. Verify SHA256SUMS. Use Unity 6000.3.30f1 with URP 17.3.0. With the test Editor closed, copy Unity/Assets/Q06Review and Unity/Assets/Q06Review.meta together to Assets/. Preserve all metadata and directory structure. Do not install the tools directory. For a refresh, compare GUIDs and replace the set together.
2. Read sites.json. Select preview_ids, skip held IDs and use each site's prefab under the project's Assets. The unity_prefab field is relative to the ZIP. Root transforms already encode absolute world position in metres. Instantiate at origin_world exactly once with identity rotation, unit scale and an identity parent. Do not add a tile translation. No X reflection, winding reversal or axis remap is required. Blender coordinates were converted to glTF during export. Unity uses raw position (X east, Y up, Z south), raw triangles and UV (u,1−v). Collision data uses identical project axes.
3. Remove the corresponding proxy mesh, details and colliders as a unit in the isolated rebuild. The building cache merges IDs. Hiding an entire cache would also hide held or unselected structures. Keep roads and terrain once. Do not layer these prefabs onto the previous GLBs. For a comparison, switch entire roots. Inspect collisions again in the Player after switching.
4. Visual and Solid are separate child trees on Unity Default. No global project layer is reserved. Visual has renderer meshes and no colliders. Solid has dedicated readable static nonconvex MeshColliders and no renderers. No terrain collider. Building includes exterior walls, closed doors, stairs, windows, balconies, roofs and the passage liner as applicable. Fences and sheds have separate solids. Ground patches, beds, provisional arched covers, vegetation, minor ornament and optional items have no solids. Optional is inactive, including provisional vehicles, utility and street context. Garden is an editable hypothesis group. Inspect evidence before enabling uncertain objects.
5. URP Lit materials reference local colour, normal and packed metallic/smoothness maps. Occlusion uses green, metallic red and smoothness alpha. Leaf cards use alpha cutoff 0.42 and two-sided rendering. Other faces are back-culled. The authored maps are procedural. Map names and hashes are in materials.json. PBR/sizes.json under Sources records metre repeats. Verify shading and alpha coverage at eye height in district daylight.

## Holds and evidence

| Neighbor | Held way IDs |
| --- | --- |
| Q19 north | 129126615, 135152560 |
| Q07 west | 129704236, 243743668 |
| Q05 east | 134742254, 273447673 |

These buildings extend beyond Q06. Retain their complete prefabs and existing proxies until ownership, terrain and exterior details are reconciled. Never install an adjacent duplicate. Holds reflect footprint extent. Activation permission remains with the lead and owner for every site.

The target is 20 September 2024. See Evidence per ID for independent house, yard and garden records. The two Blender images under Sources illustrate the source study. They are not Unity captures. Overall registration differences of 2.16–7.37 m, undated aerial details and missing ground-level angles prevent exact reconstruction. Only four partially documented street elevations. At 35/37 retain both address hypotheses. No verified crops. No legal parcel assertion.

The export differs from the frozen study at one estimated landing. At 25 9 January Street, entrance 1463453312 extended 0.78647 m² into the modeled service lane 132993883. The prefab shortens the projected landing and matching rails by 0.56 m. The threshold and tread runs remain fixed in size. The estimated stair position changed with the landing. The projected service-lane overlap is now zero. See before.csv, corridors.csv and prepare.py. The two remaining projected intersections are around the mapped path endpoints at 7 Rabochaya. The test separately lists contacts within 3.5 m of the matching doorway on 205086716 or 274900722, only if every contacted collider is that building. Review those stair approaches separately. No inferred accessible route.

## Rebuild in isolation

Use the existing Q06 clone at cae6583 plus prefabs.patch, Python 3.12 with NumPy and Shapely, and the verified Q06-yards-cae6583 archive extracted to SOURCE. WORK holds generated buffers. PROBE is a disposable project with the same Packages/manifest.json and ProjectSettings/ProjectVersion.txt. No production checkout is allowed as PROBE.

From the clone root run tools/Q06/prefabs/prepare.py SOURCE WORK, corridors.py WORK and stage.py SOURCE WORK PROBE. Stage creates the private Editor script, directories, texture sources and path file. For a repeat with existing GUIDs seed PROBE with the exact supplied Q06Review folder and metadata first. Starting without those files lets Unity assign new GUIDs. Run unity run PROBE --editor-version 6000.3.30f1 --timeout 340 -- -nographics -executeMethod Q06PrefabBuild.Run -logFile WORK/build.log. Use Q06PrefabBuild.Reload in a second batch to test persisted assets. Run package.py SOURCE WORK PROBE for a dependency check. For an archive add a unique ZIP destination and keep prefabs.patch, reload.txt and rebuild.json in WORK. For comparison run prepare.py SOURCE WORK/replay as well. Save package.py inventories after two successive seeded builds and after validation by appending build1.json, build2.json and reload.json respectively to its three arguments. Save the validation unity.txt as reload.txt. Run report.py WORK. It compares all 30 input records and persistent asset hashes. Generate prefabs.patch with git diff --binary from the pinned yard revision. The CLI references were SKILL.md, common-workflows.md and build-run-test.md.

Retain source credit. © OpenStreetMap contributors, ODbL 1.0. See Sources/yards/SOURCES.md, Sources/properties/SOURCES.md and Sources/TERRAIN_ATTRIBUTION.md. No third-party photos are distributed.

## Verification limits

Windows Editor batch ran with no graphics. Two consecutive builds with existing metadata produced identical SHA-256 inventories for 608 files. The first draft recreated GameObjects, causing new local IDs on repeat. Reusing loaded prefab contents and distinct collider names fixed the issue. See rebuild.json. Raw GLB and Blender files remain in the previous archive. Only the prefab variant has the stair correction.

All 25 saved prefabs were instantiated under an inactive identity parent, enabled, disabled and reactivated, then removed. The process repeated with the selected 19. All 290 local dependencies resolved, with 180 mesh assets, 40 URP materials, 45 maps and 25 prefabs. 318 metadata files preserve GUIDs. Checked mesh positions, normals, UVs, indices, transforms, solid separation and texture slots. World bounds differed by at most 0.00024414 m in this digital check. This does not indicate survey precision.

Full set has 121 visual meshes and 59 solid meshes. 44/44 intended door rays hit and 44 sampled upper-body approaches were clear. Selected preview has 96 visual and 47 solid meshes, with 38/38 rays hitting and 38 clear approaches. Each run checked 11,820 capsule positions. Of those, 14 near 205086716 and 15 near 274900722 touched the destination stair or wall. All other samples cleared, including 213 through 151499959. Heights come from Q06's native terrain preview, which was excluded from the imported assets. See doorway-hits.txt for actual points.

Unity reported Mono thread abort and debugger listener warnings on shutdown, exiting 0. No Player, physical walk, district swap, gameplay, daylight render, LOD, performance, historical regression replay or owner acceptance was completed. Integration must test the 19-site preview in both states and resolve all six held sites with the neighbors before activation.
