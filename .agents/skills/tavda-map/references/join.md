# Joining cells

## During parallel work

For authorized new Tavda chats, explicitly select standard speed (1×) and the matching existing sidebar section. Verify the setting. Changing a running chat applies to its next turn. Distinguish allocated jobs, completion records, review candidates and accepted models.

Use one shared Blender slot across cells. Run bounded background jobs. Confirm process exit before releasing the slot, including after interruption. Stop only owned jobs. Coordinate Unity windows with other projects, restore editor ticking and verify exit after each test.

One writer per assigned cell. Use the current coordination directory when provided. Read its COORDINATION.md and relevant neighbor status before shared-edge work. Record the cell, bounds, source revision, scope, stage, unresolved issues and evidence in your own status. Exchange border_heights.csv and seams.csv from actual geometry. Keep draft and diagnostic variants distinct. Never copy the neighbor's profile to manufacture agreement. A partial street is not a finished cell.

Use docs/WORKFLOW.md, docs/LIVE.md and map/cells.csv from the target checkout. Work in cell-owned paths only. Shared tools, loaders and Atlas integration belong to the integrator. The live claim/report commands can push. Check publication authority before using them.

A difficult object can have a dedicated Codex chat when authorized. Reserve an exclusive object or search area and dated scope in the roster. The specialist delivers a standalone asset, transform, evidence, LODs where needed and checks in a separate folder. The cell owner or integrator accepts it once, resolving overlap by ID. Never give two writers the same cell files.

## Before joining

Pin input revisions and save a snapshot of candidate handoffs. An integrator can check the selected full-edge neighbors without touching the live projects. From the trusted repository root run the skill's script, substituting the actual handoff directory and selected cells.

```sh
python -B .agents/skills/tavda-map/scripts/check_handoffs.py --handoffs PATH Q01 Q02 Q03 Q04 Q06
```

Use the installed skill path if the checkout lacks the script. Each PATH/Qxx must contain the two CSVs. Exit 0 means only the supplied profiles and exits passed. Exit 1 blocks joining. Missing input stays open. Compare the report against the pinned evidence and repeat after changes. The helper uses this checkout's tools/check_border_profile.py and tools/assemble.py. It never reads the bug journal.

- Use meters, +X east, +Y up, +Z south, H = 44 + Y. Include minima and exclude maxima for ownership. Preserve source building IDs and the center rule. Clip crossing roads even when both original endpoints are outside. Buffer the full surface before clipping, including strips whose centerline misses the cell. Compare material intervals along both edges, including corners and tangencies. Matched heights and exits alone can miss a sidewalk gap. For spanning lots, sample the footprint and low wall vertices against both actual terrain meshes. Check entrances, steps and foundations from below the slope. Add origin_world once. OBJ mirrors X and reverses triangle winding. Binary caches use Unity coordinates.
- Preserve Q01's native grid and triangle diagonal for the common terrain preview. See tools/Q01/relief.py when present. Keep survey control and diagnostic surfaces separate. Compare all breakpoints, metre anchors, corner heights and both ends. Height agreement within 1 mm is digital continuity only.
- Check reciprocal neighbor and way IDs, XZ, ground and surface Y, width, direction, material, shoulders, ditches and paths. Current assembler requires matching numeric fields within 1 mm and opposing headings within 0.1°. Preserve raw source precision. Resolve rounding at the shared source or agreed export and regenerate both sides. Never raise tolerances, erase unmatched exits or edit just the CSV to pass.
- If a side road ends outside the neighbor's assigned strip, identify its owner and leave that connection unresolved. Do not silently expand the assignment.

## Integration and proof

For apparently flat terrain, compare measured elevations with actual render normals and active color space. Keep shading changes separate from heights and collision. Probe both sides of each affected seam. Warm up the camera, then repeat identical poses and sampling settings. Check both the Console and native graphics log.

For optional property studies, pin the placement, visible export, collision export and terrain hashes. Resolve existing IDs before activation. Check an untouched neighbor, the active roof or wall, direct switching and return to baseline. Remove visual and collision layers together.

In an isolated integration copy combine only approved cell outputs. Check source hashes, unique ownership, manifests, stable metadata, material names and payloads. Test cells alone and together. Check for single-cell assumptions such as counting every quarter cache in a Q01-only validator. Keep the original cell independently playable. Run the relevant generators twice and compare hashes.

For the five-cell preview run `python tools/district.py --check`. Compare actual base-layer mesh heights, materials and RGB over every shared interval, including oblique shoulders. A matching centerline and a grounded controller can both miss a visible strip. Check paint, decals and props separately.

Run `python tools/assemble.py Q01 Q02 --out NEW_PATH` with the actual connected IDs and an unused path. The result tests exterior geometry only. A combined playable district requires an explicit multi-cell loader, separate manifests and real Unity checks. Use the project's pinned editor and URP versions. Load, unload and rebuild twice. Check seams at eye level in daylight and oblique views. Walk and drive where applicable in both directions across each exit, corner, slope and curb. Check height jumps, holes, duplicates, flicker, contact, shadows, shaders and performance. Use a physical controller for traversal. Ground-following cameras pass through objects.

Before activating detailed lots, compare the replacement IDs with the owned set. Disable matching proxy meshes, fences, wires and colliders together. Keep shared roads, pavement and median objects exactly once. Test both states from identical poses. Check visible aprons against actual road half-widths after applying yaw, including non-solid parts. For a dated open lot verify that no old collider remains. Probe closed gates and narrow metalwork directly, plus intended openings. Wall hits do not test these. Match the date label to the loaded variant and flag mixed dates.

For runtime meshes loaded under an inactive parent, retain CPU geometry until PhysX has cooked all collision meshes. Verify real wall hits again in the built Player after activation and visibility switches. An Editor-only ray pass can miss Player cooking failures.

Report separately what passed for terrain profiles, road topology, exported geometry, Editor, Player, physical traversal and owner review. Withhold complete acceptance when any required evidence is missing.

### Corner and crossing checks

Test the path the controller actually walks. Intersect the full-width approach with the union of loaded cells, including corners. A centerline exit can lead into a third cell within the 6 m half-run. Check every road, shoulder and footway whose buffer enters a tile even when the axis stays outside it. Compare actual surface materials and height at the union of mesh breakpoints. Resolve the source geometry and keep the original tolerances. Inspect overview frames for clipping after extending the district.

During a closeout, freeze the handoffs, distinguish dormant variants from active studies, and stop assigning work. A registration or preview never establishes owner approval.
