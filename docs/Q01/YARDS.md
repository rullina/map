# Yards and gardens · Q01.13

The owner requires individual houses and satellite-based yards, including vegetable gardens, for every site. Track the three reviews separately. The [district register](yard-review.csv) covers 198 IDs. Twenty-eight have outdoor studies in the joined build. A trace is provisional. The other 170 await district integration or review. No new visual approvals.

Press Tab. The first two choices show the rear of 59 and a south-block view. The next 18 show Q02 from above. The last four yard entries show Q01. K switches Q02 to the older district preview. Compare Q01 using the paired captures. The Kirova street elevations still reflect 2018–19, including an exposed frame at 59.

## Q01 imagery

Compare [World Imagery 18/78892/178587](https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/18/78892/178587) and its west and north neighbors with [Wayback release 41468](https://wayback.maptiles.arcgis.com/arcgis/rest/services/World_Imagery/WMTS/1.0.0/default028mm/MapServer/tile/41468/17/39446/89293). The [Q01 metadata review](SOURCES.md) identifies September 20, 2024 WV03 and April 15, 2021 WV02, nominal accuracy 5 m. The current tile can change. These are separate dates with potentially shared georeferencing. Use the service for visual comparison only. No images or extracted textures are distributed. Map footprints © OpenStreetMap contributors, [ODbL](https://www.openstreetmap.org/copyright).

[Observation coordinates](../../tools/Q01/yards.txt) use continuous pixels relative to the NW corner of the first tile. U east and V south, about 0.316 m per pixel. The older image has half the pixel density. Reproject to the local grid with [yards.py](../../tools/Q01/yards.py). Signed roof center residuals below use image minus OSM wall centroid. Points are manual estimates. Shadows, modified roofs, pitch and occlusion affect these comparisons.

| Address | u, v | ΔX m | ΔZ m | Distance m |
|---|---|---:|---:|---:|
| Kirova 43 | −113, 140 | 1.21 | 2.68 | 2.95 |
| Kirova 45 | 1, 174 | −3.87 | 2.40 | 4.56 |
| Kirova 49 | 152, 216 | −0.30 | 2.12 | 2.14 |
| Rabochaya 21 | −90, 19 | −1.13 | −3.35 | 3.53 |
| Kirova 47, held out | 71, 180 | −5.18 | −3.00 | 5.99 |

The signs and magnitudes vary. No common translation was applied. The last residual also reflects comparing a larger L-shaped roof with a small rectangle. Keep the original 40 wall plates, the L-shaped roof and the estimated annex distinguishable. Verify 47 against ground views before revising the base footprint. Both dates show the roof and a light approach to its west. Removed fence segments over two traced approaches. Other gates, actual paths and easements remain open.

## What the geometry means

- Ten Q01 anchors cover Kirova 43, the unnumbered feature to its east, 45, 47 and 49, Rabochaya 21 and Pushkina 38, 40, 40A and 44. Assignment means nearest review context only. The patch east of 49 could serve another site. The 40A strip has tree cover with no clearly identifiable soil rows.
- 97 Q01 features include 30 colored patches, five approaches or paths, 25 dark boundaries, 24 canopy groups and 13 pale cover studies. Two additional canopy picks conflict with house plates and were withheld. Original illustrative planting is suppressed in the study area. Light forms have estimated envelope heights and no verified use. Edge marks carry no wall collider. The walk mesh and DEM are unchanged. One imagery pixel (0.32 m) at the edge keeps the common base material until adjoining tracings are confirmed. Before this correction, 12.09 m along Q01/Q02 differed in material. After the correction the difference was below 0.04 mm. No individual crop, subsidence or pothole depth was resolved.
- [Q02 per-site notes and feature measurements](../Q02/yards.json) derive from the worker's Google satellite views at the stations below. Use local metres relative to each footprint, X right facing the facade and Y back in Blender. Date and property boundaries are unknown. Each view has a separate house, yard and garden observation. The 174 feature records represent 34 layout patches, 37 divider runs, 19 paths, 14 outbuilding candidates, 15 bed candidates, eight covers, 38 shrubs and nine crowns. Their appearance and height are estimates. Foliage and small structures need ground confirmation. The Q02 layer retains 200 original collision meshes. New yard detail is visual only.
- Retain the two 57 IDs. West has ambiguous cover, east has two broad soil bands. No. 59 has an open court, diagonal trace and dark rear roof. No countable vegetable rows there. Check the fields behind 51 and 53 across Z = −206 before assigning them. Preserve boundary heights and avoid duplicate objects.

## Rebuild and replay

Run `python tools/Q01/generate.py --yards yards.json` in the project root. Run Blender 4.3.2 with `--background --factory-startup --python-exit-code 1 --python tools/Q01/yard_blender.py -- yards.json Tavda-Yards.blend`. It reopens the file and validates the meshes. Blender uses metres. The shared origin in Unity is (−1308, 35, −247). Q01 material colors in Blender are for shape review. Unity applies the existing grass and soil textures.

The Q02 export is a snapshot based on 397586e with the yard additions from 4914a9b, reviewed in 16e9a5a, pinned by the [input hashes](../Q02/row-inputs.json). Verify with `python tools/kirova.py`. Rebuild using `--source` and the supplied YardRow folder. Q01.12 inputs predate this change. Check footage, crop boundaries and unobserved elevations before accepting a site. Next work calls for Astra High or equivalent.

## Satellite stations

[N](https://www.google.com/maps/@58.0451,65.2550523,80m/data=!3m1!1e3) · [NW](https://www.google.com/maps/@58.0453059,65.253963,80m/data=!3m1!1e3) · [NE](https://www.google.com/maps/@58.0448373,65.2549071,80m/data=!3m1!1e3) · [W](https://www.google.com/maps/@58.0446702,65.2513931,80m/data=!3m1!1e3) · [W2](https://www.google.com/maps/@58.0444755,65.2525759,80m/data=!3m1!1e3) · [E](https://www.google.com/maps/@58.0443114,65.2539512,80m/data=!3m1!1e3) · [E2](https://www.google.com/maps/@58.0442072,65.2549092,80m/data=!3m1!1e3)
