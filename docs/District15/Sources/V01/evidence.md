# School No. 1 · vehicle evidence

Reviewed on 2026-12-26 for [29 Pushkina](https://www.openstreetmap.org/way/291268462), [grounds](https://www.openstreetmap.org/way/93323430) and the school-facing edges only. Stable parent Q01/291268462, gate [2047562343](https://www.openstreetmap.org/node/2047562343), [street 46033690](https://www.openstreetmap.org/way/46033690). The offset gym, main facade footpath, western court and long pitch distinguish this site from 27 across Rabochaya.

## S24 · active comparison date, 20 September 2024

[North-up reference](https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/export?bbox=65.2505,58.0451,65.2564,58.0481&bboxSR=4326&size=1100,1058&imageSR=3857&format=jpg&f=image) · [parking area metadata](https://services.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/identify?geometry=65.25360,58.04613&geometryType=esriGeometryPoint&sr=4326&layers=all&tolerance=1&mapExtent=65.25096,58.0452,65.25614,58.0480&imageDisplay=1100,1000,96&returnGeometry=false&f=pjson). Esri World Imagery, Vantor Vivid WV03. At 65.25360 E, 58.04613 N the live identify response gave 20240920, resolution 0.31 m, stated accuracy 5 m, block Vivid_Standard_RU37_25Q3, release 2026.R01, OBJECTID 3892354. The earlier district record uses a different OBJECTID for the same date and sensor. Recheck live metadata before retracing.

The north edge of Pushkina shows two likely parked cars west of the approach and five east. Their long axes run roughly perpendicular to the row. The gap around the walkway includes a broad shadow. Capture does not prove stationary status. Confidence in the table concerns recognizing a car, not its position or design. [Individual endpoints and observations](source/observations.csv) · [transforms](placement.json).

| ID | Length × width, m | Axis east of north | Tone | Confidence | Evidence limit |
|---|---|---|---|---|---|
| V01-01 | 4.17 × 1.74 | 9.6° | Light | Medium | End blends with dirt |
| V01-02 | 4.23 × 1.80 | 9.9° | Dark | Medium-low | Shadow along east edge |
| V01-03 | 4.18 × 1.69 | 12.7° | Dark | Medium-high | Distinct isolated outline, weak roof contrast |
| V01-04 | 4.72 × 1.86 | 7.3° | Light | Medium | Pale southern strip, north end unclear |
| V01-05 | 4.25 × 1.77 | 9.0° | Dark | Medium | Adjacent to 06 |
| **V01-06** | **4.64 × 1.83** | **9.4°** | **Light** | **Medium-high** | Clearest tonal bands with isolated pale end. Built first |
| V01-07 | 4.56 × 1.90 | 2.8° | Dark | Medium-high | Nearly north–south at apron end. Hold placement |

The displayed precision lets the lead reproduce the estimates. A car spans only about 13–15 by 5–6 pixels. One pixel of uncertainty at each end can change length or width by 0.63 m and bearing by roughly 9°. Shadow or blur can increase errors. Axis polarity, body style, height, wheelbase, tires, window boundaries, trim, exact hue, lamps and accessories cannot be read. No license plates, brands, driver information or guesses about a model year.

### Registration

Continuous u,v from the upper left of the 1100 × 1058 reference, about 0.316 m/px. Use the parent EPSG:3857 extent, inverse projection and the local formula in source/survey.py. Reference door axis meets the fenced sidewalk near (527,648). Fit that single point to the gate at (−1229.5,−316.46) with XZ offset (+5.223464,−0.063583) m. Keep raw centers. Apply this adjustment only to S24 study placements. [Five controls](tests/controls.csv) use the parent visual_check.csv readings. Residuals after fitting range from 0.84 to 9.29 m. The east Pushkina fork is the worst. They do not justify shifting the cell or claim survey precision.

### Coverage and omissions

- Grounds and north service area near Kuybysheva inspected. Yellow mark S24-X1 is too small and indistinct to identify. Tree cover, deep shadow north of the buildings and gym obscure small vehicles. No additional parked vehicle resolved along Narodnaya or the court perimeter.
- Rabochaya has two lane marks resembling traffic. Parking unconfirmed. Pushkina school frontage has no defensible motorcycle identification, painted stall boundaries or independent count inside the shadow. Small two-wheelers may occupy only a few pixels. S24-X2 and X3 retain the shadow and muted gap. Unseen vehicles remain unknown.
- [Comparison register](comparison.csv) holds alternate dates and unresolved marks only. Its S24-X points are raw projected coordinates without the gate fit. Opposite and residential frontage, nonvehicle details and other cells are outside V01.

## Independent views and alternatives

**W21** · [west tile](https://wayback.maptiles.arcgis.com/arcgis/rest/services/World_Imagery/WMTS/1.0.0/default028mm/MapServer/tile/41468/17/39445/89293) · [east tile](https://wayback.maptiles.arcgis.com/arcgis/rest/services/World_Imagery/WMTS/1.0.0/default028mm/MapServer/tile/41468/17/39445/89294) · [release](https://www.arcgis.com/home/item.html?id=562ebfd108aa47c787a795f2948e760f). Inspected two adjoining tiles from release 41468. Parent Q01/SOURCES.md dates these to 2021-04-15, WV02, 0.5 m native and 5 m stated accuracy. North up, zoom 17, 0.63 m/px from NW of 89293/39445. Five likely roofs in a tight row, additional ambiguous ends across the tile seam, merged patch, isolated mark and possible service-track vehicle. W21 coordinates are unshifted. Same provider lineage possible.

**G** · [Google satellite](https://www.google.com/maps/@58.04615,65.2533,135m/data=!3m1!1e3). Undated, Airbus, CNES/Airbus and Maxar credits. North up, 1320 × 855 desktop, 10 m bar about 63 px. Approximate gate pixel (676,381). Registered 23 likely silhouettes on the school side in this view alone. G-X1 runs parallel in the lane. G-X2 resembles a yellow bus across the road near 46. G-X3 is too small to classify. Neither opposite frontage nor motion is attributed to the school. G scale and origin are approximate, without absolute control. Do not combine G or W21 with S24.

**Mirrors** · [Yandex road coverage](https://yandex.ru/maps/20685/tavda/?l=mrc&ll=65.253120%2C58.046380&z=18). The displayed route follows Rabochaya. I inspected southbound [50](https://yandex.ru/maps/20685/tavda/?l=mrc&ll=65.253120%2C58.046380&mrc%5Bid%5D=2998974008&mrc%5BsegmentIndex%5D=50&z=18), [51](https://yandex.ru/maps/20685/tavda/?l=mrc&ll=65.253120%2C58.046380&mrc%5Bid%5D=2998974009&mrc%5BsegmentIndex%5D=51&z=18), [52](https://yandex.ru/maps/20685/tavda/?l=mrc&ll=65.253120%2C58.046380&mrc%5Bid%5D=2998974077&mrc%5BsegmentIndex%5D=52&z=18) on 2026-07-09 and northbound [100](https://yandex.ru/maps/20685/tavda/?l=mrc&ll=65.253120%2C58.046380&mrc%5Bid%5D=2996866009&mrc%5BsegmentIndex%5D=100&z=18), [101](https://yandex.ru/maps/20685/tavda/?l=mrc&ll=65.253120%2C58.046380&mrc%5Bid%5D=2996866011&mrc%5BsegmentIndex%5D=101&z=18), [102](https://yandex.ru/maps/20685/tavda/?l=mrc&ll=65.253120%2C58.046380&mrc%5Bid%5D=2996866012&mrc%5BsegmentIndex%5D=102&z=18) on 2026-07-08. Crossing, side road, stop and field fence locate the views. No parked vehicle resolved at the visible corner. The eastward row is outside frame. Camera calibration unknown.

**Public photos** · [School facilities](https://tavda-sosh1.edusite.ru/sveden/objects). [Porch](https://tavda-sosh1.edusite.ru/sveden/photo/29ecc37b-307e-4b43-a198-0b61852dbbe8.jpg), undated, toward the facade. Hedges obscure the ground and the row is behind the camera. [Sports area](https://tavda-sosh1.edusite.ru/sveden/files/1ab7d0a1276a378668ace897f3087bb9.jpg), file date 2022-09-08 per district, across the field toward Kuybysheva. A dark car near a pale house beyond the track appears on the opposite frontage. No reliable school-side placement or link to S24. [Winter fence](https://avatars.mds.yandex.net/get-altay/774756/2a0000015f8176ccc5a979764e9f08091286/XXXL) shows no usable parking view. Its association with 27 or 29 is unresolved. None provides metric vehicle scale.

## Rights

Visual comparison only. No reference pixels in materials, files or package. © OpenStreetMap contributors, [ODbL 1.0](https://www.openstreetmap.org/copyright) for derived geodata. Retain the district's docs/Q01/TERRAIN_ATTRIBUTION.md and verify map imagery, elevation and scene rights before any external use. Original V01 geometry and procedural materials. No third-party vehicle asset or texture dependencies. Private local study only.
