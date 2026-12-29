# Vehicle provenance

Base `92171e2e7e972a722d7db0bbd7ddc585fe150211`. Positions are exact stored Unity world origins in metres (east, up, south). Yaw is the stored Unity Y rotation in degrees. These values reproduce the previews. Image registration and pose estimates limit physical accuracy.

S24 is the 20 September 2024 Esri World Imagery capture (Vantor Vivid WV03) of School No. 1, 29 Pushkina, Q01/291268462. Two silhouettes lie west of the approach and four east, plus the disputed eastern edge candidate. Light and dark describe apparent tone. Paint hue, make, model, nose direction and parking duration are unknown. Yaw encodes an axis modulo 180°. Recognition confidence refers to the silhouette. One pixel per end gives about 0.63 m size and roughly 9° axis uncertainty. The gate fit shifts XZ by (+5.223464318298511, −0.06358275764620203) m. Five controls leave 0.84–9.29 m residuals against 5 m stated imagery accuracy. The common Y is modeled ground.

| Vehicle | Source, date and location | Appearance and uncertainty | Stored XYZ (m) | Yaw (°) | Current manifest |
|---|---|---|---|---:|---|
| V01-01 | S24, westmost | Light, medium. End blends with dirt. | (-1244.1000746967409, 35.999237048905165, -312.4784739941865) | -9.605940644737514 | Parking |
| V01-02 | S24, second west | Dark, medium-low. Tree shadow merges with east side. | (-1239.8496200498791, 35.999237048905165, -311.5620905662385) | -9.884878811983015 | Parking |
| V01-03 | S24, first east of path | Dark, medium-high. Isolated narrow outline, weak roof contrast. | (-1224.8387207410312, 35.999237048905165, -306.4587791104081) | -12.670753678322255 | Parking |
| V01-04 | S24, second east | Light, medium. Pale southern strip, unclear north end. | (-1217.3806739260956, 35.999237048905165, -304.420612468918) | -7.316076034259448 | Parking |
| V01-05 | S24, third east | Dark, medium. Immediately west of 06. | (-1212.545584253926, 35.999237048905165, -302.9828356214471) | -8.973295193905145 | Parking |
| V01-06 | S24, fourth east | Light, medium-high. Distinct roof and pale street end. | (-1209.4960015522076, 35.999237048905165, -301.6872558156722) | -9.39892915764717 | Parking |
| V01-07 | S24, east apron end | Dark, medium-high recognition. Nearly north–south. Grass and shoulder contacts on one side, prior estimated 36 mm sidewalk conflict. Placement disputed. | (-1206.4780207437605, 35.999237048905165, -301.73465509006445) | -2.7832303562280614 | Edge only |
| V02-274846201-201906-M01 | Google Street View S1/S2, June 2019. Q02 garage threshold, stronger 57 candidate. | Dark motorcycle, blue right sidecar. Stationary across views, rear toward road. Make and duration unknown. ±1 m center, ±20° yaw. | (-1151.447263035251, 36.011237038820646, -167.02174655353667) | -11 | June 2019 study |
| V02-274846208-20260708-T01 | Yandex Mirrors M1–M3, 8 July 2026. East edge near 59A/61, 59A is a context anchor. | Pale cab and tailgate, blue tarp with pale center, dark trim and straps. Stationary across views, nose inward. Make and duration unknown. ±3 m center, ±25° heading. Boundary confirmation open. | (-1102.5240863119218, 37.218153380442814, -149.21138548322764) | -17 | July 2026 truck study |
| V02-274846208-UND-A01 | Google satellite G1/G2, undated, same image family. 59A west garage apron. | Dark vehicle-sized mark with pale patch. Class, paint, direction and identity unresolved. Long axis about 21° modulo 180°. Several metres registration uncertainty. | (-1114.9440260447964, 37.011008163681026, -152.92922047576866) | -201 | Source-only plan display |

Parking appears in frames 0 and 5, Edge only in frame 5, June 2019 in frame 1 and truck in frame 4. The V02 source placement disables all three variants. The current manifest separately packs the two dated comparisons. The V02 source calls for Q02 to confirm the truck's position at the boundary before activation. The visible strip of 59 supplies no positive vehicle identification. Its hidden areas remain open.

Keep the 15 April 2021 Esri comparison, undated Google comparison and July 2026 Rabochaya views separate from S24. They do not corroborate individual school vehicles. Keep A01 and T01 separate. Imagery attribution follows the evidence registers, including the Google satellite credits. Derived geodata © OpenStreetMap contributors, ODbL 1.0.

- [V01 observations](../../District15/Sources/V01/evidence.md) and [stored placements](../../District15/Sources/V01/placement.json)
- [V02 observations](../../District15/Sources/V02/evidence/observations.md), [view register](../../District15/Sources/V02/evidence/views.json) and [stored placements](../../District15/Sources/V02/placement.json)
- [Details manifest](../../../Assets/StreamingAssets/Details/index.json) and [frame selector](../../../Assets/Scripts/Tavda/TavdaStudies.cs#L370)
