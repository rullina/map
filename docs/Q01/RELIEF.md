# Q01.10 · Read the slope

Press Tab in Play and scroll to the last three views. These start level, 1.72 m above the walk mesh. Two small edge marks show the horizon. The panel shows the model elevation at the camera and the signed change and grade 50 horizontal meters ahead. Press G to switch between the mesh and free flight. Use Ctrl + W for walking speed. Return to a street preset if outside Q01. The camera follows the ground through objects and cannot replace a collision test.

| Northbound route | Length | Start H | End H | Drop | Mean grade |
|---|---:|---:|---:|---:|---:|
| Narodnaya from Pushkina to the north edge | 226.78 m | 80.00 | 75.23 | 4.77 m | 2.10% |
| Rabochaya from Pushkina to the north edge | 182.41 m | 78.41 | 74.09 | 4.32 m | 2.37% |
| X = −1220 from Z = −306 to −506 | 200 m | 80.00 | 73.83 | 6.17 m | 3.09% |
| Same section from Z = −506 to −806, Q06 draft only | 300 m | 73.83 | 69.03 | 4.80 m | 1.60% |

The 500 m section is a straight line across terrain. It crosses plots and is not a walking route. About 2.47 m of the descent occurs between 100 and 150 m. The section levels out around 250–350 m before dropping again. Only Q01 is playable in this build. The terrain itself remains at 1:1. Neither the camera nor the game exaggerates its height.

![Looking uphill on Rabochaya](captures/smallrelief13.png)
[Downhill on Narodnaya](captures/smallrelief11.png) · [Reverse view](captures/smallrelief12.png) · [Samples](relief.csv)

## Evidence

The original eye-level presets looked at buildings or across the street. Free flight did not follow the terrain. At the new straight road views, 100 horizontal meters changed eye height by −2.73 m, +2.73 m and +4.05 m respectively in Unity. The editor check now tests all three presets, movement over 50 m, refusal outside Q01, and return to normal flight. The new keyboard shortcut still needs manual verification.

Using [the pinned rasters](../Q02/T06_SOURCE_CHECK.md), the Terrarium tile reproduces all 361 original grid codes. Pixel center (column 104, row 163) is the local grid origin. Preserve grid spacing of about 20.27 m and the original triangles. The Copernicus comparison is a surface model that includes buildings and vegetation. It drops from 82.48 to 69.17 m along the 500 m section. Its 13.31 m change supports the general direction. Do not subtract a constant, interpret individual roofs as ground or average the sources. The project vertical datum is unresolved. Samples every 5 m interpolate the source data. They cannot resolve individual potholes, curb heights or short steep banks. Verify those using street-level evidence with scale or a local survey.

To reproduce [the comparison](relief.csv) run `python tools/Q01/relief.py cop30.tif terrarium-z12.png` with the source files above and Q01 dependencies. This analysis does not change any model. Keep independent elevation tests separate from common-grid continuity checks.

Street lines © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL 1.0. [Terrain credits](TERRAIN_ATTRIBUTION.md). Produced using Copernicus WorldDEM-30 © DLR e.V. 2010–2014 and © Airbus Defence and Space GmbH 2014–2018 provided under COPERNICUS by the European Union and ESA, all rights reserved.
