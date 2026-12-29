# Final checklist only

Open this file only during final acceptance or a requested final regression review. It is not a startup reading list or a CI input.

1. Record candidate revision, environment and scope. Replay every applicable existing ID before recording new defects. Include closed IDs. Mark unrelated ones N/A with a reason.
2. Fix returns at the source. Repeat the failing case and affected neighboring checks on the rebuilt candidate. Keep the same ID and original evidence.
3. Append new defects, even when fixed during this review. Give each a stable ID, affected revision, reproduction pose or command, expected and observed behavior, cause if known, fix, evidence and retest. Never replace prior history.
4. Append one dated result per ID or group with identical outcome. Use PASS, FAIL, BLOCKED or N/A. Identify pending evidence. Withhold sign-off on any applicable failure or missing check.

## Backfilled issues from earlier reviews

| ID | Symptom and cause | Replay and expected result |
|---|---|---|
| MAP-01 | Missing C# types, invalid members and URP references prevented startup. | Open TavdaMain in the pinned editor, Play, rebuild twice and launch a fresh Windows Player. Inspect logs and materials. |
| MAP-02 | A 1 km background chunk replaced the site. Rebuilding could obscure duplicate geometry. | Require one active Q01, 12 modules, no legacy chunks and one active school variant. |
| MAP-03 | The view was mirrored and horizontal movement was reversed. | Face north in Game and Player. East must be right. Verify A/D and mouse rotation against landmarks in both. |
| MAP-04 | A mask left 382.90 m of road axes bare. | Intersect all 12 axes with delivered surfaces. Require full coverage within validator tolerance. |
| MAP-05 | The entrance was 17.66 m from its mapped node. | Compare the generated door center with node 1754460608. Baseline error 0.09 m. |
| MAP-06 | Separate movement surfaces produced a 65 mm road step. | Test heights against the ground mesh, then cross the porch, street edges, field and slope with a capsule in both directions. |
| MAP-07 | The gate sign read backwards in the displayed frame. | Check the baked glyphs and read both lines from the street in Game and Player. See the sign pose in the field review. |
| MAP-08 | Unverified outbuildings and surface damage appeared factual. | Verify 40 owned footprints, no speculative sheds or excavations, and separately switchable illustrative cars and plants. |

Earlier evidence is in [Q01 review](Q01/REVIEW.md) and Atlas events E-01 through E-11.

## 2026-12-26 · Q01.10 · first review 5fe256f, integrated on d67e0dc · Unity 6000.3.30f1 / URP 17.3.0

- PASS MAP-01/02/04/05/08 for the tested cache, rebuilds, launch and scripted switches. See [field review](Q01/FIELD_REVIEW.md) and [geometry report](Q01/validation.txt).
- BLOCKED MAP-03 for current physical inputs and Player frame comparison. Earlier checks at 0c8ed0f are historical.
- BLOCKED MAP-06 for the complete route. Height comparisons and the changed Rabochaya crossing passed both ways. Other routes have historical evidence only.
- BLOCKED MAP-07 for Player lettering. Game and cache passed.

### New defects

| ID | Reproduction at 5fe256f | Cause and repair | Retest on Q01.10 |
|---|---|---|---|
| MAP-09 | View the upper rear school wall above the link from (-1210,43,-375) toward (-1217,42,-354), FOV 38°. Street and trees showed through a solid wall. | A hand-entered edge ran in reverse. Derive both upper faces from shared connector edges, facing out. | PASS. Wall hides the background and all four connector triangles face out. |
| MAP-10 | Enable illustrative details at parking view 9, (-1208,46,-287) toward (-1226,36,-321). Roofs and outer panels disappeared, exposing inner parts. | A reflected car basis inverted sides and caps. Reverse body loops only. | PASS. Six closed outward shells. Inspect each roof, side and end against the saved Game frame. |
| MAP-11 | Free flight over the school hid changes in elevation. Compare uphill and downhill travel on Narodnaya. | Add level presets, collider-following eye height and 50 m grade readings. | PASS in scripted Game checks. Manual G key pending. |

Use `python tools/verify.py --final` for the geometry portion only. This tests the rebuilt Unity buffers. Compare [matching Game frames](Q01/FIELD_REVIEW.md) separately. Final acceptance remains open.

## 2026-12-26 · Q01.15 · local integration from 8c99b0e · Unity 6000.3.30f1

- PASS MAP-02/08/09/10/11 for Play Mode rebuilds, single school, stable collision and vegetation switches, visible rear join, six earlier shells, opaque replacement silhouettes and scripted ground controls. See [review](District15/README.md) and the [rear wall](District15/captures/RearJoin.png).
- PASS MAP-04/05 for the regenerated Q01 road coverage and entrance alignment. Source geometry validation is distinct from visual acceptance.
- BLOCKED MAP-01/03/07 for a new standalone launch and physical inputs. Editor rebuilds, wall and sign inspection passed. The owner stopped new processes. [Gate sign](District15/captures/GateSign.png)
- BLOCKED MAP-06 for a full manual route. The combined district passed all 328 scripted crossover legs. The side approach to 35 Kalinina remains unresolved.

| ID | Reproduction | Cause and action | Retest |
|---|---|---|---|
| MAP-12 | Q01.14, Kirova 57–59, eye (−1134,38.719,−145), bearing 4°, pitch +5°, VFOV 45° | Seeded Q01 crowns looked like individual surveyed trees. Pin 24 strip keys and switch their triangles and trunk collisions together. | PASS for exact mask and rollback. BLOCKED for individual photo identity and more distant proxies. |
| MAP-13 | Q01.15 with 19 cells, way 132401373, crossing Q15/Q16 in both directions | The 12 m route extended 2.07 m past the loaded perimeter. Include Q35 and test the complete path. | PASS, zero failures among 328 legs. |
| MAP-14 | Q14/Q33, X −469, Z 89.747 to 94 | The Srednyaya centerline missed Q14 while its corridor overlapped it. The old 4.25282 m material discontinuity required clipping the road and shoulder before the border comparison. | PASS across all 38 joins. |
| MAP-15 | Q01.15, rear view from (−1125.6,38.53,−195.4) | T12 and T15 leaf-only studies were suspended above the surface. Isolate unsupported volumes in the explicitly labeled diagnostic state and exclude them from ordinary walking. | PASS for isolation and rollback, BLOCKED for ground supports and stem identity. |
| MAP-16 | Q06 approaches 274846137 and 274900707 | Six hits are stair risers. Six additional hits intersect the side fence, with no evidence for cutting an opening. | BLOCKED at 35 Kalinina. PASS for reproducing all 119 diagnostic predictions, including two retained detail contacts. |
| MAP-17 | Q01.15, Survey · Full district | Camera Y 1590 exceeded the 1500 m far range. Use Y 1400 and VFOV 54°. | PASS, [all 24 tiles visible](District15/captures/MergedDistrict.png). |

## 2026-12-27 · Q01.18 · c25ce93 with e555fe9

Windows desktop, Unity 6000.3.30f1 compiler and URP 17.3.0. See [closeout](District18/Closeout.md). Geometry checks ran with `python tools/verify.py --final`. The previous district Play run predates the interior merge.

- PASS MAP-04/05/09/10/14 for road coverage, 0.09 m door error, outward school faces, six closed outward car bodies and all 38 terrain joins. Combined Player visuals remain unverified.
- BLOCKED MAP-01/02/03/06/07/08/11/13/17 for fresh combined runtime checks. The editor and player C# configurations compile. The offline checks cover 40 footprints, the sign glyphs and 164 shared exits. They do not replay controls, the complete walking route, camera visibility or build startup.
- BLOCKED MAP-12/15/16 for individual foliage evidence, support geometry and fence contacts at 35 Kalinina. Retain the diagnostic states and collision holds.
- MAP-18 · K65 stopped the draft export at texture 607ceb49281719a368af424e. The packer assumed PNG. Preserve PNG for cutout albedo, allow verified JPEG on other channels and select the matching browser MIME type. PASS after re-export. All 14 models decoded offline, including 90,064 triangles at K65.
- MAP-19 · The 57 Kirova comparison implied two dates. Both images use June 2024. The labels now distinguish previous and detailed models. PASS for the saved camera pair and revised labels. Fence details at 59 remain interpretive.
- MAP-20 · At 7969e46, Q03 menu labels treated K and Z as part of a Kirova house number. Two Pushkina views and one Zavodskaya view were mislabeled. Decode both prefixes before the fallback. PASS offline for five sites and three controls with tools/District18/T6/check_fronts.py. The two new lines leave camera positions unchanged. In-game button inspection remains open.

## 2026-12-27 · [Combined Play Mode and Win64](District18/Desktop.md)

- PASS MAP-01/02/04/05/07/09/10/13/14/17. Two rebuilds, 12 Q01 modules, full road coverage, 0.09 m door error, readable gate sign, opaque rear join and six closed car bodies. All 328 legs passed. The district fits the survey view.
- PARTIAL MAP-03/06/08/11/12/15/16. Checked paired frames, 40 footprints, collision heights and downhill ground following. Physical keys, uninterrupted porch route, every illustrative toggle, individual foliage and 35 Kalinina contacts remain open.
- MAP-18/19/20. Keep the earlier export and dating checks. Both runtimes reported two Pushkina entries and one Zavodskaya entry. Physical menu clicks remain open.
- MAP-21. Editor import warned about 143 Q06 mesh names. Pair each file with its embedded mesh name and move its original meta file too. Keep the staging script consistent. PASS on reimport, GUIDs unchanged and no console warnings.
- MAP-22. Two browser tests assumed five seeded items and an empty Q07. Compare against the fixture count and use a genuine unused cell for the empty-record case. PASS 28/28 on desktop.
- MAP-23. Clean Windows compilation failed with CS0103 for ScreenCapture. Editor tooling supplied the module transitively. Declare com.unity.modules.screencapture in the base manifest. PASS with the base manifest and no editor automation dependency.
- MAP-24. A frame-count loop could finish before asynchronous PNG output. Capture synchronously at end of frame after splash, check pixels and save. A hidden window still produced black. The identical executable passed in a normal window with HUD and a populated 1600 × 900 frame. Keep the blank-frame failure and require a visible player for this check.
- MAP-25. A03's 0.1 m slider step missed exact route endpoints. Allow fractional endpoints, clamp distance and press End on each route in Chrome. PASS at 182.41 m and 319.09 m.
- MAP-26. E16 allowed freezing an empty basin. Disable the action at zero volume, then check that reset re-enables it. PASS for freeze, thaw, drainage and reset in Chrome.
- MAP-27. The live snapshot rejected Q03, Q04 and Q06 because they cited a Q01 document. Keep evidence under its owning cell. Validate every checked-in record and run the snapshot against committed files before publication.

## 2026-12-27 · District 19 · cfc1ff6

Unity 6000.3.30f1, URP 17.3.0, D3D11, Windows x64, two job workers. [Desktop evidence](District19/Desktop.md) · [35 paired views](District19/frames.json) · [Physical review pending](NEXT.md).

- PASS MAP-01/02/04/05/07/09/10/13/14/17. Two Play Mode rebuilds each matched 3,688 collider heights and 112,406 triangles. One Q01, 12 modules, 12 covered axes, 0.09 m door offset, 38 terrain joins and 328 traversal legs with zero failures. Both sign lines read in order. The rear wall is opaque. The six closed vehicle shells retain their roofs and side panels. The survey view includes all 24 cells.
- PASS MAP-08/11 for 40 footprints, scripted switches, three terrain presets and recovery to flight. The physical G key and the apparent grade still need a human check.
- BLOCKED MAP-03/06 for physical movement and the complete porch, street, field and slope route. The automated controller crossed Q01/Q06 both ways. Two 293.08 m school traversals checked eight faces and four blocked approaches each. These runs end outside.
- BLOCKED MAP-12/15/16 for individual stem and crown evidence, supports for T12 and T15, and the side fence at 35 Kalinina. Preserve the separate mask, diagnostics and held geometry.
- PASS MAP-18/19/20/21. Desktop Chrome opened all 29 model payloads. The two 57 Kirova views retain June 2024. Both Unity runs checked two Pushkina labels and one Zavodskaya label. The Q06 mesh-name warning did not return.
- PASS MAP-22/23/24/25/26/27. 28 Chromium import checks and four live snapshot tests passed. The standalone build used the repository manifest. Both visible Player runs saved a nonblank 1600 × 900 framebuffer. Chrome reached the 182.41 m and 319.09 m endpoints and disabled freezing at zero volume.

### Defects reproduced and fixed

- PASS MAP-28. At c363568, start a cold Editor at 59 Kirova, sample six light settings and restore. The pose matched while 7,903 pane pixels differed. Synchronous compilation alone at 807a256 left 7,901 changed pixels. Using a uniform in one shader program removed the separate pane variant. The first and restored PNGs now match byte for byte in each runtime. The test fails on drift.
- PASS MAP-29. The first District 19 captures of 63–67 Kirova showed abrupt grass edges and old driveway wear. Match the leading 51 and 408 triangles at 65 and 67 to district grass without the old wear mask. Taper the street edge at 63. Both runtimes loaded the grouped edition and restored adjacent lots. The shoulder and yard edges still need review in motion.
- PASS MAP-30. The 244-face source solid at [22 Lenina](District19/Q20/review.md) omitted four low braces seen from the rear landing. Copy the 96 original support faces into the same collision batch after verifying both inputs. Require four upward hits from Y 21, each 1.371 ± 0.006 m, and no stale hits when switched off. Both runtimes passed.
- PASS MAP-31. The [53 Kirova](District19/K53/review.md) east gatepost let a horizontal probe through a 5 mm slit. Move four collider vertices 10 mm inside the post. The model and camera stay fixed. Both runtimes detected the post and released it on switching.
- PASS MAP-32. At c363568 the inspection sheet still recorded manifest 494dea92 after the Q20 correction changed it to 139a6d44. Regenerate with tools/District19/Walkthrough/parcels.py --update. The same 26 menu entries now match. Final verification checks the projection, local evidence links and route data.

## 2026-12-27 · District 20 candidate

- MAP-33. Project two supported footprints across the missing Q13 corner at (−469, 94). The former controller could cut the corner. Check the intermediate cell crossed by each resolved step. The offline walk suite passed on the projected floor, including held input and retreat. [Native replay pending](District20/RIM/README.md).
- MAP-34. The previous full-district survey clipped Q32 south. Center the overhead view at Z −356 and expand the vertical field to 62°. Preserve the minimum horizontal field on narrow desktop windows. Both C# targets compiled. The native review now checks every floor-bounds corner in the viewport.
- MAP-35. Opaque school crowns produced angular silhouettes in the first visual comparison. Replace the opaque clusters with attached twig and cutout layers. Offline checks covered the 32 stems, both material bindings and all 170,112 canopy triangles. The desktop comparison rendered the same tree before and after. Verify leaf shadows and both renderers through parcel swaps in Unity.
- MAP-36. After adding the six vehicle shells, the entrance check rejected the changed collider selector. Pin both valid helper and loader combinations and reject crossed profiles. The existing and new negative controls passed. All six original car colliders remained byte-identical.

- MAP-37. Ground following and its 50 m grade preview accepted both ends of a segment crossing unloaded Q13. Step 0.2 m southeast from XZ (−469.1, 93.95) or look southeast from (−490, 90). Check the intervening cell for both G operations. Preserve valid steps from (−440, 90), direct placement and free flight. Both segment directions passed the projected-floor replay. Native review also checks retreat.
- MAP-38. A 4:3 desktop widened the 1600 × 900 survey capture to 65.28° before rendering. Select the survey at the capture aspect and require 62° plus full coverage before saving. Keep adaptive framing in interactive mode. Both assemblies compiled. Compare native captures on the target machine.
- MAP-39. The pale front lamps merged into the body in the desktop comparison. Separate dark seals and reflector bowls improved contrast. Check the amber corners for inverted faces as well as shell closure. All 24 projected lamp views cleared the body. The revised canopy material receipt initially omitted Unity defaults for sparse fields. Recompute the binding after expanding defaults and require all 116 shapes to pass.

## 2026-12-29 · District 20 · f902f12 · Unity 6000.3.30f1, Windows x64, D3D11

[Native results and limits](District20/README.md) · [Merged changes](https://github.com/rullina/map/pull/48) · [Physical input](https://github.com/rullina/map/issues/46).

- PASS MAP-01/02/04/05/07/08/09/10/11/13/14/17 for the automated geometry, selection and rendering cases. The fresh checkout passed the final suite. Both runtimes rendered the school lettering in order, the closed rear wall and the six cars. The grade camera followed the floor. The incomplete Q13 shoulder remains outside the floor.
- BLOCKED MAP-03/06 for the complete physical route and horizontal input. Two scripted Q01/Q06 crossings and four retreat cases passed in each runtime. BLOCKED MAP-12/15/16 for individual tree evidence, missing supports and fence extent. No change to their holds.
- N/A MAP-18/19/25/26 for this runtime change. The separate model pack and historical interactive experiments were not republished. PASS MAP-20/21/22/23/24/27 automated checks on labels, startup, import, compilation, visible HUD and cell references. A hidden Player reproduced a blank framebuffer. The same executable passed in a normal interactive window.
- PASS MAP-28/29/30/31/32 after the cold-start correction below. Restored images match within each runtime. The 26 inspections switched, restored and retained collision controls. The parcel and evidence checks passed.
- PASS MAP-33/34/35/36/37/38/39. Play Mode and Windows passed the Q13 corner, both grade controls, rim retreats, full-district framing and canopy switches. The school gate and parking checks passed. Layered crowns cast visible shadows. Distant trees still have faceted silhouettes.

### New review findings

- PASS MAP-40. At 5e25d76 a cold Editor replay changed 63,845 pixels on adjacent houses after restoration. A warm replay hid the failure. Three consecutive renders of a fixed camera before any date or daylight change differed on the first draw only. Complete one Editor-only readback before the measured sequence. With a cold project shader cache at f902f12 the exact opening/restored check passed. The underlying renderer mechanism remains unconfirmed.
- PASS MAP-41. At 5e25d76 the school entrance verifier rejected the render index allocation merged in #50. Pin each reviewed placement through mesh allocation, keeping the private collider checks. Reject shifted origin, forced 16-bit indices and mismatched helper/loader combinations. All 12 controls passed.
- PASS MAP-42. A fresh Windows checkout at 0d725a8 converted generated canopy metadata to CRLF. The byte check rejected School-canopy.bytes.meta. Pin LF for both canopy metadata files. A new checkout at f902f12 passed the unchanged byte check and full offline suite.

## 2026-12-29 · ГПКиО and улица Ленина · Unity 6000.3.30f1 · Windows x64 D3D11

Runtime `3937cbc`, review tools `4ac4076`. [Sources, replay and limits](Park/Trees.md). Scope covers foliage, camera presets and the desktop plan.

- PASS MAP-01/02/04/05/07/08/09/10/11/13/14/17/20/21/22/23/24/27. A clean checkout passed the repeated offline build and final suite. Line endings alone changed in three regenerated Q01 files. Play Mode and the separate visible Player passed startup, HUD in the Player, signs, 25 cells and 213 cameras. The existing 48 and 585 signs are readable after the final display reflection. No UV change.
- BLOCKED MAP-03/06. Automated ground checks passed, including 171 shared exits, 513 footprints and two physical legs per runtime. The Editor covered 82,080 traversal steps without a failure. This does not close [physical input and focus recovery](https://github.com/rullina/map/issues/46) or confirm shop stair access.
- BLOCKED MAP-12/15/16. Prior Q01 and Q06 holds remain. The 18 new placements are explicitly illustrative, grounded within 1 mm and excluded from collision. Species, root locations and tree counts lack field measurements.
- N/A MAP-18/19/25/26. No changes to the external model pack or historical experiments.
- PASS MAP-28/29/30/31/32/33/34/35/36/37/38/39/40/41/42. Coverage includes 26 parcel switches, 105 room visits, the Q13 corner, grade checks, four retreats per runtime, restored frames, school and car checks and LF-sensitive canopy regeneration. The park seam passed both ways. All seven park and street views matched across runtimes. Atlas Q01.22 passed all six selected desktop exports.
- PASS MAP-43. During preparation of `3937cbc` the first park bake had 12 back-facing triangles on fluted trunk caps. A perimeter fan crossed concave edges. Fan from the stem axis, duplicate cap UVs and test each face against its vertex normals. Rebuild with `python -B tools/Park/trees.py`. The 247,760 faces passed. Flipping one face per batch and collapsing one UV triangle per textured batch rejected all five controls. The mesh regenerated byte for byte.

## 2026-12-29 · 48, улица Ленина · Unity 6000.3.30f1 · Windows x64 D3D11

Runtime `2d7e541` with tool and Atlas checks at `f365b44`. The desktop replay uses a selected parcel. It leaves the rest of the district walk contract in force.

- PASS MAP-01/02/04/05/07/08/09/10/11/13/14/17/20/21/22/23/24/27. Final offline suite on a new checkout, all 213 views, both visibility controls, the seven park and shop frame pairs and six selected Atlas exports passed. Three Q01 files showed only working-tree newline changes.
- BLOCKED MAP-03/06/12/15/16 for full physical input, field validation of trees, missing support evidence and fence extent. N/A MAP-18/19/25/26. No separate model pack or historical experiments changed.
- PASS MAP-28/29/30/31/32/33/34/35/36/37/38/39/40/41/42/43. Both runtimes verified 26 inspections, 105 interiors, edge retreats, school contacts, automatic restoration and park views. Replayed 87 walk assertions and 1,803 projected-floor assertions. Play Mode retained 82,080 terrain steps with zero failures. All three park tree material groups and the byte regeneration check passed.
- PASS MAP-44. At `8e3925f` inspect Q16-128848227 and approach from eye (−617.17909, 24.30186, −681.27498) at yaw −16.9982°, 1.65 m/s and 60 Hz. The controller reverted eight times near the fourth step and stopped after 1.898 m. Retreat and the same leg with the parcel off passed. Step four is 0.606 m above the weld. Checking only the 0.55 m district limit rejected supported movement. Require a local, upward-facing tread or landing hit to accept the extra height on the selected solid. The retained [replay from the street](Park/Trees.md) climbed all eight steps, hit the closed door and descended in both Play Mode and Win64. Hidden and wrong parcels, risers, roof, lateral bounds and unsupported heights were rejected offline.

## 2026-12-29 · улица Ленина and ГПКиО · de4a30e · Unity 6000.3.30f1 · Windows x64 D3D11

- PASS MAP-01/02/04/05/07/08/09/10/11/13/14/17/20/21/22/23/24/27. The final offline suite passed on the integrated branch. Both desktop locales exported three cell selections apiece. Checked the two current game links after #60, 17 records, the entrance plan, street profile and 28 Chromium progress cases. Four working files matched Git after newline normalization.
- BLOCKED MAP-03/06/12/15/16 for full physical input and focus recovery [#46](https://github.com/rullina/map/issues/46), field measurements, individual tree evidence, support evidence and fence limits. N/A MAP-18/19/25/26. No separate property handoff or earlier experiment was rerun. Scripted tests do not establish owner acceptance.
- PASS MAP-28/29/30/31/32/33/34/35/36/37/38/39/40/41/42/43/44. Play Mode covered 25 cells, 213 views, 342 legs, 82,080 steps and zero traversal failures. Both runtimes passed the 171 exits, 513 footprints, four edge retreats, school contacts, 26 inspections, 105 interiors, park controls, recovery and eight stairs in both directions at 48, улица Ленина. The seven street and park views and three new entrance pairs matched byte for byte at 1600 × 900. Across the original 42 pairs, 34 were byte-identical. Both processes exited with code 0.
- PASS MAP-45. At `c987fce` inspect the flare in ParkEast and ParkWest. Three trunks wrapped the dark base up the trunk. Fourteen roadside stems used normals that missed the basal slope. Limit the V repeat and use local ring normals. The median ring 1–2 normal angle fell from 23.45° to 8.79°. All 18 trees retain their positions, all four alley trees are byte-identical and 2,618 vertex records changed.
- PASS MAP-46. At `7a1e16c` the 83 inner rosettes had no ties, two backs missed boards by up to 17.9 mm and the roadside rail intruded on the crossing apron. Add short ties, align the uprights and set the first posts back. `tools/Park/test_entrance_supports.py` rejected all three old cases. It now finds 166 ring contacts, 28 board bearings and 232.9 mm minimum clearance for 319 rail parts.
- PASS MAP-47. At `932b667` the kerb was visual only. Test a crossing 6.9 m west of the opening axis and another through its centre. Build two closed strips with eight ramp intervals. At 60 Hz W6.9 logged four crest contacts per direction and 0.1472 m peak lift. W0 logged zero contacts and zero lift both ways. `tools/Park/test_kerb.py` and `test_wheel.py` checked a 4.8 m clear opening, less than 5 mm roof error and 36 rigid disk profiles. These are estimates. No driving or ditch test is implied.
- PASS MAP-48. At `0b68427` the terminal rail feet above the west landing of Q16-128848227 ended at Y 24.018 m above the slab at 23.953 m. Move 30 foot vertices to 23.940 m and correct 20 UV values in the guarded conversion. Both posts now enter the deck by 13 mm. The slab, stair collider and 28 adjacent supports remain unchanged. The old gap, an open side, an off-deck foot and a stale input are rejected.
- PASS MAP-49. `tools/District16/check_parcels.py` stopped at Q16 after the park ground change in `e8c30d8`. Both stored ground hashes still identified the pre-park files. Verified those against the parent commit and the regenerated baseline, then pinned the current Q16 and Q17 ground. The full parcel check now runs under `--final`. Rebuilt both inspection sheets. Only the manifest digest changed in the District 19 template.
- PASS MAP-50. At `0b68427` the last white stripe corner projected to x −24.7 px in Entrance/Crossing at 1600 × 900. Keep the viewing direction and single reflection, increase replay-only vertical FOV from 49° to 53°. All 15 bars now fit. All 15 distinct spans were visible on row 560 of the Win64 frame.
- PASS MAP-51. The U01 and projected-floor fixtures shared a study double missing the new SupportedHeight method. U01 stopped at CS1061 after the kerb integration. Supply separate study height and controller contact values. Reject unsupported starts and accept a 14 cm step. 89 offline movement and 1,803 projected-floor assertions passed.

## 2026-12-29 · улица Ленина and ГПКиО · a8ec221 · Unity 6000.3.30f1 · Windows x64 D3D11

- PASS MAP-01/02/04/05/07/08/09/10/11/13/14/17/20/21/22/23/24/27. Ran the final offline suite, checked 21 Atlas records in both languages, two game links, all six selected-cell downloads and the park plan. The four regenerated Q01 files match the working tree after newline normalization.
- BLOCKED MAP-03/06/12/15/16 for physical controls and focus recovery [#46](https://github.com/rullina/map/issues/46), survey heights, hidden tree details, support evidence and fence limits. N/A MAP-18/19/25/26 for the separate property and historical studies. Scripted traversal does not establish owner acceptance.
- PASS MAP-28/29/30/31/32/33/34/35/36/37/38/39/40/41/42/43/44/45/46/47/48/49/50/51. Play Mode covered 25 cells, 213 views, 342 legs and 82,080 steps without a failed leg. Both runtimes checked 171 exits, 513 footprints, four edge retreats, vegetation switching and the stairs at 48, улица Ленина. Eight new Field and three Entrance views matched byte for byte across Play Mode and Win64 at 1600 × 900. Of the 42 original views, 33 matched byte for byte. Both processes exited with code 0. U01 passed 89 assertions and RIM passed 1,803.
- PASS MAP-52. On f82f279 sample both edges of the kerb in `tools/Park/test_kerb.py`. The flat collider missed the visible bevel by up to 4.40 mm. Follow both 7 × 3.4 mm bevels and admit their ramp normals on this collider only. The new closed surface has 360 vertices and 712 faces. Maximum error is 1.001 mm at the visual joints. The opening remains clear for 4.8 m. All 36 rigid disk cases passed across three radii.
- PASS MAP-53. During integration on f82f279, W2 and W3 regrowth intersected the inner cut faces. Set head bearings to 170° and 185°. `tools/Park/test_pollards.py` checks 13 heads and 21 stubs. All 221 top points are covered, 303 joint samples are embedded and all 156 inner and 147 side probes are clear.
- PASS MAP-54. In Field/Roots at f12f01b the 70 root flares ended abruptly on bare grass texture. Add 485 tufts to the mapped grass at their edges. `tools/Park/fringe.py` rejects unsupported blades, wrong grade and road placement. The integrated buffer retains 218 path tufts for 703 total. Checked the same pose after rebuilding. Root silhouettes still show facets at close range.
- PASS MAP-55. On f82f279 the isolated Field Atlas progress test aborted before showing records because the Q32 change read DISTRICT.buildings.length without a district in the test context. Supply a synthetic count and assert the rendered text in `node tools/District19/Ledger/test_progress.cjs`. Filters pass at 6, 8, 24, 25 and 26 inspections. All 28 desktop import cases passed separately. No district geometry changed.

## 2026-12-29 · ГПКиО forks and surface trials · a1ddad2 · Unity 6000.3.30f1 · Windows x64 D3D11

- PASS MAP-01/02/04/05/07/08/09/10/11/13/14/17/20/21/22/23/24/27. The final offline suite, tree materials and parcel checks passed. Both desktop locales match the source records and selected exports. The regenerated Q01 inputs match after newline normalization.
- BLOCKED MAP-03/06/12/15/16 for physical controls and focus recovery [#46](https://github.com/rullina/map/issues/46), field levels, precise tree shapes, supports and fence limits. N/A MAP-18/19/25/26 for separate property and historical studies. No owner acceptance implied.
- PASS MAP-28/29/30/31/32/33/34/35/36/37/38/39/40/41/42/43/44/45/46/47/48/49/50/51/52/53/54/55. Play Mode covered 25 cells, 213 views, 342 legs and 82,080 steps with zero traversal failures. Editor and Win64 Player passed 171 exits, 513 footprints, four retreats, school contacts, park switching and the eight steps at 48, улица Ленина. Both exited 0. All 8 Field and 3 Entrance pairs match byte for byte. 34 of 42 Review pairs match, with 421 differing pixels across the rest at 1600 × 900. Retained all 70 root flares, 703 tufts, 13 heads and 21 stubs. Repeated 36 disk sections, three collider controls and 28 progress cases.
- PASS MAP-56. At 1548b46 compare stem and limb triangles of B2, B3 and E2. Four limbs emerged through another leader of the same tree. A trial changing wood alone detached three B2/B3 shoots from their own limbs. Steer the inner curve before growing shoots. `tools/Park/test_clearance.py` replays 122 limb and 732 secondary shoot comparisons. Only the two concealed contacts at the E2 fork remain. All 1,938 shoots contact their parents. Inspect Field/Crotch, Pale, Frontage and RowWest in both runtimes. Adjacent and concealed geometry still requires real photographs.
- PASS MAP-57. At 1548b46 swap probe rows with equal nominal drops on the two Q17 bands. The viewer accepted them because the mesh hash alone was unchanged. Replay the pinned five-file export and verify all provided inputs before rendering. `tools/Park/Tracks/test_trial_validation.py` checks stale probes, sidecars and depth controls in 11 cases. The original five trial tests, six finite contact tests and six drainage tests pass.

## 2026-12-29 · ГПКиО street trees and drive trial · 1aeb7d8 · Unity 6000.3.30f1 · Windows x64 D3D11

- PASS MAP-01/02/04/05/07/08/09/10/11/13/14/17/20/21/22/23/24/27. Rebuilt the District 20 route sheet for the changed bootstrap fingerprint. The two Q01 bakes, final offline checks, property ledger and 28 import cases passed. Both Atlas locales exported three selections matching the Q01.27 inputs. Four generated text files differed only by line endings and match the checkout after normalization.
- BLOCKED MAP-03/06/12/15/16. Manual input and focus review [#46](https://github.com/rullina/map/issues/46), measured street damage and levels, tree identification, fence limits and supports remain open. N/A MAP-18/19/25/26 for unrelated properties and historical reconstructions. No owner acceptance implied.
- PASS MAP-28/29/30/31/32/33/34/35/36/37/38/39/40/41/42/43/44/45/46/47/48/49/50/51/52/53/54/55. Editor Play Mode covered 25 cells, 213 views, 342 legs and 82,080 steps with zero traversal failures. Two Editor school probes passed. Both runtimes checked 171 shared exits, 513 footprints, four retreats, school contacts, the vegetation switch and shop steps at 48, улица Ленина. All 8 Field and 3 Entrance pairs matched byte for byte. 32 of 42 Review pairs matched byte for byte. Across the other ten, 345 pixels differed at 1600 × 900. The 36 disk sections and three kerb collider controls passed.
- PASS MAP-56/57. Rechecked the three forks, 122 limb and 732 shoot comparisons, all 1,938 parent contacts, 153 pairs of trees and both Q17 bands. No wood intersections between trees. The two concealed E2 contacts within the tree remain. All 28 Tracks tests passed, including rejection of swapped equal-drop samples.
- PASS MAP-58. At ad315e8 run `-verifyTraction`. The 170-tick reverse approach crossed the playable limit at z = −9 m, placing the rear wheels on the exit taper. The stop check failed. Run 100 reverse ticks and 170 forward ticks on separate flat starts, require a speed of at least 2 m/s and test the shared boundary on every step. At 1aeb7d8 both directions stopped within 0.30 m without leaving the lane. No wheel force or stop tolerance was changed.
- PASS MAP-59. At ad315e8 the 13 mm launch transient exceeded the bowl threshold even on flat ground. Measure both extension and compression within 0.6 m of the front axle crossing. The 50 mm bowl yielded 8.1 and 10.7 mm respectively. Both controls stayed below 1 mm. The independent trace checker rejects false launch peaks, the old 1.68 m bypass origin and reordered or incomplete holds. All 19 synthetic cases and 740 actual samples passed.
- PASS MAP-60. In a 1600 × 900 drive screenshot from ad315e8, the last hint wrapped below the bottom strip. Give each group a column and disable label wrapping. At 1aeb7d8 check all seven Win64 frames for F7 / Esc and the adjacent reset hint. A held movement key during return now gets a release prompt. Its physical replay remains part of #46.
- PASS MAP-61. After an early Editor memory failure, keep native runs serial with adequate memory. Intermediate 754ae1f and d6ed265 trials wrote PASS but failed to exit promptly. Neither run counts as acceptance. The diagnostic now completes scene unloading before requesting exit, sets run-in-background during the check and traces the shutdown events. On application shutdown do not start another scene unload from OnDestroy. Two consecutive 1aeb7d8 Player processes recorded scene release, PASS and quitting, then exited 0 on their own. The normal district Player and Editor also exited 0. The earlier stall was reproducible, but its underlying cause was not isolated.
- PASS locally MAP-62. [Atlas run 97](https://github.com/rullina/map/actions/runs/52582970145/job/162704402728) at 3503821 failed while cloning the disposable local origin for w12, before the Q01 assembly command. The test hid Git stderr, so exit 128 does not identify a specific cause. Its workers could still be pushing objects during another local clone. Complete all 11 checkouts before any claims. Keep five concurrent workers, ten distinct successful cells and one rejected duplicate Q02. Expose Git setup diagnostics. Three consecutive local suites passed, and Q01 assembled 101,284 exterior triangles. Require a fresh hosted run before merge.
