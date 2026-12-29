# School parking | S24 visual study

Use the six 20 September 2024 placements at 29 Pushkina. The [register](../../District15/Sources/V01/placement.json) controls position, yaw, unit scale, footprint, tone and wheel centres. The [evidence](../../District15/Sources/V01/evidence.md) ties gate 2047562343 to school 291268462. The [Desktop review](../../District19/visual-review.csv) flags the simplified shells and flat glass in SchoolCars.

Esri World Imagery, Vantor Vivid WV03, 0.31 m resolution, stated accuracy 5 m. Each outline spans about 13-15 by 5-6 pixels. One pixel at each end can shift length by 0.63 m and bearing by about 9 degrees. The registration residuals span 0.839-9.291 m. Keep 2021, undated and 2026 observations separate. Retain [map attribution](../../SOURCES.md) and [elevation credits](../../Q01/TERRAIN_ATTRIBUTION.md). No third-party image pixels are embedded.

| ID | Approx. plan in metres | Observed tone and limit | Inherited crown parameter |
|---|---|---|---|
| 01 | 4.166 x 1.738 | Light end blends into dirt | 1.46 m |
| 02 | 4.234 x 1.801 | Dark, tree shadow | 1.47 m |
| 03 | 4.178 x 1.691 | Dark narrow outline, weak roof | 1.45 m |
| 04 | 4.715 x 1.865 | Light southern strip, uncertain school end | 1.49 m |
| 05 | 4.255 x 1.770 | Dark beside 06 | 1.46 m |
| 06 | 4.644 x 1.833 | Light roof and pale street end | 1.48 m |

The prior V01 procedural sections supply the shoulder tapers, longitudinal roof breaks and crown parameters. The District 19 one-car study informed the well and hub interface. Build directly in local Unity metres (+Y up, -Z toward the school before yaw). Apply the registered transform once. The front remains unknown. Clear street-end lamps and red school-end lenses are illustrative. The roof, posts, six recessed panes, door seams, pulls, grille, wheel wells and finish are authored hypotheses. No model, brand or plate identification.

The body is a single closed surface including the floor, lamp lenses and glazing. Vertex albedo stores sRGB bytes. FieldSurface converts to linear. Retain pale #d7d8d4 and deep #393d42 paint with inherited roughness/metallic 0.30/0.23 and 0.32/0.22. Lower-roughness dark glass remains opaque with back-face culling. Satin hardware, weather seals and lens tints use separate scalar finishes. No albedo or normal textures, transparency or cabin interior.

## Integration

Run the parking builder on the existing Details index with one numerical thread. It preserves all seven original solid records. The independent District 15 source-pack compiler still targets its historical inputs. Verify the current index and the retained colliders with the joined WHEEL check.

```powershell
python -B tools/District20/CAR/parking.py
python -B tools/District20/CAR/check.py
python -B tools/District20/CARQA/check_car_body.py Assets/StreamingAssets/Details/index.json
python -B tools/District19/Materials/check_materials.py
```

Each study keeps its original solid TVD1 as collision only. The new -visual.bytes buffer supplies the one renderer. The historical specialist pins describe the unchanged solids. [Results](results.json) pin the six new visual payloads and ordered material bindings. Run the body check on every rebuild. Review changed inputs before updating the pins. A fold in the initial bumper grid raised its top row past the hood. Only lamp rows now sweep upward. The check tests outward end faces separately from shell closure.

Offline replay measured 90,456 body triangles, 162,936 visual triangles including wheels, 137,136 more than the six original combined meshes. The projected arch-edge check covers the sampled return around a 305 mm nominal tire. It does not simulate suspension or certify physical contact. The preserved collision surface can differ from the new visible contour.

The first light body almost concealed the lenses. The revision adds recessed reflector bowls, dark seals, amber corner strips, divided rear lenses, grille recesses and hood seams. The visual models keep the original dimensions. Mirrors remain omitted. Both ends are provisional. The 24 lamp assemblies passed the outward-face check on the six vehicles. The visual wheel vertices and indices match the first pass.

Replay SchoolCars at (-1209, 51, -283) toward (-1223, 36, -309), vertical FOV 42 degrees. Inspect both ends, side panes, oblique highlights, wheel openings and underside with production culling. Test 0 to 5 to 1 to 0, disable and restore parking, verify six regular studies plus the original seventh only in frame 5, and check one collider per active vehicle. Confirm frame time, lighting, near clipping and owner acceptance separately.
