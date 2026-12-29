# SchoolCars wheel preview

Use only for the six S24 parking records V01-01 through V01-06 at Q01/291268462. V01-07 remains in the separate edge variant. District19 visual-review.csv, SchoolCars.png, identified missing wheel detail. The 2024-09-20 Esri World Imagery / Vantor Vivid WV03 evidence in docs/District15/Sources/V01/evidence.md resolves silhouettes only. The original stations are model estimates. The unbranded tread, molded ridge, recessed metal dish, hub, finish and loaded footprint are authored hypotheses. No source images or textures are included.

## Integration

With tools and tools/District15 on the Python path, call `District20.WHEEL.wheels.build_wheels(record)` for an original docs/District15/Sources/V01/placement.json object. Append the two returned material batches once to the CAR visual mesh. Each uses geometry.LAYOUT, opaque sRGB vertex colors, single-sided normals and local triangle indices. The runtime applies the original origin and yaw once. Preserve the original solid mesh separately. The pinned TavdaStudies.Attach uses the same mesh for rendering and collision when solid is true.

- Each station stays at (x, base + 0.305, −y) m. Each tire spans 0.194 m axially and 0.610 m vertically and longitudinally. A short loaded patch flattens the lowest arc, departing radially by up to 1.53 mm. The hub extends 0.145 m inboard for a modeled 7 mm overlap with the wheel well.
- The two batches total 6,592 vertices and 12,080 triangles per car. The old wheel subset had 1,904 triangles per car. Budget the increase of 61,056 visible triangles across six cars. Performance and rendered finish remain unverified.

## Replay

Use a single numerical thread. From the integrated checkout run `python -B tools/District20/WHEEL/check_wheels.py PATH_TO_PINNED_MAP`. The test reads the baseline from revision 92171e2e7e972a722d7db0bbd7ddc585fe150211. sources.sha256 hashes text after CRLF to LF conversion and binary files verbatim. Use an unchanged baseline if integration has updated the manifest.

The test checks two independent builds, local dimensions, world stations, closed directed edges, Euler characteristic, signed volume, face and vertex normal agreement, material layout and contact. Eleven negative controls cover exclusions, wrong inputs, lift, sinking, double yaw, missing faces and reversed winding. Batch hashes identify this replay environment.

[Per-wheel measurements](contact.csv) use zero-based stations in source order. Each loaded tread has three contact strips, 18 vertices and 12 contact triangles. For both the district walk mesh and the rendered Q01 ground and roads, the test clips overlapping projected triangles to the wheel's full world XZ bounding box, checks coverage and bounds each plane at the clipped corners. The entire box is flat on both surfaces at these stations. Positive signed gap means above ground. All 24 meet the 1 mm digital tolerance, with render gap −0.002945 mm and walk gap +0.000048 mm. This precision describes model agreement only.

For the current 25-cell checkout run `python -B tools/District20/WHEEL/check_wheels.py . --joined`. The joined fixture checks the six visual buffers, seven original records and the floor beneath all 24 wheel stations. Use `--pinned` against the original checkout. Inspect arches, contact shadows, culling and highlights from both sides in Unity. Verify date switching and cost on the target machine.
