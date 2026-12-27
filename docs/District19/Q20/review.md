# Q20 · 22 Lenina · July 2026 exterior

27 December 2026 · District 19 candidate at `308c627be6149702612258d82ec5e3fb83acad2b`

**Use 129176850 alone for an opt-in Unity review.** Preserve the July placement, source GLBs and editable Blender file. [Importer settings](../../../tools/District19/Q20/pins.json) contain one additive Q20 entry. [Findings](findings.json) include full world XYZ, input hashes, the original 244-triangle collision bake and initial probes. The released 340-triangle solid has SHA-256 `558b9a14a4840f576baa8b21cfd8ed14ad9b8d135c3a0a98f152a76a9914dee2`. See the [joined district replay](../Desktop.md). Owner acceptance remains open.

Keep **129703800** inactive. This is 17, 9 January Street. Model16 Q20 `hold.json` records the separate 1.70 m estimated path 129101945 intersecting its wall by 46–91 mm across three tiles. That historical hold was not reassessed. No. 22 faces path **129101942**.

## What can stay

- Use scale 1 and yaw 0. Add `[-1471.1166063903172, 20.0, -952.1364771572015]` once in metres, X east, Y up, Z south. The eight-vertex mean matches the placement. Both exports fit Q20. Keep the single ground module, roads and walk. No proxy or prior parcel to replace.
- District16 built both files through District15 geometry in temporary storage. TVD1 matches imported triangles. Visual geometry has 128,200 triangles in 49 nodes, 17 opaque materials and 34 matching original maps. The five original solid nodes have 244 triangles in one collision batch. District 19 also copies four diagonal supports from the visual mesh into the same batch. The final solid has 340 triangles. Neither bake lost triangles. Minimum signed face-to-vertex normal dot exceeds 0.9999997. Keep backface culling, sRGB albedo and linear normals. Attach the solid once, with no automatic detail colliders.
- Minimum sampled plinth and perimeter embed is 0.395 and 0.389 m respectively. The wall clears the sidewalk by 2.001 m and balcony projections by 1.352 m. Solid clearance to roads and shoulders is at least 1.964 m. Apron and verge patches stop 42 mm short of hard surfaces. Only folded foliage crosses in plan, with 3.070 m minimum sampled vertex clearance on those triangles.
- Preserve eye and target. The front eye is 1.7199997060546863 m above the joined walk. All seven ground cameras are within 0.000001 m of 1.72 m. Use vertical FOV 64.19737972741585° with FollowGround false. At 16:9, the maximum absolute horizontal projection of the building is 1.131 at the default 46° and 0.765 at the source angle, where 1 is the frame edge. Match 1248 × 730 for direct preview comparisons.

## Replay in Editor and Windows Player

Use the world probes in [findings.json](findings.json). These are geometric predictions. Test with the district controller, height 1.80 m, radius 0.32 m, skin 0.03 m, step offset 0.25 m and slope limit 45°. Terrain-follow alone ignores parcel obstacles and stair tops.

1. Traverse routes 129101942 and 1583909851 both ways. The sidewalk rises 0.529 m eastward over 39.45 m. The rear service lane is level here. The east link is a test route across existing terrain, with maximum sampled grade 4.73%. Check the tree and lamp separately against their base probes. Their simplified colliders should disappear with the parcel.
2. From each rear approach, walk to the toe, climb to the landing, stop at the closed door and descend. Cast down from Y 21 at each tread XZ. Expect tops at Y 20.12, 20.24 and 20.36 m. The first physical rise is 120.305 mm from Y 19.999695. The visual apron sits 12 mm higher, so the first visible rise is about 108 mm. The next two rises are 120 mm. Do not compare controller feet on the stairs to terrain height alone.
3. Repeat at the edges. Both solid flights are 1.98 m wide. The lower two visible treads extend 70 and 40 mm farther per side. At `visual_only_edges` expect ground instead of a stair hit. Check lateral approaches and drops before gameplay use. The upper landing has a 360 mm side drop. The simplified closed shell stops a horizontal door ray at the wall, around 129 mm before the recessed panel.
4. At `canopy_probe_from`, look up to Y 22.82. The centerline avoids the side braces. The canopy face has no collider. Sampled central clearance is 2.46 m above the landing. Side braces begin about 0.895 m off center and descend to Y 21.966 near the wall. The integrated controller test casts upward from Y 21 against each side brace. Each ray must hit its active parcel once at 1.371 ± 0.006 m and miss it after deactivation. Check the adjacent walking line separately. Do not generalize center clearance to the full landing. Drain projections clear the two entry assemblies by at least 0.558 m.
5. Check both wall hits and an untouched neighbor with the study off, on, switched directly to another study, then off again. Confirm the joint renderer and collider reset, Player mesh cooking, lighting, rails and tree performance.

## Evidence and limits

Reviewed Model16 Q20's nine local CPU previews and two empty-terrain comparisons. The front and detail show one paneled and two open balconies. The rear, court and roof show two covered closed entries and an open recess. The east frame clips an eave tip. Thin railing continuity and straight grass transitions need runtime inspection. Photographic agreement remains unverified.

Source records in Model16 Q20 `evidence.md`, `inventory.csv` and `materials.md` link the 22 July 2026 Yandex Mirrors street run, 20 September 2024 WV03, 15 April 2021 WV02 and undated overhead observations. The five inherited road controls have 2.327 m RMS offset. The rear entries, elevations and roof details remain provisional. Yard planting and light positions need confirmation. No garden beds or parked vehicles are established. House, yard and garden reviews remain open separately.

Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/), [building](https://www.openstreetmap.org/way/129176850). Preserve Q20 terrain credits and source terms with any distribution. No provider imagery is included.
