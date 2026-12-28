# Five-cell preview · Q01.11

2026-12-26 · Local integration on cb40c4f · Unity 6000.3.30f1 · URP 17.3.0

Open Assets/Scenes/TavdaMain.unity and press Play. Tab opens the route list. Select **District · Overview** or one of the eight district routes. M switches between five cells and School No. 1 alone. G follows the ground at 1.72 m. Use right mouse and WASD to move. V toggles vegetation and B switches optional detail. I cycles the school studies. Review the district with all school sections closed.

![Unity district preview](captures/district.png)

For the current Kirova layer, updated counts and controls see [Q01.12](../Q02/INTEGRATION.md). The baseline evidence below refers to Q01.11.

## Integration

The [input revisions](district_inputs.json) freeze Q02 on Kirova, Q03 east along Kirova, Q04 east of school and Q06 north. Their reviews and setup notes describe the standalone inputs at handoff. This report supersedes earlier integration blockers for the specific tests below. Preserve independent survey concerns. [Q02](../Q02/SOURCES.md) · [Q03](../Q03/SOURCES.md) · [Q04](../Q04/SOURCES.md) · [Q06](../Q06/REVIEW.md) · [Q01](SOURCES.md)

- The three centerline gaps were Kirova 245779802 at Q02 (2.3014 mm), Pushkina 46033690 and northern Kalinina 168349910 at Q04 (2.821 and 2.132 mm). Retain full precision from Q02 strip.json and Q04 osm.json. Keep the Q06 tangent at the north edge. On northern Kalinina interpolate between X −1075.75 and −1070.25 to reach the eastern line. Preserve the southern branch's rounded start and tangent through X −1124 before returning to the eastern alignment at X −1110. These are modeling controls, without implied ground survey accuracy.
- Compare actual mesh cross sections too. Q01 lacked both 0.65 m shoulders on Kirova, totaling about 4.50 m along the oblique cut. Buffer the full approach before clipping. Match Narodnaya and Kuybysheva controls. Compare the base material and RGB across the entire common edge. Exclude elevated paint and cosmetic wheel wear, which still need a separate pass.
- Q02 includes the 48.59 m Uritskogo continuation to Zavodskaya and its corrected oblique shoulder. The Kirova strip and connector cover only part of Q02. Open grass outside the work area is provisional.
- Shared Terrarium samples use Q01 grid spacing, triangle diagonal and 44 m offset. Clip only the outer outline of the walk surface. Keep distinct visual layers and per-cell building ownership. The 450,000 m² floor has 1,366 vertices, 2,430 upward triangles and zero internal open edges. The largest rendered height discrepancy was 0.0051 mm. Maximum aggregate base-material disagreement on any 300 m border was 0.0451 mm. These are numerical consistency tests. Local terrain, ruts and potholes need field evidence.

![Uritskogo approach](captures/uritskogo.png)

## Replay

1. Run `python tools/verify.py` in a working copy with the Q01 requirements. After intentional geometry changes rebuild `python tools/district.py` before verification. The separate CSV preflight is `python .agents/skills/tavda-map/scripts/check_handoffs.py --handoffs docs Q01 Q02 Q03 Q04 Q06`. Use `python tools/assemble.py Q01 Q02 Q03 Q04 Q06 --out NEW_FOLDER` for an exterior export. The combined run produced 231,813 exterior triangles.
2. In Play Mode select **Tavda 3D → District - Check joins and both loading modes**. Check one school alone, then five cells, 198 unique building IDs and 29 modules. Q01 regenerated twice with 109,492 triangles and 2,494 collider height matches per pass. All 23 presets were visited. A 1.8 m CharacterController crossed 18 road or path exits 6 m each side, both ways, 8,640 steps. Zero failures. Worst horizontal endpoint miss 0.0001 m. First overview capture showed transient cyan while switching views. It did not recur in settled captures. Cause unconfirmed.
3. Standalone Windows x64 built with zero warnings and errors. Startup logged five cells, 198 building IDs and 29 modules. Physical input, the full Player route set, Profiler, painted markings, shared props, Q08 and visual acceptance remain open. This is an integration preview.

## Individual assets

Owner feedback on 2026-12-26 identified repeated house designs around Kirova 57 and 59. The street preview uses footprint-based geometry and illustrative details. Compare the [current street view](captures/kirova.png). Generic massing cannot pass [the individual asset requirements](../../.agents/skills/tavda-map/references/properties.md). Track every [building ID](properties.csv) separately. No property has owner approval.

The Q02 worker starts with 59 (274846205), then resolves 274846200 and 274846201, both tagged 57. Keep the two source outlines. Do not infer an extra house or transfer a nearby panorama label. Q03 starts at 274846219, Q04 at 274846138 and Q06 at 129126619. The lead starts with School No. 1 (291268462). Check current ownership before editing. Keep new Blender work separate from the playable baseline until the matching proxy can be removed exactly once and all views and collisions retested. Next review with Astra High or equivalent.

## Blender review package

The separate review folder contains the Kirova 59 candidate at a 2019 construction stage, an illustrative 35 Pushkina and the [school material study](../../tools/Q01/school_asset.py). Do not assume a 2024 roof condition from a 2019 view. A 2014/2019 cottage at 63 Kirova may also differ from the 2024 site. Match the target period before replacement. The school uses [Rough Plaster 03](https://polyhaven.com/a/rough_plaster_03) at 1.5 m and [Concrete Wall 007](https://polyhaven.com/a/concrete_wall_007) at 2.16 m under [CC0](https://polyhaven.com/license). The package includes texture credits, scales and model-specific limits. The school Blender script takes the unpacked School/materials directory and a new output folder as its two arguments.
