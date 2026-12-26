# Q17 terrain and road evidence

District 8c99b0e6cc8c983e0667c72e6f687e17587fa1df. The original evidence ZIP SHA-256 is 99f716954bef17fd3d3e337e85d4d8863f2c30cac2c6103811c10cac1d326dd0. The generator reads the pinned private OSM extract and Terrarium tile from the preceding survey. The input register pins hashes. [Sources](sources.csv) · [Inputs](inputs.json)

## Ground

Q17 covers X [−769, −469), Z [−1106, −806) m. Shared boundary geometry includes both ends. X increases east and Z south. Y increases upward. H = 44 + Y. WGS84 conversion uses X = (longitude − 65.274283) × 58918.784086 and Z = (58.043420 − latitude) × 111319.490793.

The z12/2790/1232 Terrarium tile matches all 361 Q01 reference codes after floor quantization. Each source sample uses floor((H − 44) × 65535 / 70) × 70 / 65535 for Y. Use the signed result from the extended tile. Grid origin is (−1394.2440508806262, −530.8935812133077) m and spacing is (20.26774951076321, 20.274579256360077) m. Every emitted face follows the Q01 planes split at u + v = 1. The driver nodes all adjoining material faces and native triangle lines together before triangulation. This preserves crossfall through asphalt, shoulders, footways and paint. Elevation datum and physical road detail remain uncertain.

The baked mesh spans H 56.999–65.150 m. Gorkogo falls 1.313 m from west to east over 309.570 m. In the frozen survey the Copernicus DSM rises 4.131 m on that axis. Trees, structures and sensor differences may influence the comparison. The physical grade remains unresolved. Retain the Q01 district surface until leveled controls are available at both crossings and mid-block. The Q17 portion of the south park walk falls 1.431 m northbound in 89.602 m. The earlier 94.778 m trace includes 5.176 m inside Q16. [Signed grades](grades.csv) · [Mesh samples](stations.csv)

The 443 center and margin samples check drainage continuity against native elevations, including endpoints and bends. Positive offset is left in source direction. A puddle on the north verge is visible in the July 2026 view. Its depth, drainage path, culvert position and any engineered ditch remain unmeasured. The candidate follows source slopes throughout. [Cross sections](drainage.csv)

## Road widths and surface decisions

All 28 OSM highway ways in the frozen context were evaluated with their full buffers before clipping. Five lines and one pedestrian area contribute to this tile. None of the outside-only axes have strips touching Q17. The closest excluded footway 142907023 is 3.720 m south at its nearest point. Tests separately exercise a crossing with both endpoints outside, an outside centerline whose strip enters, a shoulder-only overlap, a tangent and a miss. [Width register](widths.csv) · [Actual coverage](coverage.csv)

- OSM 129088224 has an asphalt tag. The 7.0 m width follows the Q20 tertiary convention. Three apparent transverse widths range from 7.07 to 8.30 m. The narrower section has the clearest two edges. Shadows and adjoining garage aprons blur the others. Treat the estimate as provisional.
- Service 275893981 has unknown surface. Three image sections give 3.47–3.50 m of visible pale core. Use the Q20 estimate of 3.6 m with 0.65 m transition strips on both sides. The shoulder width and unpaved material are modeling conventions. Q18 independently exports the same cuts and reports Q17 as its width source.
- The three footways use Q16’s 1.7 m sidewalk convention. Actual widths and pavement types remain open. The original plan traced the perimeter of way 236035113. Its area=yes tag identifies a pedestrian polygon. The mesh covers its full 144.347 m². Park tracks visible in 2024 have unconfirmed limits and south connections. The known footway stops 32.44 m from Gorkogo’s centerline.
- The rest of the terrain carries the district base material terrain_grass. The material key does not establish vegetation cover. Ballast, rail hardware, yard finishes, buildings and vegetation require separate evidence and ownership. The reported low-poly vegetation behind 57–59 Kirova belongs to another cell. Each tree or shrub requires an individual dated record and model before placement. Q17 activates zero plant assets.

Approximate width checks use vertical image sections, converted back through zoom 18 Web Mercator and projected perpendicular to each OSM tangent. The 2024-09-20 WV03 and 2021-04-15 WV02 dates were verified at five points per mosaic in the frozen survey. Nominal resolutions are 0.31 m and 0.50 m. The reported positional accuracy field is 5 m for each. Image edges and exact road dimensions remain uncertain. [Section picks](width_checks.csv)

## Paint

Four June 2019 panoramas face 104° along the same fence and rail-side garages. The viewer showed 1,318 × 758 pixels at 75° and −12° pitch. I marked visible white center dashes individually. Seven paired endpoint observations use the projected camera displacements of 10.64–10.69 m. Assuming a locally planar road and a vertical 75° field, the pinhole fit gives a median effective height of 2.57 m. It is an approximate scale control. Cross-view endpoint spreads reach 0.70 m before GPS, pitch and road-axis errors. D1 has one view. D4 has a paired far end only. The fitted height uses that far end as its median control, so zero residual there is by construction.

The five dated dashes occupy stations 227.23–261.59 m east from the west cut. Individual lengths are 1.80–2.14 m. Widths are roughly 0.09–0.11 m from four to nine pixels. The modeled lateral position follows the OSM axis. The true lateral offset remains unresolved. The dashes partition the surface without raising the ground or adding another collider. Yandex Mirrors confirms broken white center paint in the wider corridor on 2026-07-10. The image cannot establish the survival of any 2019 endpoint. Treat this as a mixed-date candidate. Exact paint extents elsewhere, including the 2026 edge line, remain open. [Camera links](paint_views.csv) · [Paired controls](paint_controls.csv) · [Paint observations](paint.csv)

## Verification limits

The offline checks compare the baked Q01M triangles and walk list, signed normals, full plan union, native plane intersections, material coverage, 1,334 border samples and reciprocal source exits. The station spacing of 1 m samples the existing mesh. It adds no field resolution. [Tests](tests.json) · [Neighbor checks](neighbors.json) · [Official district checks](district_check.json)
