# Q32 ground and seven Q33 crossings

27 December 2026. [Pinned baseline](baseline.json). One 300 m square, X [-469,-169), Z [94,394). East +X, up +Y, south +Z, H = 44 + Y metres. Boundaries share geometry. Ground only, with no property ownership or access claims.

## Replay

Overlay the files on the baseline in a working copy. Use the versions in tools/Q01/requirements.txt, GEOS 3.14.1 and one numerical thread. Run from the repository root with assertions enabled. Keep the original 24-cell District15 bake during the reference gate.

~~~
python -B tools/District20/Q32/ground.py
python -B tools/District20/Q32/check.py
python -B tools/District19/Edge/edge.py --candidate
~~~

Ground generation reads the [Q32 source cache](../../tools/District20/Q32/inputs.json) and Q01 palette. The District19 fixture is only a test input. The Q33 ground and check scripts supplied the mesh and validation conventions. The generator writes one Q01M v1 module plus metadata, a welded walk surface in the override, [axis measurements](roads.csv), [seams](seams.csv), [four profiles](border_heights.csv) and [mesh sections](edge_materials.csv). Apply origin_world once. No district activation occurs.

## Data and assumptions

- [Map response](https://api.openstreetmap.org/api/0.6/map?bbox=65.2655,58.0394,65.2723,58.0431) retrieved 2026-12-27. © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright). The derived OSM database and road tables are available under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). The cache preserves full referenced road nodes, projected points, way versions, edit dates, selected markers and 42 nearby building constraints. OSM edit dates do not date conditions. No independent ground control. The query includes a margin of at least 48 m. A map API window may miss a way with no node in that window.
- [Mapzen Terrain Tiles](https://registry.opendata.aws/terrain-tiles/), [Terrarium 12/2790/1232](https://s3.amazonaws.com/elevation-tiles-prod/terrarium/12/2790/1232.png). GMTED2010 and SRTM terrain data courtesy of the U.S. Geological Survey. Retain [all notices](TERRAIN_ATTRIBUTION.md). Actual mixture, dates and vertical datum unknown. Decode 256R + G + B/256 - 32768, floor (H - 44) × 65535/70, then convert codes to Y using 70/65535. Crop 17 × 17 from pixel (149,193), offsets (45,30) against Q01. Native spacing 20.268 × 20.275 m, rows south and diagonal u+v=1. All 361 Q01 samples and 51 overlapping District15 samples agreed. No relief exaggeration.
- Raw digests in inputs.json. With those exact original files, run `python -B tools/District20/Q32/freeze.py . SOURCE.osm TERRARIUM.png` to recreate the cache. A new API response requires review. Offline replay needs neither raw file.
- All 32 returned highway lines lack width tags. Buffer complete lines with flat caps and mitred joins before clipping. Estimated widths in metres are 7.5 per Kirova carriageway, 6 for tertiary roads, 5 residential, 3.5 service, 2.4 for the median walk and 1.7 for other footways. Remove building interiors from the 0.65 m vehicle shoulder. Resolve asphalt, unpaved mapped as gravel, unknown vehicle surface, footway, shoulder and background grass in that order. These are proxies. No striping, drainage depths, curbs, property surfaces or gate operation inferred.
- 21 axes enter Q32. Way 231168080 misses the south edge by 1.5404 m but contributes 1.3444 m² of raw ribbon before overlap. Source markers include signal crossing 1450316682, bus stop 1426717426 and gates 2395784284 and 2461168012. They are evidence only.

## Checks and remaining work

[Geometry](checks.json) covers 90,000 m² once with 2,912 upward triangles. The 1,556 welded vertices reproduce all rendered faces. Heights range from Y 36.9990 to 40.9992 m. Maximum modeled grade 6.975%. [Material areas](areas.csv) and [width comparisons](width_checks.csv) include all six materials. Across 2,441.682 m of axes the float32 pavement residual is 0.0038 mm total. All 2,475 vertical station checks passed. Ground coverage is continuous. Two rebuilds with different hash seeds reproduced [14 files](repeat.sha256) byte for byte, including the frozen inputs.

[Edge candidate](edge.txt) passed seven reciprocal north exits and the actual Q33/Q32 mesh across 52 knots. Peak height gap 0.0003 mm and no material or RGB disagreement. This measures numerical continuity. The east, south and west boundaries have 10, 5 and 3 open exits to Q59, Q31 and Q13.

[Walk-mesh probes](approaches.csv) sampled each approach at intervals up to 0.1 m within 6 m of the seam. Sennaya 46033709 stops 1.723 m into Q33 at its mapped junction. Srednyaya 46033707 extends beyond the pair by 0.0146 m² in Q14 and 3.0648 m² in Q13 at full road width, before shoulders. Leave full-width traversal open. The 6.98 mm shortest mesh edge warrants a collision cooking check. [Nine sectors](sectors.csv) record 3 × 3 sample ranges and proposed center eye heights. Overhead, eye-level, Unity, physical traversal, performance and owner review remain open.
