# Q02 · Standalone draft terrain

The 300 × 300 m draft uses 30 m spacing, 121 vertices and 200 triangles. It contains terrain alone. Q02 remains outside Unity.

## Source and limits

Use the [Copernicus DEM GLO‑30](https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/collections-description/COP-DEM) file verified in [source diagnostics](T06_SOURCE_CHECK.md). This surface model does not establish bare ground. Bilinear sampling on a regular grid gave 79.01–83.17 m at nodes. Model spacing adds no source accuracy.

OBJ uses meters, X east, Y up, Z south and the northwest corner as X/Z origin. Y equals source EGM2008 height minus 44 m without datum conversion. OBJ has no georeferencing. Triangle normals point upward. SVG uses the same grid without vertical exaggeration.

Generate the grid before reading Q01. The maximum difference between its north edge and Q01 south was **1.636 m** across 331 combined comparison nodes. Linear interpolation between 11 draft vertices adds no source samples. The unknown Q01 vertical datum precludes fitting or shifting for acceptance. Many Mapzen Terrarium readings resemble Q01, but likely common provenance prevents independent survey confirmation. **T-06 remains open.**

## Reproduce

1. Obtain GLO‑30 from [source diagnostics](T06_SOURCE_CHECK.md). The generator checks SHA‑256.
2. Use Python 3.11+, GDAL (`osgeo.gdal`) and NumPy. Run from the repository root with a new output directory outside the repository.

```sh
python tools/Q02/draft_terrain.py --copernicus cop30.tif --output-dir /tmp/q02-terrain-draft
python tools/Q02/test_draft_terrain.py -v
```

Outputs include `Q02-terrain-draft.obj` for 3D viewing, `Q02-terrain-draft.svg` for browsers, `Q02-terrain-draft.json` for settings and diagnostics, and `README.txt` for attribution. Synthetic tests need no raster, NumPy, GDAL or Unity. Re-export with identical inputs produced identical bytes under Python 3.13.5, GDAL 3.10.3 and NumPy 2.2.4.
