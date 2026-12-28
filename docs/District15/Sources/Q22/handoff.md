# Q22 integration · Astra High

**Use the final pair together.** Ground SHA-256 e78a54f44e6f8fb99604860963b37f51fc1ab35ab51b6c351f042e3cb54c1a66. Manifest SHA-256 42f073179321ca2dd437e0b1c1cee3b0da7470e6ad603b0a81185a322d785fb6. District base 8c99b0e6cc8c983e0667c72e6f687e17587fa1df. The isolated assembly tested these exact files against Q07 and Q23 root candidates and Q21/pass2. Q21's earlier neighbor_inputs.json references Q22 ground d203b66a… and manifest 8118d449… from before the interior paint insertion. Seams and border profiles retain their hashes. Verify current input hashes in assembly.json and native_inputs.csv before integration.

1. Validate Q22-pass2.zip.sha256 and SHA256SUMS.txt. Use an isolated integration copy. Stage q22_override.json and q22_ground.bytes in Assets/StreamingAssets/quarters and the two CSVs seams.csv and border_heights.csv in docs/Q22. Apply [replacement.json](replacement.json) once. Preserve unrelated modules and ownership. No house, prop, tree, shrub or vehicle IDs are replaced. Treat the 64 outlines solely as controls.
2. The static binary already uses Unity local XYZ, metre units and upward winding. Add (−1819, 22, −656) once. Rotation zero and unit scale. OBJ export alone reflects X and reverses winding. The module file field is the naming convention for that export. Runtime uses cache. Resolve paint_q22_201906 to RGB e9e4ca or its approved project material. The paint shares the ground partition.
3. Extend the district build list and native_nodes inputs in the integration checkout. Use add(−30, −15, codes) with Q22 input.json and all adjoining cell blocks. Preserve identical overlaps. [205 code comparisons](native_controls.csv) pass. The pinned five-cell district.py lacks this coverage. Keep Q01 first and preserve district origin (−1219, 35, −356). Rebuild district.json with the Q01 native diagonals, union outline and shared collider. The bootstrap consumes one district walk floor at Q01. Q22 local walk arrays are supplied for checking. Avoid duplicate collision layers. Rerun assembly and district_edges on the connected set.
4. Review the [12 Q23 differences](edge_comparison.csv) totaling 0.350952 mm. Q07 and Q21 have zero measured material discrepancy. Heights pass each 300 m pair within 0.001908 mm. These are numerical checks of the supplied candidates. Q45 west has no comparison yet. Keep its three crossings open. Verify both corners, Chapaeva's north band and the near-miss footway. Resolve historic paint with Q07 and Q21. Establish ditch invert and the plank location before sculpting banks or building crossings.
5. In the combined Editor and Win64 Player, check culling, materials, PhysX cooking near X −1900.91 Z −693.09, vehicle contact and walking both directions through every joined exit. Check continuous drainage and selected capture date with the owner. No Unity, shared scene, Atlas or journal changes in this pass. No visual approval. Future plant work needs an individual dated specimen and shape match for every tree and shrub. No proxy foliage, repeated yard fill or invented specimens.

## Offline replay

Run from D:/Unity/Projects/Tavda-Map/Q22/pass2 with Python 3.12.2, NumPy 2.3.5 and Shapely 2.2.0. Pillow 13 is needed only for prepare.py. The shipped input.json and survey_road_exits.csv suffice for ground.py. Full audit requires the original read-only neighboring folders, pinned district tools, survey and elevation tile. Use a working copy before regenerating files.

```powershell
$env:PYTHONPATH = 'D:/Unity/Projects/Tavda-Q04-draft/checklib'
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
python -B prepare.py
python -B verify.py
python -B audit.py
python -B measure.py
python -B native_test.py
python -B integration_test.py
python -B bundle.py
```

verify.py builds twice and decodes the binary. audit.py checks seam metadata, border curves, ditch welds and float32 placement. measure.py registers sources and compares the 280 road stations. native_test.py screens the buffered map and tests overlap codes. integration_test.py copies only required inputs to pass2/scratch, runs the unchanged district assembler and mesh checks, records hashes and discards the stage. Inspect tests.json, audit.json and assembly.json together.

**Continuation for Astra High** — Integrate the verified Q22 pass2 pair once into the district floor, refresh the four-cell checks against current hashes, retain open evidence gaps, then run combined Unity traversal and visual review before acceptance.
