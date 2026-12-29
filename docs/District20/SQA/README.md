# Q01 school entrance regression

Use the existing Q01 Python environment with NumPy and Shapely. From the staged tool directory, run the same command against the baseline and against the candidate checkout containing the rebuilt exports. Set `OPENBLAS_NUM_THREADS`, `OMP_NUM_THREADS` and `MKL_NUM_THREADS` to `1`.

```powershell
python -B -I check_entrance.py --root <checkout>
python -B -I test_controls.py --root <pinned-baseline-checkout>
```

Require exit 0 and `PASS offline school entrance` for each checkout. Keep both outputs with the visual change. The first command reads files only. The second mutates the baseline exports and loader text in memory and prints six expected outcomes.

## Protected entrance

- Gate opening 4.300 m at world Y 37.920 m. Each half-width is 2.150 m within 1 mm. Front-facing probes witness both gateposts, the porch rail and the closed door.
- Door dimensions 2.38 m wide, 2.69 m high and 0.22 m deep. Porch and stair width 4.14 m. Porch depth 2.52 m. Four treads are 0.35 m deep. The approach rises 0.565 m in increments of 0.090, 0.115, 0.115, 0.115 and 0.130 m.
- Exact scoped face signatures preserve the door, porch and steps, gate edges and porch rails. The comparison rounds world positions to 0.01 mm and preserves triangle winding and duplicates. Face order, cyclic indexing, normals and colors may change. Retriangulating protected surfaces requires review.
- From Path through Gate to Porch, both welded floors must agree within 1 mm at samples spaced at most 0.04 m along the center and ±0.36 m offsets. Fixed markers check support height and sidewalk contact. A continuous XZ distance test screens modeled solids within 0.36 m of each leg and within the swept foot-to-head band. It includes Q01 exterior meshes and the District 19 helper's Q01 study meshes and V01 cars.
- The expected loader keeps the door, porch, fence and canopy solid and excludes trim, glazing, prints and redundant sidewalk triangles. Scoped C# fingerprints guard the material filter, part placement, floor and collider wiring. Review a changed fingerprint before updating pins. The checker stops if a study replaces the school shell.

The runtime reads the generated caches. Rebuild the candidate exports before checking generator edits. Baseline file hashes identify provenance. Candidate file hashes may differ when the scoped checks pass.

These are model-space regression checks. The walking band uses a conservative per-leg height range and sampled support. It cannot prove continuous physical contact, controller behavior, all runtime variant wiring, accessibility, real-world dimensions or visual acceptance. The route ends on the porch outside the closed door.
