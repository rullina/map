# Q01 · T-02 registration

**Hold absolute alignment. Keep all coordinates.** At Pushkina × Narodnaya (PN), the 2024 image differs from the project by 13.1 m. Even after removing the average offset of the other three junctions, PN differs by 8.44 m. The 2021 figures are 2.1 m and 1.90 m. This discrepancy cannot distinguish a shifted image, an ambiguous center, real change or an error in the road network.

![Two north-up plans with held-out residuals](plan.svg)

## Relative checks

[All vectors, all six pairs and all holdouts](residuals.json) · [Earlier calculation](../../Q01/P0_REVIEW.md) · Base `308c627be6149702612258d82ec5e3fb83acad2b`.

Use metres, +X east and +Z south. K and P denote Kuybysheva and Pushkina. R and N denote Rabochaya and Narodnaya. Each row compares two junctions or one junction with the other three. Columns show signed X, signed Z and length. A common translation cancels in each row.

| Diagnostic | WV02 · 2021-04-15 | WV03 · 2024-09-20 | WV03 minus WV02 |
|---|---:|---:|---:|
| Pushkina, PN minus PR | −1.50, −1.50, 2.12 | −5.00, −3.80, 6.28 | −3.50, −2.30, 4.19 |
| Narodnaya, PN minus KN | 0.00, −2.10, 2.10 | −10.10, −5.90, 11.70 | −10.10, −3.80, 10.79 |
| PN held out | −0.50, −1.83, 1.90 | −6.60, −5.27, 8.44 | −6.10, −3.43, 7.00 |

For each of four junctions let `r = image − project`. Compare captures by subtracting their vectors at the same junction. For each series calculate `r − mean(all four)` and `r − mean(other three)` separately. RMS uses the mean of squared vector lengths. The largest held-out error is at PN for both individual dates and KN for their difference. Holding one point out tests consistency within the data. It supplies no new survey evidence.

| Four shared junctions | Raw RMS (m) | Centered RMS (m) | Largest held-out error (m) |
|---|---:|---:|---:|
| WV02 | 1.22 | 1.05 | 1.90 |
| WV03 | 8.09 | 4.33 | 8.44 |
| WV03 minus WV02 | 7.64 | 3.98 | 7.55 |

## Evidence and uncertainty

- [WV02 readings](../../Q01/visual_check_wayback.csv) use the 2024-01-18 Wayback release, Maxar Vivid 719867, native 0.5 m. Replay zoom 17 from tile 89292/39444 with a half-pixel center offset. [WV03 readings](../../Q01/visual_check.csv) use Vantor Vivid 3921319, native 0.31 m. Use the [published 1100 × 1058 Web Mercator extent](../../Q01/REVIEW.md) with the stored u,v directly. This inferred convention reproduces every populated field to 0.1 m. Convert both via WGS84 and the [project formula](../../WORKFLOW.md#spatial-contract). Check both incident OSM ways at each project X,Z to the CSV's 0.01 m precision.
- Match by name. Use published 0.1 m components to reproduce the earlier review. Distances were rounded separately. WV02 PN is 2.065 m before rounding and 2.040 m from rounded components. Report precision reflects arithmetic only. Per component, rounding alone can change a within-date pair or holdout by up to 0.10 m and a two-date contrast by 0.20 m.
- Both [metadata records](../../Q01/SOURCES.md) list 5 m accuracy. Confidence level and correlation are unknown. Picking broad unpaved approaches can add several metres. No defensible combined interval or pass threshold follows. Different sensors and dates may share ground control. The 2022-10-12 and 2026-12-17 archive releases repeat known captures. The Rabochaya crosswalk is unreadable in WV02 and part of the same block in WV03. Exclude it from both four-point series. Local imagery fits to project roofs, address pins and road-level views cannot establish independent ground coordinates.
- On 2026-12-27 the [OpenAerialMap Q01 query](https://api.openaerialmap.org/meta?bbox=65.25104,58.04527,65.25614,58.04797) returned zero records. The [regional letter](https://sromski.ru/files/11142.aspx) of 2025-03-31 describes a program. The [catalog](https://rgis.egov66.ru/rfpd/catalog/services) returned an application shell. Q01 coverage and independent georeferencing remain unverified.
- Reopen with at least four widely spaced ground correspondences and a separate, unused fifth point. Document feature identity, capture date, provider, coordinate system, transform, accuracy, rights and independence from both the fit and the reference imagery. Check PN explicitly. Keep T-02 open until review.

## Offline replay

From a desktop checkout with the overlay applied, use Python 3.12 and the standard library.

```sh
python -B tools/District19/Control/test_registration.py -v
python -B tools/District19/Control/registration.py
```

Tests return 0 for a reproducible hold. The diagnostic returns **2** for valid evidence on hold and **1** for invalid inputs or stale outputs. It cannot approve registration. Both accept `--root PATH` for a separate input checkout. Add `--write` to the diagnostic only to regenerate the adjacent report pair. Reprints, changed readings or additional points need provenance review before changing the pinned input set.

Geodata © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). Imagery comparisons use existing Esri World Imagery and Wayback observations only. No rasters included.
