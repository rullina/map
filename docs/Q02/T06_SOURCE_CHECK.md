# T-06 · Q02 north edge trial profiles

2026-12-18 · base `0b488c80` · [seam acceptance](../Q01/T06_PREFLIGHT.md)

Take the north edge from the nominal Atlas grid. Heights came separately from two public rasters without copying or fitting to Q01. These profiles diagnose source surfaces. Ground remains unapproved and Q02 stays outside Unity.

| Source | Native interior columns | Profile rows | Combined nodes | Q02 − Q01 | Max absolute |
| --- | ---: | ---: | ---: | ---: | ---: |
| Copernicus GLO‑30 | 12 | 313 | 343 | −1.267…+1.970 m | 1.970 m |
| Mapzen Terrarium z12 | 15 | 316 | 346 | −0.278…+0.008 m | 0.278 m |

Both passed format, coverage and direction. The two-sided height check exited `1` because differences exceeded 1 mm. This tests digital agreement only. **T-06 remains open.**

Copernicus includes canopy and buildings in EGM2008. Q01 PNG’s vertical datum is unknown. For numerical comparison use `Y = H − 44` m without datum conversion. Copernicus residuals span 3.24 m and change sign, so avoid constant shifts. [Q01](../Q01/SOURCES.md) found likely common PNG and Terrarium provenance. Similar readings cannot establish independent survey control.

## Reproduce outside project data

1. Download [Copernicus N58 E065](https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N58_00_E065_00_DEM/Copernicus_DSM_COG_10_N58_00_E065_00_DEM.tif) and [Mapzen Terrarium z12](https://s3.amazonaws.com/elevation-tiles-prod/terrarium/12/2790/1232.png) separately. The script checks both SHA‑256 values before reading.
2. Run from the root with Python 3.11+, GDAL (`osgeo.gdal`) and NumPy. The script uses pixel centers, bilinear interpolation, whole meters and native raster nodes along the common edge. A 1 m step adds no detail.

```sh
python tools/Q02/diagnostic_sources.py --copernicus cop30.tif --terrarium terrarium-z12.png --output-dir /tmp/q02-diagnostic
python tools/check_border_profile.py --neighbor Q02 --candidate /tmp/q02-diagnostic/Q02-north-copernicus-diagnostic.csv
python tools/check_border_profile.py --neighbor Q02 --candidate /tmp/q02-diagnostic/Q02-north-terrarium-diagnostic.csv
```

Obtain ground heights in a common system or explicitly select a common draft source for both cells. Then extract a profile from the separate Q02 model. Until then leave Q01 in place, avoid seam fitting and claim no Unity result.

[Copernicus DEM](https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/collections-description/COP-DEM) · [AWS Terrain Tiles](https://registry.opendata.aws/terrain-tiles/) · [Terrain Tiles attribution](../Q01/TERRAIN_ATTRIBUTION.md).

Produced using Copernicus WorldDEM-30 © DLR e.V. 2010–2014 and © Airbus Defence and Space GmbH 2014–2018 provided under COPERNICUS by the European Union and ESA, all rights reserved.
