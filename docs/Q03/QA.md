# Q03 verification | 2026-12-26

## Reproduce

Use desktop Python 3.12 from the project root. The frozen crops are sufficient. The optional coordination path reads neighbor profiles only. Never run remote claim or report commands for this delivery.

```powershell
python -m pip install -r tools/Q03/requirements.txt
python tools/Q03/repeat.py
python tools/Q03/edges.py
python tools/Q03/check.py C:/path/to/Tavda-coordination
python tools/assemble.py Q03 --out ../new-Q03-obj
python tools/Q03/render.py ../Q03-images
```

Rendering uses desktop OpenGL 3.3, Windows Segoe UI, ModernGL and Pillow. The model does not require rendering. The optional freeze.py also needs rasterio 1.4.3 and takes the OSM map JSON, original Terrarium tile, GLO-30 TIFF and coordinated GEDTM30 array in that order. It expects the frozen source hashes. New OSM responses may differ.

For an independent batch test copy Assets, ProjectSettings and Packages to a disposable project. Only in that copy, put tools/Q03/Q03Probe.cs directly in Assets and docs/Q03/profiles.csv in the project root. Run Unity 6000.3.30f1 with -batchmode -nographics -quit -projectPath pointing to that copy, -executeMethod Q03Probe.Run and a separate -logFile. The probe uses the existing mesh reader in the same assembly and a temporary collider. It leaves the source scene and loader unchanged. No live pipeline package added. Unity pipeline skill sections Before you start and Edit, compile, test informed isolation. No live Editor session was controlled.

## Results

- [SHA-256](SHA256SUMS) identical for 20 outputs across two complete runs. Q03 assembly read all four caches, 23,808 exterior triangles. Mesh bounds, GUIDs, source ownership, normals, positive areas, roof orientation, 51 estimated door widths and heights, wall clearances and furniture center clearances checked. Estimated doors are closed panels. Door placement is unvalidated.
- Loaded float32 ground union 90,000 m², computed gap and overlap 0.0 m². All 2,026.338 m of 11 clipped axes covered under 0.05 mm float tolerance. Visible and walk triangles identical after welding, 19,040 vertices and triangle centroids checked against the original height function, worst 0.000564 mm. The 180 actual boundary material intervals have no gaps, and 1,318 profile heights plus segment endpoints agree within 0.000356 mm.
- [Seam comparison](comparison.csv) uses union breakpoints. Preview W/Q02 353 knots, worst 0.000050 mm. N/Q04 354, worst 0.000052 mm. NW vs Q01 SE −0.00184 mm. Independent 30 m Copernicus draft W/N 301 knots each within 0.00045 mm. This verifies shared calculations, not survey accuracy. [Seven paired exits](exits.csv) match OSM ID, position, ground, surface height, width, opposite azimuth and OSM surface tag. West 46033689 at Z +29.74023 unpaired by Q02 scope. Five east and five south exits await Q14/Q12. [Material and shoulder intervals](edge_materials.csv) give actual Q03 colors. [West mesh check](west_mesh.csv) uses the supplied Q02 89c5401 ZIP (SHA-256 0e25191b18e1a8c6f8e9a3a662b5e5aedc1cdfef7aa48b9092251396f1b3c3e4) via tools/Q03/west.py with the archive path as argument. No overlapping ownership. Actual Q02/Q03 material intervals compared at their combined breakpoints. Max midpoint height difference 0.000363 mm. Kirova paving, shoulders and path match except float slivers below 0.01 mm. Two meaningful mismatches remain. At offsets 53.297–56.852 m from north near Zavodskaya, Q03 uses a full-width buffered approach, while Q02 ends its join with a shorter unpaved strip and shoulder. At 231.915–239.565 m Q02 has only grass opposite Uritskogo. No height fitting. Q04 material intervals unavailable at review. Full north strip matching, decals, flicker, cross-boundary colliders, protruding buildings and two-way crossings remain open.
- Isolated 6000.3.30f1 (2fdaaa454674), URP 17.3.0 batch process exit 0. Final log line below. The probe loaded the four modules, used the URP Lit shader reference and tested the welded floor against 1,922 interior samples on all axes except 274483442. Radius 0.30 m capsules tested static overlap against modeled solids. Near-edge points within 0.02 m skipped. No simulated movement, Player, Play Mode, GPU shader or cross-tile test claimed.
- Base-only tools/verify.py passed, including 17,010 Q01 samples and Atlas checks. After adding Q03 caches, the same verifier reproduced an assertion at tools/Q01/validate.py:34, counting all 16 .bytes files against the Q01-only 12. The set check at line 131 also uses a global glob. Integrator should restrict both checks to q01_*.bytes and test other manifests separately. No shared edits or test suppression.
- 26 embedded images decoded from the standalone review HTML. Desktop browser policy disallowed local file navigation, so live HTML interactions remain unchecked. Separate WebP views and OBJ/MTL accompany it. Rendered views are illustrative, unaffiliated with imagery providers.

```text
Q03_RESULT Unity 6000.3.30f1 URP 17.3.0 modules 4 triangles 23808 collider vertices 2471 road rays 1922 max error 0,0000076 m capsule overlaps 0
Exiting without the bug reporter. Application will terminate with return code 0
```

## Final issue register

Reviewed the historical orientation, lettering, missing road masks, door axes and terrain issues from the Atlas, WORKFLOW and Q01 review. North-up renders use −Z with +X right. No lettering added. No historical acceptance transferred.

| Issue | Disposition |
|---|---|
| Truncated expected GEDTM30 digest during setup | Corrected the missing hexadecimal character against the independently read file hash, restored checks and confirmed 361/361 PNG codes. |
| Separate clipping left 0.000843 m² uncovered and 0.000798 m² overlap | Noded boundaries together at 0.01 mm precision before triangulating, welded floor, tightened tests and repeated Unity. Zero measured area error. |
| One-sided lamp arms invisible from reverse angle and pole intersected sign | Solid arms and offset sign faces. Rebuilt and rechecked. |
| Old Pillow 9.5 text renderer crashed on Python 3.12 | Pinned isolated Pillow 13.0.0. All output images decoded. |
| Kirova lacked shoulders in first mesh comparison | Added 0.65 m shoulders, reran the full build and Unity probe. Zavodskaya terminus differs across 3.56 m of the west edge. Compare clipping at integration. |
| Uritskogo exit unpaired, missing Q04 material intervals, five clipped owned houses | Keep open. Coordinate with Q02 and integrator, compare real meshes before enabling. |
| Q01 global cache count prevents full combined validation | Reproduced in disposable copy. Integrator owns shared scripts. |
| Weak field evidence and conflicting slopes | No grade correction. Prioritize Gagarina and Proletarskaya, obtain level points in a common datum. |
