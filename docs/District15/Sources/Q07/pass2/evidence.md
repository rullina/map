# Q07-873129326 | Evidence · 2026-12-26

The owner rejected solid low-poly crowns behind 57–59 Kirova. That screenshot is outside Q07. Here the same visual defect was reproducible in the frozen scene. Twenty-eight old objects use polygon shells and straight posts. The new comparisons show the Q07 property only. No other lot was modeled. House, yard, garden and vegetation approvals remain open.

## Sources and registration

The focus is south of 9 January Street, west of Klyuchevaya, immediately east of the kindergarten and north of the 16A hip roof. Keep [OSM 873129326](https://www.openstreetmap.org/way/873129326) and both address candidates, 16 on OSM/Yandex and 14 on Google.

- [September 20, 2024 tile](https://services.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/18/78886/178585) and [lot identification](https://services.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/identify?geometry=65.250094,58.049706&geometryType=esriGeometryPoint&sr=4326&layers=all&tolerance=1&mapExtent=65.2455,58.0477,65.2515,58.0509&imageDisplay=1200,1200,96&returnGeometry=false&f=pjson). Esri World Imagery, Vantor WV03 Vivid 3892354, 0.31 m source, 5 m reported accuracy. Observed green cover at the north boundary, a darker eastern continuation and green in the west passage. Useful for leaf-on extents. Overlap, shadows and surface cover obscure the bases.
- [April 15, 2021 tile](https://wayback.maptiles.arcgis.com/arcgis/rest/services/World_Imagery/WMTS/1.0.0/default028mm/MapServer/tile/41468/18/78886/178585) and [lot query](https://metadata.maptiles.arcgis.com/arcgis/rest/services/World_Imagery_Metadata_2024_r00/MapServer/5/query?geometry=65.250094,58.049706&geometryType=esriGeometryPoint&inSR=4326&spatialRel=esriSpatialRelIntersects&outFields=*&returnGeometry=false&f=json). Wayback release 41468, Maxar WV02 Vivid 719867, 0.50 m source, 5 m reported accuracy. Much more bare ground, dark linear features along the north and east and a stronger northeast shadow. The smaller west marks do not separate reliably. Shadows crossing the roadway may belong to taller roadside vegetation. No inference of a removal.
- [Undated Google detail](https://www.google.com/maps/@58.049706,65.250094,20z/data=!3m1!1e3?hl=en) and [Yandex overview](https://yandex.ru/maps/20685/tavda/?ll=65.25007%2C58.04971&z=18&l=sat%2Cmrc) from the initial survey. The high contrast west mark and two smaller southwest marks do not prove individual shrubs. See the frozen sources.json for failed Street View and Mirrors poses. A z19 WV request returned no map data. A closer export returned 500. Additional Wayback directory requests timed out or failed DNS. No street photo resolving stems was found.

Both tiles use z18, column 178585, row 78886, north up, approximately 0.316 m/display pixel. verify.py converts pixel centers to longitude and latitude, then district XZ. Independent per-date translations put the *apparent* roof center at the frozen house center. These are plot-relative comparisons only. The 2024 correction is (+4.50,+1.20) m and 2021 (+4.81,+2.78) m. Two approximate south eave endpoint residuals are 0.70–1.58 m. A pale feature to the west differs by 0.71 m after relative registration. Earlier street control errors reach 11.93 m. Off-nadir effects, roof changes, common provider control and indistinct edges preclude survey-level or individual stem alignment. No terrain, roof or street shift was applied.

## Decisions by replacement ID

| ID | 2024 interpretation | 2021 check | Confidence and action |
|---|---|---|---|
| C00 | West lobe of the north band | Verge edge and shadow overlap | Medium cover, low split. Review with C01 |
| C01 | Fuller central lobe of the same band | Dark narrow edge, no distinct stem | Medium cover, low split. Review with C00 |
| C02 | Highest provisional scaffold toward junction | Stronger northeast shadow | Medium cover, low height. Review with C03 |
| C03 | Narrow return down east passage | Dark roadside strip blends into shadow | Medium-low extent, low stem. Check road and eave |
| C04 | Compact green area in west passage | No reliable isolated shrub | Low. Optional shrub hypothesis only |
| C05 | Southwest interior mark | Bare or obscured area | Unresolved. No replacement |
| C06 | Southwest boundary mark | No separable crown | Unresolved. No replacement |

Only the **cover groups** have dated support. No species, exact count, measured trunk base, individual height, lean, fork or pruning history is verified. Each existing C00–04 axis is reused for a separable support study. Branch paths and spray density are original interpretations constrained by the available space and observed outlines. The three 2024 hand-read envelopes in validation.json are approximate. Projected card hulls overlap them by 65% NW, 47% NE and 39% W by intersection over union. Card hulls include transparent margins. These values identify gaps, with the weakest evidence in the west. Keep the two north pairs grouped until independent views separate them. No extra stems or replicated garden rows.

For the 2024-oriented visual comparison the 86.68 m² southwest bare surface remains intact. The two unexplained marks are withheld in the study view only. No dated bed layout, greenhouse or crop is confirmed. The neighboring property, covered area, side strip, driveway and gate retain original geometry. Obtain eye-level captures from both streets and a clear west view before promoting individual assets.
