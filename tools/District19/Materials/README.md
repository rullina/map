# District 19 Details material audit

Run offline from the desktop repository root with Python 3.11+ and the NumPy and Pillow versions in `tools/Q01/requirements.txt`. The checker reads a checkout and prints JSON. The tests use that checkout's manifests and sources plus in-memory mutations.

```powershell
$env:OPENBLAS_NUM_THREADS = '1'
$env:MKL_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
python -B tools/District19/Materials/test_materials.py -v
python -B tools/District19/Materials/check_materials.py --root .
```

Exit 0 means the offline checks passed. Exit 1 identifies invalid inputs, broken contracts or an increase in opposed faces. A structural error may end the scan early. Exit 2 requests review of changed source expressions or known bindings, unselected TVD1, unexpected metadata or unknown cache types. Exit 3 means input hashes changed or could not be captured. Discard that run and retry against stable inputs. An equivalent refactor or intentional rebake can trigger review. Resolve data errors first.

## Snapshot and selection

The two receipts compare SHA-256 before and after the scan. Each aggregate covers canonical JSON of relative POSIX path to full file SHA-256 using sorted keys and compact separators. Inputs include Details JSON, payloads and textures, source pins, loader and shader files, project color settings and referenced external module sources. See `integration.snapshot`. This detects changes between reads. It cannot lock a moving checkout or detect a transient change that was reverted.

Select inspections by pack prefix and validate the pin's cell, edition, replacement and known date. Multiple packs can belong to one cell. Check the historical slot separately. Enumerate every selected file by role and reconcile it with on-disk TVD1 headers. Confirm the three Pushkina remainder targets per Q01 parcel, hashes and declared visual and physical cut counts against pins. Exclude all Q01M and Q2P1 payloads from TVD1 counts. This does not recalculate Q01M geometry or prove suppression at runtime.

The N2 shape uses sparse JsonUtility defaults. Only that shape can use its three named texture files. Their digests, the birch payload and original collider source are pinned separately. The _ReflectSky material setting selects three K57 glazes and K59 Glass. Check the guard, rebind path, daylight include and opaque fallback. No environment texture is counted as a Details texture.

## Scope and evidence

- Follow `TavdaStudies.cs` and `TavdaParcels.cs` across switchable dates, optional parcels, lower LODs and fire59. Counts include mutually exclusive variants. Exclude Q01M residuals, Q2P1 records and the inactive historical fallback. Verify the study inventory against District15 specialists, parcel sources and leaf names against District16 pins, and historical sources against District18 fire pins.
- Read positions, normals, RGBA8, UVs and UInt32 indices from every active TVD1. Match the float32 cross product and summed-normal test in `tools/District15/geometry.py`. A retained face is opposed when the dot product is below −0.05 times the cross magnitude. Compare totals to each bake record and per-material increases to 308c627. A source degenerate count describes discarded faces. Reject any retained face with cross magnitude ≤ 1e-12.
- Check vehicle and plant solid flags, non-solid lower LODs, separate visible and collision calls, and seven baseline collision companions. Q18 and Q36 retain unused surface fields. Their collision-only batches bypass material creation. Geometry-only bakes use one Collision range. No claim about PhysX cooking, contacts or missing real-world objects.
- Verify texture names against content, headers and decoded pixels. Reused paths, distinct names with identical bytes, and distinct encodings with identical RGBA and dimensions have separate counts or lists. Byte duplicates include unused texture files. Pixel comparisons use active files. Cross-role references, unequal map sizes, redundant files and zero UV areas are diagnostics. They do not establish an appearance defect.
- Each mask entry gives the albedo file, cutoff and fraction of base-level texels passing the cutoff. Check alpha on both sides. This metric excludes UV sampling, filtering, mipmaps and half-precision effects. Untextured leaves can use geometry alone. Two-sided surfaces can be non-leaves.
- Source probes follow albedo in sRGB, linear normals, the role-aware cache, vertex tint conversion, Linear project settings, gamma guards, material parameters, culling and clipping in daylight, shadow and depth. These are scoped text checks with comments removed. They cannot establish compilation, reachability, import behavior, GPU color or visual acceptance.

## Reviewing a change

`bindings_308c627.json` freezes the SHA-256 of each ordered pair of TVD1 digest and material array. See `fingerprint` for the exact JSON encoding. The separate `bindings_district19.json` records measured additions when selected. New pack bindings appear in `new_unpinned` for inspection without claiming an approval or failing a valid extension. The TVD1 digest alone omits texture assignments, thresholds and index partitions. Investigate each changed filename against the dated source, bake and runtime contract. Keep the original baseline for comparisons. If HQ adopts a new reference, version the bindings and winding limits together after independent checks. Repeat the offline tests and inspect affected views in Editor and Win64.
