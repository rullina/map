# Q01 · Open P0 review

2026-12-18 · base `5b3d99b0123a5335dcddfa4cbdcb7016a279d242` · Q01.8

## T-02 · Preserve geometry pending registration checks

Compared four shared road intersections in the published [2021-04-15](visual_check_wayback.csv) and [2024-09-20](visual_check.csv) imagery tables, excluding administrative rows. Positions differed by **1.55–11.76 m**.

| Comparison | RMS before removing mean shift | RMS after | Max held-out error |
| --- | ---: | ---: | ---: |
| 2021 vs model | 1.22 m | 1.05 m | 1.90 m |
| 2024 vs model | 8.09 m | 4.33 m | 8.44 m |
| 2024 vs 2021 | 7.64 m | 3.98 m | 7.55 m |

Join by intersection name. Use rounded `ΔX` and `ΔZ` residuals in meters. Average each component across four points for the common shift. RMS is the square root of mean squared residual length. Fit three points and test the fourth in all four combinations for maximum held-out error. No new ground survey.

One shift cannot explain all 2024 differences. Four manual readings and a 5 m [metadata accuracy field](SOURCES.md) cannot identify whether the model or imagery is wrong. [Esri distinguishes imagery release from capture](https://www.esri.com/arcgis-blog/products/arcgis-living-atlas/imagery/wayback-with-world-imagery-metadata). Different archive releases may share data.

- [OpenAerialMap](https://docs.openaerialmap.org/api/api/) returned zero local catalog records that day. Other imagery may exist.
- The [regional fund](https://sromski.ru/files/11142.aspx#page=1) confirms an orthophoto program. A dated file with suitable local metadata remains unconfirmed. The [metadata portal](https://rgis.egov66.ru/rfpd/catalog/services) returned HTTP 503. Reject screenshots without provenance as independent evidence.
- Obtain an orthophoto or ground controls with date, source, coordinate system and stated accuracy. Hold out at least one point. **T-02 remains open.**

## T-01 / T-08 · Unity results missing for this revision

Target Unity **6000.3.30f1** (`2fdaaa454674`), URP **17.3.0**, current SHA. The [editor and Win64 Player record](REVIEW.md#editor-and-win64-player-verification--q016) covers `0c8ed0f` only. Cloud Linux lacked Unity and a connected Windows editor. Neither Game nor Win64 Player ran here. The [revision comparison](https://github.com/rullina/map/compare/0c8ed0f9b4b612b38c5f19104cba1d563b0acfdb...5b3d99b0123a5335dcddfa4cbdcb7016a279d242) shows one changed Unity cache and unchanged C#, scene, packages and settings. The earlier result is a reference. A [related project run](https://github.com/rullina/kvartal01/actions/runs/50339898679) establishes version use elsewhere without proving license, runner or build access for `rullina/map`.

Record current SHA, editor and URP versions, OS, launch method, import and Win64 build logs, both scene passes, comparable Game and Player frames and a separate Win64 right-click test. A build alone cannot verify interaction. At `5b3d99b`, `python tools/verify.py` reproduced derived data unchanged and checked 1,324 boundary samples and 41 GUIDs. Unity acceptance is pending. **T-01 and T-08 remain open.**
