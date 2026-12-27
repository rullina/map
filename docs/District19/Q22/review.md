# Q22 · 30 Kuybysheva · September 2014

**September 2014 inspection available.** The [Editor checks](../Desktop.md) covered roof and wall hits, the 348-triangle collider and final reset. Use the unchanged Model16/Q22 sources for Q22-274846127. The mapped corner, three September 2014 views and neighboring 32 support the identity. Registration and hidden geometry remain provisional. No owner approval.

## Import

Use the pinned District 18 base in [findings.json](findings.json). From the repository root, set `TAVDA_BASE` to the clean baseline and `MODEL16` to the archive containing Q22. Use PowerShell and a fresh writable stage outside both inputs. The Model16 folder and its sibling survey tree must retain their relative paths. The script forces single-thread numerical libraries and stops on input or output drift.

```powershell
$base = $env:TAVDA_BASE
$asset = "$env:MODEL16/Q22"
$stage = Join-Path ([IO.Path]::GetTempPath()) ([guid]::NewGuid().ToString("N"))
python -B tools/District19/Q22/check.py $base $asset $stage
```

- The standalone stage holds one parcel row, mesh and texture files and findings. The joined builder reads the original placement and pins the absent proxy ID. It applies the provisional turf binding only to the six garden triangles.
- Source placement.replace stays ["274846127"]. The ID is absent from the 24 loaded house inventories. Only q22_ground.bytes overlaps the visual bounds among 77 module records. Keep the earlier modules and omit the runtime replaces field. Stop if a new matching proxy appears.
- Place once at (−1919.75, 22, −597.5) m, yaw 0°, unit scale, +X east and +Z south. The local 18° orientation is baked. Terrain uses its own (−1819, 22, −656) m origin. Use the solid export alone for collision, retain CPU data for cooking and switch both layers together.
- The District15 importer preserves all 53,436 visual and 348 solid triangles. All 11 collider nodes have closed oriented edges and positive volume. Both payloads have zero degenerate or opposing faces. All 52 visual maps match the original pixels. Use double-sided 0.46 masks only for Canopy, Gold and LimeLeaf. The six G01 soil triangles derive from 2021 and 2024 interpretations. The staged row reuses provisional Turf maps at identical 2.8 m scale on this batch alone. Geometry, UVs and source bytes remain intact. Use the source Clay binding only in a separately labeled hypothesis.
- Frame 0 retains the ordinary mixed-date background. Only the inspected property is dated September 2014. Keep the 2018 fence, car and altered loft out. No sign mesh, traffic sign tag in mapped context, or legible address board in the reviewed previews warrants adding lettering. Use the address and epoch in the inspection label.

## Measured limits

The four building boxes cover 265.140 m². The mapped polygon covers 264.795 m² but shares only 144.742 m² (intersection over union 0.376). The mapped rectangle runs crosswise to the observed roof. Keep this mismatch visible. Do not rotate the asset to fit. All 63 other mapped outlines clear. Solid gaps are 13.696 m to 32 Kuybysheva and 18.452 m to 11 Michurina. Nearest cell edge is 38.702 m away. Residential boundary 93323517 crosses both open leaves in plan. No fence is loaded there. Do not extrude a continuous barrier across this opening.

Grade offsets in findings.json use all unique overlay vertices and each solid's lowest vertex band (0.2 mm). At those samples the maximum district walk versus native terrain difference is 0.000000391 m. Overlays sit 4–5 mm high. Gate bottoms clear by 81–130 mm. Solids clear roads including shoulders by 5.778 m. Visible geometry clears the road core by at least 0.649997 m. The grass and rut edges touch the shoulder. The projected slivers measure 1.349e-6 and 1.347e-7 m². The former exceeds the 1e-6 m² diagnostic. The source clips to grass before float32 export. Neither reaches 1 μm into the shoulder. Keep this residual explicit and inspect at grazing angles. No pose shift or road removal.

## Desktop replay

Full-precision world XYZ, directions, lengths and hits are in findings.json. Preserve the front eye and target. Eye height is 1.719999974 m above district walk. At 1600 × 900 use 80.504543795° vertical FOV to preserve 112.8° horizontal framing. The 1000 × 510 preview has a different aspect. Yaw 344.992801°, pitch 0°. After the district reflection the garage is left and timber windows right.

| Probe | Visible surface | Collision |
| --- | ---: | ---: |
| Roof from Y 34, downward | Y 27.571000 | Y 24.872007 |
| Front wall | 2.667378 m | 2.680000 m |
| Gate center | clear 6.47 m | clear 6.47 m |
| Garage leaf | 8.410000 m | 8.480000 m |
| East open leaf | 0.737812 m | 0.692289 m |
| West open leaf | 0.874323 m | 0.825262 m |

The flat collider protects the exterior below the gambrel. It does not support precise roof contact. Both exports clear 60 approach segments across five lateral offsets and four heights, with 3.690 m between posts. Two 14 m rays pass through the 10 mm and 16 mm joints beside the garage. Inspect light leaks. No physical passage through those joints is implied.

Reviewed the eight original CPU previews. Front, east and gate show two open leaves, twin tracks and a closed garage. West shows the unobstructed loft, detail shows window returns, and rear, overhead and oblique show the provisional closure and original soil patch. They exclude neighbors and show the original Clay binding. The rear entry, hidden openings, fence ends, tree density, utilities and garden remain unverified. No interior. HQ should repeat all rays in Editor and Win64, check masks, normal response, shoulder flicker, direct switching, restored baseline, neighbor state and actual walk and drive passage. Compare the revised G01 appearance. Owner review remains separate.

## Evidence and rights

Retain Model16/Q22/evidence.md, registration.json, cameras.json, materials.json and the Q22 survey. Google Street View G14-F/E/W (September 2014) informs the exterior. G18-W (July 2018) documents later changes. Esri Wayback B21 (15 April 2021) and World Imagery A24 (20 September 2024) constrain alignment with several metres of uncertainty. No third-party images included. Original procedural materials. Geodata © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). Preserve Q22/pass2/TERRAIN_ATTRIBUTION.md for [Mapzen](https://github.com/tilezen/joerd/blob/master/docs/attribution.md), SRTM and GMTED2010 courtesy of USGS.

Astra High is recommended for joined visual review.
