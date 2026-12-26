# Q21 integration · Astra High

1. Verify the bundle against its external SHA-256 and the extracted contents against `SHA256SUMS.txt`. Check `neighbor_inputs.json` against Q20 and Q22/pass2. Rerun the joint checks if either candidate has changed.
2. Stage `q21_override.json` and `q21_ground.bytes` together in an isolated integration copy under `Assets/StreamingAssets/quarters`. Stage `border_heights.csv` and `seams.csv` under `docs/Q21`. Use the existing district conventions for new metadata. Replace the Q21 ground exactly once. No house, vehicle or vegetation replacement IDs are authorized by this candidate. The two held building IDs in `replacement.json` are evidence references.
3. Place local Unity metre coordinates at (−1819, 18, −956) once, rotation zero, scale one. Add 44 to world Y for H. The Q01M v1 binary already has Unity winding and axes. The district OBJ writer reflects X and reverses faces during export. A stand-alone OBJ is unnecessary for the runtime.
4. Include Q21 in the district floor rebuild. The pinned bootstrap reads the combined walk surface under Q01. Convert Q21 walk points through world space to the district origin, reindex and weld shared boundaries with the existing integration tools. Keep one continuous walking collider. The tile's walk triangles exactly reproduce the rendered ground. Its smallest grass triangle lies on the Q20 seam near Z −1026.47 and survives world float32 conversion. Check PhysX cooking there and at the paint boundaries.
5. Verify native terrain continuity, crossing materials, the six road exits and the overlapping footprint locations. Retain the two property holds. Inspect the school crossing paint in the selected date, both ends of the Q44 footbridge and continuous drainage with independent levels before accepting those features. Keep a separate open item for each unpaired edge.
6. Run the combined Editor and Win64 Player checks in Unity 6000.3.30f1 LTS, URP 17.3.0. Rebuild twice and walk or drive both directions across each exit and corner using a physical controller. Check material continuity, culling, contact, step heights and collision. Record owner review separately.

## Offline replay

Use the existing D: Python environment. The supplied input.json is sufficient for ground.py. prepare.py refreshes it from the frozen local survey and matching district references. verify.py requires the original relative layout and pinned district tools, the neighboring ground exports and Q20 seating and clearance files. Run from Q21/pass2 with PowerShell.

```powershell
$env:OPENBLAS_NUM_THREADS='1'
$env:OMP_NUM_THREADS='1'
$env:TEMP=$PWD.Path
$env:TMP=$PWD.Path
$tilePython='D:/Unity/Projects/Tavda-Q06-draft/env/Scripts/python.exe'
foreach ($script in 'prepare.py','ground.py','verify.py') {
    & $tilePython -B $script
    if ($LASTEXITCODE) { throw "Failed $script" }
}
```

The verifier stages copies within pass2, runs the pinned assembler and district edge checker, exports a temporary joined OBJ/MTL, then removes its staging directory. Tests cover the source triangles, control elevations, manifold topology, normal and index validity, full-width coverage, river-axis continuity, paint containment, all shared intervals, crossing features and walk buffers. [Results](tests.json) · [Q20 intervals](intervals_Q20.csv) · [Q22 intervals](intervals_Q22.csv)

The lead should record the candidate and its holds in the shared Atlas. Unity, shared publication and acceptance remain with the lead and owner.
