# School No. 1, Tavda · Independent Q01 review

[Street grades](RELIEF.md) · [Q01.10 Unity evidence and crossing update](FIELD_REVIEW.md) · Earlier Blender comparisons below.

**Before corrections.** The draft offered a geographic base. Launch was blocked by game script compilation failures and a mask removing school roads without adequate replacements. Accurate OSM exterior walls established neither entrance positions, heights nor street appearance.

[Atlas](../ATLAS.md) · [Sources](SOURCES.md)

## Original and revised geometry

Blender renders. Check Unity import, lighting and materials separately. Original views show extracted modules. Exclude gaps outside the site from evaluation.

| Original archive | Clean Q01 |
|---|---|
| ![Archive overhead](../views/old_top.webp) | ![Q01 overhead](../views/fresh_top.webp) |
| ![Archive yard](../views/old_bird.webp) | ![Q01 yard](../views/fresh_bird.webp) |
| ![Archive school](../views/old_eye.webp) | ![Q01 school](../views/fresh_eye.webp) |

| Criterion | Original draft | Evidence |
|---|---|---|
| Geography | Faithful vectors, limited absolute accuracy | All 40 exterior outlines in detailed OBJs matched JSON within 0.54 mm. Five approximate imagery discrepancies ranged from 1.6 to 13.1 m. |
| Recognition | Moderate overhead, weak street evidence | Recognizable school outline. Gym link, entrance and stadium needed revision. Original facade lacked support. Second pass found official photos. |
| Detail | Uneven | Windows, pipes and fences present. Key Pushkina and Kalinina segments missing. Speculative potholes and cars overstated certainty. |
| Technical readiness | Blocked | CS0246, CS0120, CS0139, incorrect renderer reference and mismatched road and ground geometry |

## Archive contents

Unity 6000.0.32f1, URP 17.0.3. `Assets/Scenes/TavdaMain.unity` has three roots, Main Camera, Directional Light and TavdaWorld. At Play, `TavdaWorldBootstrap.Start` calls `BuildFullStaticCity`. After terrain generation, TavdaQuarterManager reads the index and replaces the background inside active bounds. TavdaChunkManager streams surroundings. TavdaExportedLandmarkLoader creates permitted landmarks before HUD and camera setup. Editor menu under Tavda 3D.

The archive has 71 chunks, 7,277 buildings, 1,330 roads, 60 rail lines, 30 water features, 52 forest polygons and 6,730 fence records. The 376 background OBJs match the manifest, totaling 1,048,936 triangles versus 1,048,792 in the old plan. There are 594 sign records. Six anchors including Landmark_School1 and two Street_School1…Stop lie inside masked Q01. Archive counts exceed simultaneous visibility. Original Q01 has seven OBJs and 46,808 triangles. The ZIP lacks their generator. The 1,000-step master plan and old PASS records cannot establish a run of this version.

## Coordinates and registration

| Quantity | Value |
|---|---|
| XZ origin | WGS84 58.043420° N, 65.274283° E |
| Unit and axes | 1 m. +X east, −Z north, +Y up. OBJ reflects X and reverses winding. Q01M already uses Unity coordinates. |
| Formula | X = (λ − 65.274283) × 58918.784086. Z = (58.043420 − φ) × 111319.490793. Degrees, local spherical approximation with R = 6378137 m |
| Vertical | Project reference H = 44 + Y. PNG datum unknown |
| Background kilometer K | Chunk −2,−1. X −2000 to −1000, Z −1000 to 0. NW 58.0524032 / 65.2403380, SE 58.0434200 / 65.2573105 |
| Active Q01 | X [−1369, −1069), Z [−506, −206), 300 × 300 m, 9 ha. NW 58.0479655 / 65.2510476, SE 58.0452705 / 65.2561394 |
| School 291268462 | Q01 center (−1219, −356). Anchor G1 (−1218.94, 35.585, −356.83) lies 0.83 m from center. Area centroid (−1221.26, −353.08) lies about 3.69 m southwest. |

Recovered scale from school node deltas and checked remaining lines. No city rotation required. Search all files for crossings because neighboring chunks may hold long ways. K intersects 520 buildings (506 centers inside) and 121 roads or paths. A separate OSM export contained the same IDs. Maximum symmetric Hausdorff distance on complete polylines was below 0.008 m. Q01 has 42 outlines and 12 lines. Centers of 274846141 and 274846192 are outside. Coverage of building and highway ways gives no completeness guarantee for nodes, relations, yards or sheds. JSON rounding is roughly 1 cm. Spherical scale is approximate. Millimeter figures check source preservation.

**Independent check.** Estimated junction and crossing centers manually on the [World Imagery record](SOURCES.md), 1100 × 1058 pixels from upper left. EPSG:3857 X 7263652.434…7264309.219, Y 7976797.270…7977428.978. Convert back to WGS84 and apply the formula above. Source accuracy is 5 m. Blurred joins add several meters of center uncertainty.

| Control | ΔX m | ΔZ m | Plan distance m |
|---|---:|---:|---:|
| Kuybysheva × Rabochaya | −6.2 | −1.2 | 6.3 |
| Kuybysheva × Narodnaya | −0.8 | −1.4 | 1.6 |
| Pushkina × Rabochaya | −5.9 | −3.5 | 6.9 |
| Pushkina × Narodnaya | −10.9 | −7.3 | 13.1 |
| Rabochaya crossing | −6.1 | +0.1 | 6.1 |

Offsets equal imagery minus model. A westward trend exists, but a uniform shift worsens Kuybysheva × Narodnaya and breaks the background seam. Pushkina × Narodnaya widens with an angled approach. Seek independent imagery or ground controls. Seven checked Yandex pins in Q01 fall inside their polygons. No. 29 lies 22 m from the centroid within the long building. No. 27 lies about 2 m outside its outline. Never reposition buildings solely from pins.

### Separate capture comparison · Q01.6

Rechecked four intersections on WorldView-2 from 2021-04-15. Accuracy field 5 m. Visually extrapolated visible approaches. Indistinct dirt edges add several meters of center uncertainty. Tenths reflect calculation precision only.

| Control | WV03 2024-09-20 m | WV02 2021-04-15 m |
|---|---:|---:|
| Kuybysheva × Rabochaya | 6.3 | 0.4 |
| Kuybysheva × Narodnaya | 1.6 | 0.4 |
| Pushkina × Rabochaya | 6.9 | 1.2 |
| Pushkina × Narodnaya | 13.1 | 2.1 |
| Rabochaya crossing | 6.1 | Markings unclear |

WV02 centers lie closer to project nodes. At the wide dirt fork of Pushkina × Narodnaya, approach choice changes the apparent center. Preserve axes pending ground control or independently registered orthophotos. [WV02 readings and differences](visual_check_wayback.csv) · [Imagery log](SOURCES.md)

## Unity display · Q01.4

The owner confirmed the published views and reported a build mismatch. Compared view direction with Atlas axes and cache coordinates. North is −Z and east +X. In a north-facing Unity camera, screen right is −X, mirroring the uncorrected view. [Unity coordinates](https://docs.unity3d.com/6000.3/Documentation/Manual/QuaternionAndEulerRotationsInUnity.html)

Tested initial XYZ (−1150, 117, −222), target (−1228, 37, −361), vertical FOV 60°, 1344 × 814. From the left, Pushkina × Rabochaya and Pushkina × Narodnaya projected at 79.6% and 52.0%. After correction they fall at 20.4% and 48.0%, putting Rabochaya on the left as published.

The game camera flips the final color frame horizontally through URP 17.3.0 RenderGraph. Right mouse, A and D follow displayed movement. Both rebuild checks verify pass connection. Two Python runs preserved cache checksums and verified 40 outlines, 12 axes, 16,758 surface samples and 16 exits. At this stage live frames, compilation, Game and Player remained pending in Unity 6000.3.30f1.

### Opening frame · Q01.5

The owner’s frame confirmed mirroring with the gym on the left, red court right of the field and extra surroundings visible. Compared nine model markings with the 1344 × 814 overview. Used model geometry only for placement and read screen points manually.

New XYZ (−1150, 119, −220), target (−1228, 37, −361), vertical FOV 32.8°. After reflection correction, RMS discrepancy against the published overview fell from about 64 to 1–2 pixels. Other Tab views use scene camera FOV. Check color, lighting and marking readability in Unity. [Published view](../views/fresh_bird.webp)

<a id="проверка-в-редакторе-и-win64-player--q016"></a>
### Editor and Win64 Player verification · Q01.6

The owner tested `0c8ed0f9b4b612b38c5f19104cba1d563b0acfdb` in Unity **6000.3.30f1** (`2fdaaa454674`) with URP **17.3.0**. Results below come from the owner, who retains frames, logs and numeric Profiler data locally. [Tested revision](https://github.com/rullina/map/commit/0c8ed0f9b4b612b38c5f19104cba1d563b0acfdb)

| Check | Result |
|---|---|
| Win64 Player build | 0 errors, 0 warnings |
| Opening view | Game and Player PNGs matched byte for byte at 1344 × 814. Gym right, red court left of the field. |
| Controls | A/D verified in both. Right-button rotation recorded in Game and still pending in Player. |
| Unity rebuild | `Pass 1/2` and `Pass 2/2` passed |
| PhysX | Temporary capsule crossed porch, crossing, road edges, field and open slope |
| Sign | Mirrored entrance lettering |

### Entrance sign readability · Q01.8

The generator placed letters along −u for the original camera. Atlas orientation then mirrored both lines. School 1 (“ШКОЛА 1”) and 29 Pushkina (“ПУШКИНА 29”) now read along +u from the street. Winding keeps letter fronts street-facing. [Sign generator](../../tools/Q01/streetscape.py)

Offline projection checks every cell in both lines against cached triangles. It caught mirroring in 0c8ed0f and passed the new cache. Only `print_gold` changed among `q01_optional.bytes` materials. All 106,297 triangles, colliders and GUIDs were checked. Verify the sign in Game and Win64 Player, plus right-button rotation in Player. [Cache check](../../tools/Q01/validate.py)

The revised **Gate** (“У ворот”) view used Blender and Q01.8 cache at 1344 × 814. The camera moved slightly right of the game position to clear a post. XYZ (−1227.75, 37.719, −318.02), target (−1225.08, 38.889, −331.64), vertical FOV 60°. [Gate view](../views/fresh_eye.webp)

## Correction log

| Object | Evidence and change | Confidence |
|---|---|---|
| Pushkina 46033690, Kalinina 129876268 and 168349910 | Uncovered lengths were 297.78 of 312.71 m, 64.90 of 69.63 m and 17.76 of 17.76 m respectively. Restored all three centerlines. OSM unpaved, light overhead. | High continuity, medium material |
| Kuybysheva 129834803, Rabochaya 132737931, Kirova 245779802, Narodnaya 93323493 | Replaced uniform asphalt with sand on Kuybysheva and asphalt on Rabochaya and Kirova. Light dirt on Narodnaya is an overhead inference without a surface tag. Paths differ by width. | High tags, medium to low widths and shoulders |
| Rabochaya 1450316728, 1558035944 | Original OBJ put the crossing on Narodnaya. Moved markings to Rabochaya per imagery and OSM. Added roadside stop marker. Shelter unconfirmed. | High location, low sign and exact side |
| School 291268462 | Preserved 1,552.5 m² footprint. Split one tall concave roof volume into two-story hipped main building, annex, one-story link and two-story gym volume. Reconstructed main eaves about 7.7 m above entrance ground and ridge about 10 m. | High OSM outline and floors, medium roof type, low heights, windows and color |
| Entrance 1754460608, gate 2047562343 | Original door center offset 17.66 m. Entrance axis now crosses the node. Door projects 0.09 m. Gate approach 14.81 m. Added steps and canopy. Updated fence 93323430. Dimensions estimated. | High registration, low appearance |
| Sports yard QA1–QB2 | Terrain hid parts of the old field and strip. Rebuilt separate green field, red track and two red courts from overhead evidence. Field about 40 × 20 m. | Medium, illustrative markings |
| Residential area and vegetation | Kept 39 other footprints. Removed 33 speculative outbuildings from an interim version. Separate layer of 251 trees, seed 290924. Entrances, colors and fences partly speculative. | High outlines, low decoration, gates and species |
| Street | Toggle set B has six cars and two flower beds. Signs read School 1 (“ШКОЛА 1”) and 29 Pushkina (“ПУШКИНА 29”). Tonal wear replaced dark pothole marks. No inferred depths. | Temporary scale objects, illustrative text and typography |
| School follow-up | Yellow gable canopy, red door and call button from photos. Refined nets and field lighting. Added two independent [sections](INTERIOR.md). | Features better supported than placement. Classrooms hypothetical. |

Minimum plan distances from school outline to axes are Pushkina 32.29 m, Narodnaya 7.39 m, Kuybysheva 29.51 m, Rabochaya 72.22 m and sidewalk 130553494 17.49 m. Assuming 6 and 2 m widths gives about 29.3 and 16.5 m to Pushkina and sidewalk edges. Path 163764145 reaches the entrance. These minima exclude walking routes. Treat roads.csv widths as estimates.

## Terrain and technical status

Original PNG 512 × 512, project step 20.27 × 20.27 m. LoadImage with RGBA32 could lose 16-bit precision. At gridStep=2 the collider skipped alternate rows and columns while other heights used full-grid bilinear interpolation. Calculated clearance ranged from −0.44 to +0.59 m on asphalt and −0.41 to +0.94 m on sidewalks. Ground covered 65 of 588 track vertices. These estimates use original 16-bit data without assuming actual Unity decoding.

The clean project uses a padded 19 × 19 16-bit crop with unchanged spacing and row 0 north. Roads, courts and ground share clipping planes and one indexed MeshCollider of 349 vertices and 572 triangles. Removed the interim 6.5 cm step. Thin markings add no steps. After float32 rounding the maximum visible base surface and collider difference across 16,758 samples was 0.0142 mm. This measures internal consistency only. Real ground uncertainty is orders of magnitude larger.

Q01 elevations range from 73.23 to 81.00 m, dropping 7.77 m from near the south edge toward the north. K ranges from 54.20 to 83.00 m. On a 5 m grid the Copernicus DSM gives 72.95–85.10 m in Q01 with mean absolute model difference 1.05 m, versus 0.84 m in K. Vertical references may differ. No DSM correction applied. Over 10 m, modeled peak grades reach about 4.7% on Pushkina and Kuybysheva and 6.1% on Rabochaya. Asphalt heights, subsidence depths, drainage and ditches lack reliable evidence.

| Intersection | Project H m | DSM m |
|---|---:|---:|
| Pushkina × Rabochaya | 78.41 | 76.31 |
| Pushkina × Narodnaya | 80.00 | 81.19 |
| Kuybysheva × Rabochaya | 76.23 | 75.00 |
| Kuybysheva × Narodnaya | 78.38 | 76.85 |
| Kalinina × Narodnaya | 75.31 | 75.18 |

### Clean Q01 baseline

- Removed the old city generator dependency, masks, minimap, background build and 71 chunks. Corrected URP renderer GUID. The archive referenced missing TavdaTeleportPoint, accessed an instance field from a static method and had two continue statements outside loops. The controller now supplies the type. Old city components are excluded.
- [TavdaWorldBootstrap](../../Assets/Scripts/Tavda/TavdaWorldBootstrap.cs) loads one manifest at Play. The scene holds camera, light and entry point. Startup builds Q01M models. Five building groups, road, details, vegetation, ground, decoration and two sections give 12 modules. Old object removal and activation switching prevent duplicate drawing on rebuild.
- All alternatives total 106,297 triangles. Decorated exterior has 77,549 including 36,221 vegetation triangles. Compare Profiler frames with V on and off. Triangle counts cannot predict FPS. Collision inputs were checked separately.
- Two generator runs matched checksums. Checked [Python output](validation.txt). A C# reader loaded JSON, all 12 caches and the movement mesh. See [readback](readback.txt) and [height check](terrain_check.txt). Game code compiled outside the editor against UnityEngine 6000.0.32. At baseline Unity Editor, editor menu, PhysX, shaders, player build and performance still required Unity. [Browser check](browser_check.txt) used local HTTP.
- All nine school sectors had plan, overhead and elevation checks. None had systematic street coverage. Fragment photos cannot complete a sector. See [sectors.csv](sectors.csv). A is west on the left, 1 north at the top. K denotes original context excluded from the build.

## Seams and causes

Own north and west edges. Join continuous surfaces at boundaries. Building 274846171 belongs to Q01 by center with about 0.46 m² extending into Q02. Never trim or duplicate it. Axis exits number four north to Q06, six west to Q08, two south to Q02 and four east to Q04. See seams.csv and border_heights.csv. No ditch lines confirmed. Neighbors have only bounds and background, preventing continuous checks against active detailed cells.

The original description conflated the kilometer chunk and replacement area. Missing task history makes this a possible cause only. Source limits constrain heights, tree species and decoration. Compilation failures, missing road segments, incorrect north and mismatched terrain sampling were implementation errors. Preserve one origin, separate modules, ID checks and reproducible generation.

[Outlines](buildings.csv) · [Roads](roads.csv) · [Node heights](junctions.csv) · [Imagery comparison](visual_check.csv) · [Address checks](addresses.csv) · [Exits](seams.csv) · [Profiles](border_heights.csv)

### Stadium · Q01.9

[Updated school view](../views/fresh_bird.webp) · [Pitch and track](../views/fresh_sport.webp) · [Overhead](../views/fresh_top.webp)

The school photograph shows a red pitch surround, two running lanes, curved penalty areas, striped frames, tall screens and braced lights. Replaced the rectangular goal areas and plain frames, added lane lines, screen threads and light brackets. Estimated field proportions, 3 m goal openings and post spacing are modeling choices. Screen threads and painted bands are visual only. The terrain collider remains continuous. Real post spacing, individual trees, asphalt margins, drainage, accessibility ramp location and neighboring elevations remain unresolved.

The Q01.9 buffers contain 108,577 triangles across all alternatives and 79,829 on the decorated exterior. Both offline builds matched. [Validation](validation.txt) covers 40 footprints, 12 axes and both sign lines. [Terrain checks](terrain_check.txt) cover 17,010 samples and 16 exits. Blender 4.3.2 rendered the updated views directly from the caches with [render.py](../../tools/Q01/render.py). Interior and gate views retain their earlier geometry. No Q01.9 Unity run or complete street survey is recorded.

Reproduce with `blender -b -t 2 -P tools/Q01/render.py -- ../views` from the repository root. Cameras and framing are in the script. Use the result to review placement, not Unity shading or performance.

## Desktop render indices · 2026-12-28

The desktop loader now uses 16-bit indices for render meshes with at most 65,535 vertices. It keeps 32-bit indices for larger meshes and leaves the collider path unchanged.

On the 24-cell Build1 snapshot with runtime sources matching 92171e2, both the clean pair and the instrumented pair passed the Windows walk check. All 36 images matched byte for byte in each pair. Vertex, normal and triangle digests matched for 99 render meshes and 68 collision meshes. Narrowing 1,387,242 indices across 90 meshes reduced the raw index payload by 2,774,484 bytes. Unity reported 38,547,276 versus 36,752,440 bytes for the render meshes. These counters do not measure total game memory or frame rate.
