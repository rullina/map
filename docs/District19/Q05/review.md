# Q05 · 40 Lenina · 129127851

**Hold activation.** B1, base `308c627be6149702612258d82ec5e3fb83acad2b`. Preserve the existing district. A dated view of the north elevation is still missing. [T-10](../../ATLAS.md) and [District 16](../../District16/README.md) keep this study out of Unity.

## Which building does the dated frame show?

[Q18’s frame record](../../District16/Q18/evidence.md) identifies Mirrors 3026252860, 22 July 2026, westbound at roughly 287°. Its two storeys, five upper surrounds, cross-gable, lane and school crossing identify **57 Lenina** across the street. Do not transfer that observation to the long five-storey building at 40. Four public viewer retries on 27 December 2026 yielded no reviewable dated frontage. Coverage and a map pin alone cannot establish window spacing.

The source pack’s WV03 record 3892354 dates the overhead to 20 September 2024, with stated accuracy 5 m. It supports the roof location and four southern projections. The north tree screen hides detail. The two Google aerial crops are one undated observation of the court. Neither verifies the north bays. Preserve OSM way 129127851 v8, the separate five entrance nodes, roof interpretation and measured transform. Do not translate the house to the displaced roof image.

I inspected front, rear, both ends, overhead, court and entry renders at 928 × 580 plus registration. The Blender front shows 23 modeled bays, a west-offset hood and no intervening tree screen. Both blank banded ends and the closure pattern on three paired balcony stacks remain estimates. The entrance close-up shows the rail and threshold. The rear view shows four approaches. Keep the yard partial and garden unresolved. No identifiable beds in the available views. Keep provisional foliage separate and do not add parked vehicles from incompatible dates.

## Next observation

Use [WEB-20 through WEB-22](../../WEB_BACKLOG.md) as search leads. At WEB-21’s nominal 58.050822 N, 65.25852 E, bearings to mapped west corner, main entrance and east corner are 237.52°, 230.41° and 141.51° clockwise from north. The requested 197° ±47° misses the east corner. Seek separate east and west views with a visible capture date, the Zavodskaya junction and neighboring 7A or 36. Verify north openings, west entrance and end returns. These bearings use the stored map projection and nominal pin, with no claim of camera registration. Keep later changes in their own epoch.

## Offline replacement

See [checker](../../../tools/District19/Q05/check.py) and [findings](findings.json). Only a separate inspection may substitute the filtered context and sites simultaneously with the visual and solid study. Never add a second mesh on top of the current building. Keep ground and walk unchanged. The baseline loader routed positive replacement keys into the Kirova lot dictionary. The [inspection loader](../../../Assets/Scripts/Tavda/TavdaParcels.cs) now supports module swaps in Q01 and Q04. Q05 still needs its own reversible switch and remains outside the [inspection list](../../../Assets/StreamingAssets/Details/parcels.json).

© [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL 1.0. Retain [Q05 terrain credits](../../District15/Sources/Q05/TERRAIN_ATTRIBUTION.md) and [Q18 terrain credits](../../District16/Q18/TERRAIN_ATTRIBUTION.md). No third-party imagery. Technical tests only. Unity, physical traversal and owner review remain open.

### Measurements and replay

The original proxy and proposed solid overlap by 893.52034798205 m² in XZ. The hash-gated trial omits 144 q05_context and 339 q05_sites triangles. It preserves all attributes of retained triangles, including q05_track 122–148 for garage 134742251. The two retained modules contain 1,466 and 1,718 triangles. Both originals failed the negative test for the filtered slot, as intended. All five ground camera poses meet 1.72 m within 0.001 m on the district walk. Keep the original front eye and target with vertical FOV 70.47736571492636° at 928 × 580 for matched comparison.

| Projected clearance | Visual | Collider |
| --- | ---: | ---: |
| Roads, paths, shoulders and other non-grass | 0.038249 m | 1.130012 m |
| Remaining modules | 0.059916 m | 21.936401 m |

The visible drape sits 18 mm above terrain. The north entrance axis crosses 2.2377012503038296 m of modeled grass from its cut to the Q18 sidewalk. The walk at the cut, seam and sidewalk is Y 22.999008 m. The actual paving connection is unknown. Leave both ground meshes intact.

Separate offline rays checked all five closed doors and 16 landing or tread centers in the source and the baked buffers. The top surfaces agree within 0.05 mm at the centers. At entry 1463497498, the first rise above the walk varies from 0.14799395851731845 through 0.10066536178341323 to 0.053336765049493806 m at offsets −1, 0 and +1 m along the facade. Test the shallow edge and non-solid rails with the controller. The simplified closed body ends below the roof ridge.

Run the checker with Python -B and one numerical thread. Pass the baseline root, the immutable Model16/Q05 folder and a new empty destination path that does not yet exist. It replays the imports, cut ranges, full projection, five exterior rays, cameras, terrain drape and north axis. The stair probes above are separate spot checks. Require identical SHA-256 for each of the 52 outputs across runs. Neither the source pack nor district is rewritten.
