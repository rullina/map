# School car body preflight

Run from the Map checkout with its NumPy environment.

```powershell
$env:OMP_NUM_THREADS = '1'
$env:OPENBLAS_NUM_THREADS = '1'
$env:MKL_NUM_THREADS = '1'
python -B tools/District20/CARQA/test_car_body.py -v
python -B tools/District20/CARQA/check_car_body.py Assets/StreamingAssets/Details/index.json
```

The CLI prints per-object JSON and returns 0 when all selected cars pass, 1 for a rejected car, or 2 for a command or manifest error. Use repeated `--key` to select objects. The default checks all V01 meshes. `mode` and `epoch` identify each variant. For other compatible TVD1 exports, set `--owner`, repeated `--glazing` names, and repeated `--exclude` names. Each list replaces its corresponding default. Import `check_body(data, mesh, glazing, excluded)` to validate a prospective payload in memory.

The V01 contract requires one closed body across paint, lower body and `V01_glazing`. The body check excludes only `V01_rubber` and `V01_unresolved_disc`. It welds exact float32 corner positions across material ranges and finds components through shared edges. It checks boundary edges, edge incidence, directed winding, duplicate faces, degenerate faces and stored normals opposing geometric normals. Positive signed volume establishes outward winding for each closed, consistently wound shell. A reflection needs a winding reversal even if the normals are regenerated.

Glazing must exist in the closed body and use the current opaque FieldSurface contract with zero cutoff, one-sided culling and leaf mode off. FieldSurface uses texture alpha for cutoff and ignores vertex alpha for opacity. A nonzero cutoff violates the policy even if the texture is fully opaque. A missing or flipped pane can break the shell even when the material flags are correct.

The check targets the exterior body in TVD1 local coordinates. A deliberately open shell, separate body trim, transparent panes, or a different shader needs its own policy. Exact welding requires identical seam positions. This preflight does not establish self-intersection freedom, per-window placement or material coverage, or visual appearance in Unity. Review intended pane locations and appearance in the Player after integration.

[Baseline results](baseline.json) record the index and seven payload SHA-256 values. Each body has one component of 2,396 triangles, zero open, nonmanifold or winding-conflict edges, and positive volume. V01-01 through V01-06 are the parking set. V01-07 is the disputed edge variant.
