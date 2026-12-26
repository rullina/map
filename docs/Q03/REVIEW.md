# Q03 | Kirova east

Local review draft, 2026-12-26. Base d67e0dc6e160cab612f5d33ccba32197382afceb. **No acceptance marks.** Q01 remains the only default playable tile. No loader edits. No city hall, Q02 junction or geometry west of X −1069.

## Where to measure first

The strongest shared 25 m rise on a mapped road is on **Gagarina heading south**, from X −785.64 Z 58.29 to X −792.89 Z 82.22. The models give +0.85, +0.77 and +0.79 m. Westbound Kirova from X −791.12 Z −46.33 to X −839.20 Z −60.05 rises 0.73–0.76 m over 50 m. These are field targets. No independent leveling or verified steepest ground point was found. The estimates share inputs and cannot resolve curb faces, shallow ditches or steep driveway breaks.

[candidates.csv](candidates.csv) ranks integer-metre starts per way and span by the smallest absolute change among three same-sign estimates. It excludes the impassable path. [grades.csv](grades.csv) separately reports the largest absolute changes by source, including the last valid start. Each row compares the same segment in all models. [profiles.csv](profiles.csv) has 2,042 samples at metre intervals plus endpoints, along OSM direction. [roads.csv](roads.csv) gives lengths, endpoints and extrema.

| Route and preview peak start | Span | Preview change | Copernicus | GEDTM30 |
|---|---:|---:|---:|---:|
| Eastbound Kirova 140 m | 10 m | +0.613 | −0.020 | −0.039 |
| Eastbound 38 m | 25 m | −1.001 | +0.457 | −0.346 |
| Eastbound 13 m | 50 m | −1.001 | +0.973 | +0.817 |
| Westbound Kirova 155 m | 10 m | −0.496 | +0.385 | +0.279 |
| Westbound 140 m | 25 m | −1.001 | +0.025 | +0.512 |
| Westbound 11 m | 50 m | +1.001 | +0.559 | +0.589 |
| Proletarskaya 235 m south | 10 m | +0.476 | +0.222 | +0.327 |
| Gagarina 72 m south | 10 m | +0.329 | +0.354 | +0.351 |
| Gagarina 37 m south | 50 m | +1.045 | +1.058 | +1.251 |

The eastbound preview's +6.13% near Proletarskaya starts at (−934.58, −51.16). Both comparisons disagree in sign. GEDTM30 falls 0.787 m over 10 m near (−825.31, −18.64), where the preview stays flat and Copernicus falls 0.169 m. Proletarskaya rises 3.822 m across the cell in preview, 2.146 m in Copernicus and 2.688 m in GEDTM30. None measures the reported local slope directly. Survey both Kirova carriageways, ditch lip and invert, median and driveway thresholds against stable control, with extra stations at slope breaks.

## Heights and bounds

300 × 300 m, X [−1069, −769), Z [−206, 94), east +X, north −Z, up +Y, H = 44 + Y. Mesh closure includes bounding edges. Local module origin (−919, 37, −56) applied once. Q01M v1. Exported OBJ mirrors X and reverses winding per assembler. No added slope, fitting or vertical shifts.

- Terrarium preview H 78.9995–83.8210 m, range 4.8215 m. Example extrema (−806.48, −186.23) and (−988.89, 94). Max triangle gradient 6.98%. Whole-metre source steps and 20 m grid interpolation produce flat stretches and sharp changes. Camera views use equal axis scale. The ×8 chart alone magnifies relief.
- [Copernicus diagnostic](cop30.csv) uses the independent 11 × 11, 30 m draft grid, raw EGM2008 H 78.405–83.611 m. [Copernicus edges](cop30_border.csv) interpolate this mesh. Street comparisons instead sample the source raster bilinearly. Against preview, street residuals span −1.51…+2.09 m in Copernicus and −2.32…+0.82 m in GEDTM30. Vertical references remain distinct.
- [Controls](control.csv) give six rough plan checks, 0.43–6.59 m disagreement. No relocation. [Sources and limitations](SOURCES.md).

## Geometry and sector review

No Q03 cache on base. 53 centers by mean of unclosed source vertices. [Building register](buildings.csv) includes five neighboring exclusions and five clipped owned footprints. Exterior walls stop at cell cuts, roof proxies end there. Preserve original polygons for future completion across the edges. No duplicate IDs with Q01. Four houses tagged two levels, 42 one level, seven unknown modeled as one. Story height, roof shape, materials and door positions are estimates. 51 closed door inserts have approach strips and candidate gate openings. No safe straight approach inferred for 274846109 and 274846214. No interior or verified doorway. The estimates module includes doors, windows, fence segments, 91 illustrative trees along four mapped rows, seven dual-arm lamps, a sign and a water-point proxy. Keep it enabled for closed facades.

Kirova north 132733471 westbound to Q02, south 132737938 eastbound to Q14, each 7.5 m estimated. Footway 128818929 width 2.4 m. Estimated road shoulders 0.65 m on Kirova and secondary roads. Colored curb strips and lane paint are visual only. Gagarina median link and footway exit 0.076 m apart at E. Retain both. Unpaved footway 274483442 carries an impassable tag, has a separate ground color and is excluded from route tests. No physical barrier is asserted. No modeled pits or added ditch cuts. Fences, private yards and shortcuts outside mapped evidence remain provisional.

In the desktop preview select each sector map and eye view. Rows run north to south, columns west to east. [Cameras](cameras.csv) use absolute perspective positions, 1.65 m eye height, clockwise azimuth from north and vertical FOV. Orthographic positions give framing centers. All are OpenGL renders of the cache.

| Sector | Centers | Preview H m | Check and unresolved evidence |
|---|---:|---|---|
| A1 | 3 | 80.00–82.00 | Zavodskaya north approach, unknown surface and private gates |
| B1 | 8 | 80.00–81.87 | Pushkina junction offset, mapped water point, threshold unknown |
| C1 | 5 | 79.00–81.96 | Low northeast area, tree and roof occlusion |
| A2 | 5 | 81.00–82.00 | Two Kirova entries, median and clipped 274469318 |
| B2 | 4 | 81.00–82.00 | Proletarskaya crossing, opposed grade estimates |
| C2 | 6 | 80.96–82.00 | Gagarina link, service split and median edge |
| A3 | 7 | 81.89–83.82 | Uritskogo west exit beyond Q02 strip |
| B3 | 6 | 81.89–83.82 | Highest south edge, confirm rise and drainage |
| C3 | 9 | 81.15–83.00 | Gagarina rise, impassable footway, clipped houses |

## Verification and next work

[Checks](QA.md) · [Boundary heights](border_heights.csv) · [Exit list](seams.csv) · [Material intervals](edge_materials.csv) · [Attribution](SOURCES.md). The [actual Q02 mesh](west_mesh.csv) differs in material at Zavodskaya and Uritskogo. No adjacent traversal or common-datum ground validation. Astra High recommended for integrator decisions on evidence, Uritskogo and shared loader checks. Keep Q01 default until explicit review.
