# Q02 · 61 Kirova · 274846215

**June 2019 inspection available.** The [Editor checks](../Desktop.md) covered the roof, wall, street comparison and reinspection. Reviewed 27 December 2026 against 308c627be6149702612258d82ec5e3fb83acad2b. [Full probes and SHA-256 pins](findings.json) · [Offline check](../../../tools/District19/K61/check.py)

## Exact replacement

Use K61-274846215 from Model16/K61 with frame 1, replaces 274846215, yaw zero. The four mapped corners in tools/Q02/strip.json give X −1085.7671368750002 and Z −154.3834358 m. Q02 terrain gives Y 37.570039858205504 m. Add this translation once. The old row yaw of −18.41857411500952° belongs only to the old mesh.

Disable the entire Kirova row lot 274846215 for the inspection. Its 96 parts include 99,244 triangles, 15 colliders, both old gates, the yard and a local service wire. Restore all on exit. Keep Previous street off. Its q02_houses and q02_optional overlap the candidate. Preserve the three Kirova modules, roads, poles, spans, 59A (274846208), both dated 59 roots (274846205) and independent 57 (274846201). Leave date selection to the existing street controls. Keep the July 2026 truck in frame 4 only. It projects onto the apron.

The baseline allowed only 57 as a row replacement. The [inspection list](../../../Assets/StreamingAssets/Details/parcels.json) retains 57 in frame 3 and adds 53 and 61 as separate frame 1 choices. Use the inspection fields in findings.json, building and collision bake modes respectively, and mark only K61 Leaf as a leaf. Keep the source pose. Applying the computed −0.0000004121093713 m Y adjustment to the inspection copy gives 1.72 m over the district walk at unchanged XZ. Both eye heights round to the same Unity float.

## Clearances

Minimum projected triangle gaps in metres. Vertical walls count as lines. XZ overlap alone does not establish 3D contact. See plan_clearance for witness pairs.

| Compared with K61 | Visible | Solid |
|---|---:|---:|
| 59A retained | 0 | 0.404050 |
| 59 June 2019 fire study | 17.012335 | 17.054862 |
| 59 June 2024 row | 17.326303 | 17.348459 |
| 59 older historical fallback, dormant | 17.209933 | 17.319171 |
| Roads and paths | 1.664805 | 8.619609 |
| Shoulder | 1.014805 | 7.969608 |
| Retained optional module | 1.784804 | 8.739608 |
| Retained green module | 16.929142 | 23.832985 |
| Retained furniture module | 21.335686 | 26.317408 |

59A is the immediate neighbor. The closest solid pair is the sheet screen and 59A façade. Its fence uprights clear K61 solids by 1.340758 m. The K61 apron clears 59A solids by 0.128338 m. At 59 the June 2019 garage masonry clears by 17.353420 m, garage leaves by 17.716931 m and fence piers by 21.232976 m. June 2024 garage returns clear by 17.348459 m and dark sheets by 17.920496 m. The older historical-59.bytes is a fallback when fire59.json is absent.

Non-coplanar mesh intersections remain with non-solid 59A vegetation. The sheet screen crosses crown cards in 175 triangle pairs and the apron crosses grass in 38. The screen collider intersects 45 crown triangle pairs. These are mesh counts before alpha testing. Preserve the foliage and inspect both contacts in context. The narrow gap does not establish walkability.

## Replay

The district importer produced 72,900 visible and 980 collider triangles with zero degenerate or opposed faces. Every face-to-corner normal dot was positive. All 30 original albedo and normal pairs and the Stone pair on the solid matched their source maps. Test the mask, sRGB base, linear normals and oblique light in Unity. Plinth vertices straddle native ground. Apron vertices stand 16–24 mm above it.

Cast down from Y 55 at X −1085.2290131443042, Z −152.51784665700478. The K61 south hip is at Y 43.720691 and its collider at 43.670809. On return expect the old hip at 42.432337 and ceiling collider at 40.657040. Replay downward_probes for 59A and both dates of 59. At the 59 opening expect the 2019 floor and no 2024 lot hit before ground. Test closed_probes at the screen, both leaves, wicket and front fence. Switch directly to 57, back to 61, then restore the opening. Check visible and solid ownership after every change in Editor and Win64. Baseline [desktop results](../../District18/Desktop.md) predate K61.

## Evidence and limits

Inspected the source GLB front, west, entry, side, overhead and rear previews. Three framed lights, the 61 plate, separate wicket and sheet screen, low timber and angled pickets identify the June 2019 exterior. The rear closures and open garden remain schematic. No garage use, door operation, present-day condition, legal boundary or crop is established. The undated two-roof fit has a 0.54 m residual with at least 1–3 m yard uncertainty. Keep F6–F8 provisional and the September 2014 woodpile excluded. No measured pose or asset edit is justified by the vegetation contacts.

See Model16/K61/evidence.md, registration.json and materials.md, [row evidence](../../Q02/estates/ROW.md), [ownership](../../Q02/ownership.csv) and [truck evidence](../../District15/Sources/V02/evidence/observations.md). Source imagery remains with its providers. Geodata © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). Retain [terrain credits](../../Q02/SOURCES.md). Player cooking, traversal, performance and owner review remain open.
