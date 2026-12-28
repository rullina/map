# T12 · Seven unsupported crowns behind 57–59 Kirova

**Hold all seven.** No reviewed view locates a woody base or connects it to a T12 envelope. Keep the existing leaf meshes in the aerial diagnostic only. No support geometry, contact proxy, collider, replacement or new suppression. A terrain pivot gives a transform, not a stem observation.

![Projected plan and ground-relative profiles of all seven T12 meshes](clearance.png)

## What the views establish

The reported angular silhouettes were generated previews. The [T12 survey](../../District15/Sources/T12/evidence.md) identifies the responsible projections. This review tests the separate canopy studies against district revision `308c627be6149702612258d82ec5e3fb83acad2b`. Scope is Q01 QC3, X [−1138, −1116), Z [−245, −206) m. June 2019, June 2024 and September 2024 remain separate.

- The 20 September 2024 Vantor WV03 reference resolves patches at about 0.316 m per displayed pixel. Its reported accuracy is 5 m. Three registration residuals range from 0.45 to 0.82 m, with a 6.09 m northern holdout. The 15 April 2021 WV02 view does not separate southern stems. Undated overhead imagery cannot establish persistence. Possible shadows give no base coordinates.
- The [June 2019 C and B views](../../District15/Sources/T02/pass2/evidence.md) show a fork by the gate. Replaying the paired picks at 1280 × 720 with the fitted 57 facade cameras places all seven tips and the aperture in Q02. C uses bearing 14°, vertical FOV 13°, corrected pitch +0.2°. B uses 348°, 12°, +3.3°. Nominal XZ agrees with the archived fit within 0.1 mm computationally. Repeating with both ±5 px facade fits leaves at least **36.97 m** between the combined seven-tip plan hull and any T12 mesh hull. This excludes the gate match within those fits. Absolute registration remains uncertain. The aperture is excluded from the tip hull.
- The [11 June 2024 frontage study](../../District15/Sources/T02/pass2/evidence.md) places shoots by the pale run and steel fence. Both compiled shoot hulls remain over 48 m from all T12 hulls. The September 2014 side views have intervening fencing, buildings and vegetation. The 2023, 2025 and 2026 Mirrors observations in the T12 survey do not expose the rear bases. These findings use archived observations, with no new street capture.
- In the archived K comparison at XYZ (−1134, 38.719, −145), bearing 4°, pitch +5°, vertical FOV 45°, 1344 × 814, the same foliage projects behind different foregrounds. Recounting mask pixels at alpha ≥128 in crop (364,313,620,263) gives 6,049 with the view open and 63 with the historical frame. These are Blender visibility tests. The open foreground is an experiment. Neither establishes a dated rear stem.

## Per-envelope disposition

The gap is the minimum vertex height above rendered terrain. Plan interpretations follow the September reference. All heights and distances below describe the diagnostic model.

| Stable ID | Gap, m | Evidence and outstanding question |
| --- | ---: | --- |
| T12-S1 | 0.812 | West edge blends into shade. The old generated tree on the margin cannot locate a base. |
| T12-S2 | 1.099 | Distinct cap and narrow notch. Trace the visible base independently of the northward dark streak. |
| T12-S3 | 1.403 | Broad tip beside Q02. Resolve seam ownership from a base before any replacement. |
| T12-W1 | 0.299 | Low merged belt with an eastern spur. A small air gap does not establish ground cover. |
| T12-W2 | 0.656 | Multiple lobes beside the pale cover. Individual count and support remain unknown. |
| T12-N1 | 0.721 | Weak patch near the roof apron. Confirm separation from the background. |
| T12-N2 | 0.422 | Shade or herbaceous cover remains plausible. Confirm woody growth first. |

[Exact placements and hashes](checks.json) preserve the [source transforms](../../District15/Sources/T12/placement.json). Add origin once in metres, east/up/south, yaw zero, unit scale. Each GLB is separate in the archived T12 pack. The editable source remains T12.blend. Null support IDs and positions mean unknown. Do not instantiate the pivots.

## Offline checks

All 725,328 indexed vertices and 725,328 triangles in the seven TVD1 buffers were checked. Ground and walk heights use the Q01 and Q02 triangle planes at each XZ. For each envelope the lowest leaf Y exceeds the highest ground or walk Y inside its bounding rectangle, even before using the narrower footprint. The smallest conservative separation exceeds 0.178 m. Across the samples the two surfaces differ by less than 0.001 mm and the pivots miss terrain by less than 0.01 mm. Those tolerances concern digital alignment only.

Only S3 crosses Z −206. Its 8,132 Q02 vertices extend 0.7282 m south. The [T02-SM1 study](../../District15/Sources/T02/pass3/placement.json) is 5.8996 m away between convex plan hulls. Leave the overhang intact, with no Q02 duplicate.

The [selector](../../../Assets/Scripts/Tavda/TavdaStudies.cs) enables `outline` additions in enabled frame 6 only. Frames 0–5 and disabled studies exclude these additions. This is a source and index check. No Unity, Player, performance or owner acceptance is implied.

From the repository root with the [Q01 dependencies](../../../tools/Q01/requirements.txt), run the following with one numerical thread. Optional `--sources` takes the historic Tavda-Map root for source hashes and nominal pick replay. Optional `--output` writes a separate chart and report on Windows with Segoe UI. The default checks the committed results.

```powershell
$env:OPENBLAS_NUM_THREADS = $env:OMP_NUM_THREADS = $env:MKL_NUM_THREADS = '1'
python -B tools/District19/V12/audit.py .
python -B tools/District19/V12/test_audit.py .
```

Reopen one ID at a time with authorized, dated views from two separated positions showing the same base, fork and canopy against fixed controls. Start with S2 and S3. Confirm terrain contact, seam ownership and separation from the frontage. Keep unsupported states available for comparison. HQ owns integration and runtime checks.

Derived positions © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). [Terrain attribution](../../District15/Sources/T12/TERRAIN_ATTRIBUTION.md). Provider images remain with their owners. The chart uses only project mesh coordinates.
