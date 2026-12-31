# Street evidence and corrections

Start with the owner's view. Match world position, heading, vertical FOV, resolution, lighting, active layers, build and date. If the pose is unknown, use the closest reproducible preset and label it approximate. Distinguish Editor, Player, Blender and source photographs.

Check the evidence date against the selected object set separately from simulated sun and weather. A changed layer, season or vehicle breaks a single-variable comparison. For a lighting test keep the build, pose, object set and collisions fixed. Compare original light, low winter sun, then restored original. Verify restoration. Mark subpixel details unresolved. Passing a route or a build cannot establish resemblance.

Prioritize street-level fidelity in the existing central cells, especially улица Ленина and parks. Compare matched pedestrian views against dated references before proposing more coverage. Keep the Q32 ground and basic context south of улица Кирова. Expand only when the owner changes that priority.

Check the local ground profile at foot and wheel height. Match evidenced kerbs, ruts, potholes and eroded ditches in both the visible mesh and the contact surface. Test both directions and the accessible path. Separate observed edges from inferred depths. Do not invent obstacles from shadows, dirt or coarse terrain. Track each tree, visible fork and street object by place and date. Keep unobserved branches and historical objects explicitly provisional.

## Locate the place

- Check each local name, address, abbreviation and sign against its source. Keep spelling, script, punctuation and house suffixes exact in queries, records and labels. Record conflicting forms separately with their sources. Keep existing IDs and aliases stable. Never infer an original spelling from a romanized ID.
- For street-level work, Google Street View and Yandex Maps road photos (Mirrors) are sufficient when they cover the question. A missing 2GIS panorama is no blocker. Check imagery direction, dates and two location clues. Mirrors frames are directional. A satellite copyright date is not a capture date. One loaded page does not establish street coverage.
- Tie features to the correct address and side of the road. Compare both approaches at junctions. Preserve parallel carriageways, median paths and side roads separately. Check the street interval against the actual grid. At школа № 1 the first two intervals on улица Кирова run Рабочая улица → Народная улица → Заводская улица (map/cells.csv for street names). The SKhT direction runs west along улица Кирова. North and east are separate expansion directions.
- Log source URLs, date, pose, scope, occlusion, rights and confidence in the assigned cell. Separate observations from inferred dimensions, illustrative objects and unknowns. Preserve attribution. Keep restricted images, people, plates and credentials out of shared files. For Q01 use the target period in docs/Q01/SOURCES.md. Flag later changes.

## When relief looks flat

Trace the reported route along its actual axis in both directions. Check that the steep part falls inside a loaded cell. Compare the input grid, rendered surface and walk collider at the same XZ. Report endpoints, total drop, distance and signed changes over relevant 10, 25 or 50 m intervals. Identify interpolation. A shorter sampling step creates no extra source detail.

Compare level views from an eye height of 1.72 m. In builds with terrain mode, use Tab for uphill/downhill presets and G to follow the collider. Free flight can hide a descent. Show the true-scale section and label any exaggerated diagnostic. Keep model and collider at 1:1. Compare against another source and retain conflicting readings. Surface models can include roofs or canopy. Shared data ancestry weakens independent confirmation. Never infer depth from dark paint, a stain, a sign or an isolated photograph. Use scaled evidence for ditches, depressions, curbs and bumps. Preserve unknown depths as unknown.

## When objects look hollow or implausible

Check front, rear, both sides and overhead with production culling. Isolate missing faces, reversed winding, normals, materials, layer visibility and camera clipping before editing. Check shared edges, closed body panels, silhouette, wheel contact, sign direction and occlusion in the delivered buffer and Unity. Check outward orientation after reflected transforms. Preserve intended glass, openings and separate trim. Test roofs and rear walls against visible background landmarks.

For "this looks unrealistic", identify the smallest testable difference in silhouette, scale, spacing, finish, wear, grade or placement. Compare a matching real view. Fix the generator or authoritative input, rebuild and replay. Check adjacent objects for unintended changes. Keep subjective preferences scoped unless the owner makes them general.

Record an actionable entry in the cell review with observation, scope, expected outcome, source or pose, established cause, change, replay evidence and owner acceptance status. Route technical defects to the final checklist handoff. Do not open the historical journal here.

### Camera replay

Save XYZ, yaw, pitch, vertical FOV, frame dimensions, switch states and asset revision. For a photo fit use multiple stable landmarks, report residuals on held-out points and distinguish fitted poses from surveyed ones. Account for the final horizontal reflection in the district camera. Isolate suspected renderers from the same eye position, then compare the silhouette against all foreground geometry. A distant crown can appear only after the nearer one is removed. Recheck the projected frame, yard-level parallax and overhead registration. A rendered outline alone cannot prove a particular tree, species, trunk or garden boundary.
