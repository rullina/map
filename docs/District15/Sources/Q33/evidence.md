# Q33 | Ground sources and limits

26 December 2026 · District 8c99b0e6cc8c983e0667c72e6f687e17587fa1df · Dry road study. Use September 2024 overhead context and July 2026 road observations separately. All review images stay with the providers. No extracted textures, private images, faces, plates or detailed property claims are included.

## Control

- [OpenStreetMap extract](https://api.openstreetmap.org/api/0.6/map?bbox=65.2658,58.0423,65.27195,58.04555) retrieved 2026-12-26. © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright). The derived OSM database in [inputs.json](inputs.json) and road tables is supplied under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). The extract digest, road versions, edit dates, nodes and full projected lines are frozen. Editing dates do not date road conditions. The 53 nearby building outlines constrain surface edges only. No ownership, mesh or collider is assigned to any building.
- X = (longitude − 65.274283) × 58918.784086. Z = (58.043420 − latitude) × 111319.490793. +X east, +Z south, +Y up. World H = 44 + Y in metres. Include minima, exclude maxima for ownership. Share exact boundary geometry.
- [Aerial A](https://services.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/export?bbox=65.2661,58.0424,65.2716,58.0454&bboxSR=4326&size=1024,1055&imageSR=3857&format=jpg&f=image) and [point metadata](https://services.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/identify?geometry=65.2688688,58.0439231&geometryType=esriGeometryPoint&sr=4326&layers=all&tolerance=1&mapExtent=65.2661,58.0424,65.2716,58.0454&imageDisplay=1024,1055,96&returnGeometry=false&f=pjson). Esri World Imagery, Vantor Vivid WV03, object 3892353, acquired 2024-09-20. Native 0.31 m, reported accuracy 5 m. North up, about 0.317 m per display pixel. Continuous picks from NW corner, inverse EPSG 3857 using returned extent in probes.py. The four northern and middle road junctions plus the westbound Srednyaya opening differ by 2.14–7.18 m from OSM. Two separate southern checks differ by 6.28 and 6.84 m. [Seven controls](controls.csv) share one image. No common translation applied. Require independent surveyed control for precise paint or kerb placement.
- [Aerial B](https://services.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/export?bbox=65.2659,58.04185,65.2703,58.04345&bboxSR=4326&size=800,550&imageSR=3857&format=jpg&f=image) and [south metadata](https://services.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/identify?geometry=65.2681,58.04265&geometryType=esriGeometryPoint&sr=4326&layers=all&tolerance=1&mapExtent=65.2659,58.04185,65.2703,58.04345&imageDisplay=880,604,96&returnGeometry=false&f=pjson). Same acquisition, about 0.324 m per display pixel. Separate parallel pavements with a broad central strip, two breaks near the respective ends of the long north-side block and a narrower route partly screened by tree rows. The south view extends outside Q33 for identification only. Shadows obscure continuity of the narrow path. Aerial A shows broad pale Kuybysheva, contrasting wheel tracks on Pushkina and a fork near the Sennaya approach. Extra track limits and access rights are unknown.

## Directional street evidence

Yandex road photographs taken 2026-07-08. Approximate travel bearings from OSM, pose from map and visible context. Links use map centers. Camera height and exact station are unknown.

- [2996865369](https://yandex.ru/maps/20685/tavda/?l=mrc&ll=65.267053%2C58.042904&mrc%5Bid%5D=2996865369&mrc%5BsegmentIndex%5D=100&z=19), west about 286°. Kirova at the approach to Srednyaya. The corner shop and side opening align with the break across the central strip. Broken divider, edge line, worn asphalt, light apron and priority sign visible. Surface continuity across the entire median link remains uncertain.
- [2996822270](https://yandex.ru/maps/20685/tavda/?l=mrc&ll=65.266611%2C58.042629&mrc%5Bid%5D=2996822270&mrc%5BsegmentIndex%5D=100&z=19), east about 106°. Median row on the left, blue and red roofs on the right before the taller block. Broken lane divider, solid median edge and an uneven pale parking shoulder. Parked vehicles hide part of the pavement edge.
- [2996865306](https://yandex.ru/maps/20685/tavda/?l=mrc&ll=65.268988%2C58.042611&mrc%5Bid%5D=2996865306&mrc%5BsegmentIndex%5D=100&z=19), west about 287°. Approach from near or beyond the south limit. Long balcony frontage on the right, opening between trimmed rows on the left. Patched asphalt, worn lane paint and a pale verge. Position relative to the Q32 line is approximate.

[Access record](access.json) includes unconfirmed interior views. None of the inspected frames establishes a zebra crossing location. No mapped highway crossing, drainage way or tagged curb was identified within the cell in this extract. Keep pedestrian junctions at grade. Leave transverse paint, lane dashes, turn radii, drainage depth, surface damage and verge microrelief open. The observed lane markings need separate visual work. No extra raised surfaces or speculative dips.

## Ground interpretation

[Roads](roads.csv) lists all 18 lines and [junctions](junctions.csv) the 17 shared nodes. No width tags. Two one-way asphalt ways retain Q14's 7.5 m widths. Their distinct west exits are Z 44.8724 and 83.0607, with asphalt footway 128818929 at 63.8075. The separate frontage path 129103867 runs north of the westbound pavement. Srednyaya crosses the median path at node 1450344089. The southern Sennaya link starts at node 1422529524 and only 1.72 m of its axis enters Q33. Its crossing of the central path lies beyond this tile. Sennaya north becomes a footway at Kuybysheva. Gate node 3432837025 on way 336216132 nearly coincides with the east edge. No gate geometry or passability decision.

Keep Q14's median width 2.4 m and Pushkina 6 m. Use 5 m for Kuybysheva and remaining residential ways, 3.5 m for service and 1.7 m for other paths. The sand tag on 129834803 retains Q14's unpaved_estimate rendering. Gravel is a proxy for unpaved, including the Srednyaya connector whose approaches look lighter and possibly sealed in 2026. Asphalt takes priority at the two carriageway junctions. Unknown service surfaces use unpaved_estimate. No field measurements establish these widths or materials.

Buffer entire lines with flat caps and mitred bends. Union vehicle ribbons before adding the 0.65 m estimated shoulder. Remove footprint interiors from the shoulder. At the end of path 238270802, trim the 0.01155 m² cap wedge beyond the oblique wall at node 2461168039. Exact input overlap is zero. Float32 contact extends roughly 0.003 mm into the double precision polygon 128819013, area 0.000002206 m². The walk surface remains continuous. All material names and RGB use the Q01 palette. terrain_grass is a background material only.

## Elevations and grades

[Mapzen Terrain Tiles](https://registry.opendata.aws/terrain-tiles/) · [Terrarium 12/2790/1232](https://s3.amazonaws.com/elevation-tiles-prod/terrarium/12/2790/1232.png) · [full attribution](TERRAIN_ATTRIBUTION.md). Global GMTED2010 and SRTM data courtesy of the US Geological Survey. Preserve all notices. Decode H = 256R + G + B/256 − 32768. Floor (H−44) × 65535/70, then Y = code × 70/65535. All 361 Q01 codes at pixel origin (104,163) match. Q33 uses 17 × 17 codes from (149,179), offsets (45,16). Native spacing 20.26774951076321 × 20.274579256360077 m, rows south, split u+v=1. Unknown source mixture, date and vertical datum. Mesh agreement measures digital continuity.

[GEDTM30 v1.2.0](https://doi.org/10.5281/zenodo.18887460), Yufeng Ho and Tom Hengl, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Bilinear check on the local Q04 diagnostic block. Possible shared inputs. No datum adjustment or terrain blending. [Grades](grades.csv) follow OSM node order. Reverse signs back along the route. [Stations](stations.csv) include signed 10, 25 and 50 m differences. [Cross sections](roadside.csv) sample every 10 m from station 5, either side of the vehicle axis. Other surfaces can take priority near junctions. These intervals add no elevation detail.

| Direction | Length m | Native change m | GEDTM30 change m |
|---|---:|---:|---:|
| Kirova westbound | 178.54 | −0.821 | −1.050 |
| Kirova eastbound | 39.66 | −0.178 | +0.871 |
| Median path west | 113.68 | −0.667 | −0.183 |
| Srednyaya north from eastbound carriageway | 309.13 | −7.001 | −8.014 |
| Sennaya north to Kuybysheva | 114.36 | −1.940 | −0.261 |

Opposite grade signs on eastbound Kirova, the short Sennaya link and two service axes preclude drainage conclusions. [Views](views.csv) gives proposed 1.72 m level checks along the axes in both directions. These are camera presets only.
