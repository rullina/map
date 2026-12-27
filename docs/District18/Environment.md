# Tavda environment decision

**Keep one surveyed district. Prepare the physical shapes and editable parts in Blender now. Drive the Sun, seasonal state and fresh surface marks in Unity.** No paid package is required for the first scene. The June 2019 street, June 2024 yard and the 2026 lighting experiment must remain independent.

The owner's standard is street-level resemblance from multiple angles, including rear walls, yards, garden beds, vegetation and parked vehicles. The 3D atlas is an inspection tool. Its miniature roofs and game challenges carry no evidence weight.

## What is already working

Unity 6000.3.30f1, URP 17.3.0, Forward. Tab exposes 21 June, 20 September and 21 December 2026 with a local time slider. At 58.043420° N, 65.274283° E the scene uses +X east, +Y up and −Z north. The local offset is UTC+05 for these dates. The final screen reflection is a display correction. Do not mirror the solar vector again. [Grid and time](Research/E01.md) · [USNO equations](https://aa.usno.navy.mil/faq/sun_approx) · [NASA JPL checks](../../tools/District16/Solar/README.md)

| Lighting sample | Solar height in the replay | Approximate shadow of a 1 m post on level ground |
| --- | ---: | ---: |
| June 21 at 12:40 | 55.39° | 0.69 m |
| September 20 at 12:30 | 33.00° | 1.54 m |
| December 21 at 12:37 | 8.52° | 6.67 m |

Length uses 1 / tan(elevation). The [Unity replay](captures/fire59.txt) verified six directions, no direct sunlight below the geometric horizon and a byte-identical return to the opening PNG. All 24 independent JPL samples passed with maximum absolute errors of 0.00579° azimuth and 0.00628° elevation. The sky and intensities are art-directed. Atmospheric refraction, cloud simulation and moonlight remain outside this calculation. Do not infer the time of the original photograph from the simulated light. [Night lighting](Research/E02.md)

## Alternatives on the same street

| Approach | Benefit | Failure to watch | Decision |
| --- | --- | --- | --- |
| Independent summer, autumn and winter model sets | Precise control over heavily changed silhouettes | Copies of unchanged walls, roads, seams and collision drift apart | Reserve full swaps for a genuinely different object or a dated structural change |
| One model, tint and wetness controls only | Small initial scope, easy rollback | A color shift leaves summer leaves on deciduous trees and cannot create drifts, tracks or roof shelter | Useful for early lighting and color tests |
| Shared fixed ground and structures, tagged parts, local weather masks | Keeps alignment and collider coverage while supporting real seasonal changes | Requires part classification before batching and visible winter branches | Recommended. Prove one yard and a crossing before expanding |

## Prepare while modeling

1. Keep source units in metres. Register each tree, car, gate, fence, garden patch, gutter, outfall and depression by stable ID with owner, date and confidence. Store original material and texture rights with the source. Give roof edges, overhangs and drainage outlets enough geometry to cast shelter. Leave unmeasured depths unknown.
2. Split persistent timber, major forks, fine twigs and leaf clusters. Mark deciduous, evergreen or unknown only from evidence. Keep the same identity across detail levels. Some cards paint twigs together with leaves. Check the bare silhouette before hiding them. Carry part roles through the exporter before combining materials. Separate standing crops from soil, paths, greenhouse frames and supports. [Vegetation and gardens](Research/E03.md)
3. Preserve measured ruts in the shared ground and collision model. Use separate linear masks for exposed earth, moisture retention, fixed wear and rain shelter. Keep UVs, alpha cutouts, normal orientation and world-space alignment under test. The approximately 20 m source grid cannot measure potholes. A finer lighting map does not increase elevation accuracy.

## Change during play

- **Autumn** uses separate cluster color and density variation per supported tree, fallen leaves near curbs and realistic crop states. The September record is a baseline, not a universal color target. [Local climate evidence](Research/E07.md)
- **Winter** uses world-space coverage, exposed-facing slope, overhead shelter and cleared areas. Author banks, plow piles and supported roof overhangs separately. Keep collision accurate where an obstruction affects access. Check the gate at 57 under both open sky and shelter. Physical drift heights remain unverified. [Gate evidence](Research/E09.md)
- **Tracks** use recent timestamped contacts and a small local coverage texture. One 1024² R8 surface over 16 m is 1 MiB before padding and mips. Test one print across each Q15–Q16–Q35 seam. Clear a strip, leave for a minute, then return. Require continuous remaining marks, no cleared marks restored and unchanged walking height. [Snow and footprints](Research/E04.md)
- **Mud** varies wet albedo and roughness before adding soft-earth marks. Water occupies a connected basin up to its spill height. Keep the top level, drain on an open slope and track ice separately. Let high friction, splash and fresh tyre response use the same contact state. Only add terrain deformation if a returning wheel must feel an earlier pass. [Drainage](Research/E05.md) · [Zavodskaya thaw test](Research/E10.md)

## Asset decision

1. Retain Forward and project shaders. No new purchase. Keep every dry comparison available. A single set of world coordinates avoids a second district load.
2. If moving storms become necessary, trial [Weather Maker](https://assetstore.unity.com/packages/tools/particles-effects/weather-maker-volumetric-clouds-and-weather-system-for-unity-60955) for the atmosphere in an isolated copy. Compare [Enviro 3](https://assetstore.unity.com/packages/tools/particles-effects/enviro-3-sky-and-weather-236601) if simulation calendars matter more. Vendor pages are compatibility leads. Neither package was installed or tested.
3. If flat prints fail at eye level, compare local displacement with [Weatherade](https://not-lonely.com/docs/weatherade/trace-mask-generator.html). Check receiver shaders and extra renders. Avoid adopting a deferred-only system on this Forward project. [Global Snow requirements](https://kronnect.com/docs/global-snow-urp/troubleshooting/) · [Candidate audit and objections](Research/E06.md)

Keep paid source packages in an access-controlled location covered by the actual license. Put version, integration code, configuration and reproducible tests in Git. Verify entitlement and seat conditions before importing. No commercial assets were requested for transfer or published.

## First acceptance trial

Lock the 57–59 camera, the roof, gate and two adjoining sidewalk crossings. Capture dry baseline, damp autumn, snow, thaw, night and restored dry views. Check one sheltered patch, every foliage LOD and the same collider hits. Compare frame time and additional memory against the dry desktop build. [Performance proposals](Research/E08.md) are targets pending a Player measurement. Roll back any changed dry view, broken shelter, traffic seam or collision mismatch. Use Astra High for the decision and Sol High for an isolated implementation.
