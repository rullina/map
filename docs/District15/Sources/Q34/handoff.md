# Q34 handoff | 26 December 2026

**Ready for isolated integration review.** Astra High. District base 8c99b0e6cc8c983e0667c72e6f687e17587fa1df, district/school. Local cell only. Use the root q34_ground.bytes and q34_override.json together. No building IDs, scenery modules, vegetation, Unity metadata or published changes. The OBJ name in the module is a format convention. Load the Q01M v1 cache. Add origin_world [−319,24,−356] once to local binary and walk positions. Do not reflect X or reverse triangle winding in Unity. Keep the collider and render mesh in the same transform.

| Check | Result |
|---|---|
| Ownership | map/cells.csv X [−469,−169), Z [−506,−206) m. All 90,000 m² covered once. |
| Geometry | 2,420 upward triangles, 7,260 render vertices, 1,304 welded walk vertices. Indexed walk triangles exactly reproduce decoded positions. No internal open edges or mapped building intrusions detected. Y 20.2275–34.0244 m. |
| Roads | 1,762.077 m of axes, 18 exits, 7 in-cell shared nodes. Float32 residual uncovered axis length 0.000000582 m. Largest road-mask boundary error 0.009 mm. 1,781 vertical mesh probes at stations within 0.001 mm of the native model. These are digital tolerances only. |
| West | Q15/pass2 matches all 5 exits, 349 profile knots and 50 mesh knots. |
| North | Q35 root matches all 4 exits, 347 profile knots and 48 mesh knots. |
| South | Q33 root matches all 3 exits, 339 profile knots and 40 mesh knots. |
| East | Q61 has 6 unpaired exits. Keep them for its owner. |
| Corners | Western four-cell junctions agree in height and grass RGB. Both path routes pass 852 surface probes. Q16 has a decoded ground mesh for these checks. No claim of a Q16 walk array. |
| Combined offline test | Four ground manifests pass the stock CSV helper, assemble.validate, district_edges.check and in-memory OBJ/MTL export of 11,262 triangles. Zero measured height and material/RGB differences along the three paired edges. See integration.txt and comparisons.csv. |

## Reproduce

From D:/Unity/Projects/Tavda-Map/Q34 run the following in desktop PowerShell with the existing district, installed tavda-map skill and neighbor folders present. The script writes Q34 outputs and ephemeral Q34/work data. Verify SHA256SUMS before regeneration. Run in a separate copy at the same relative depth if preserving a frozen handoff.

```powershell
(Get-Process -Id $PID).ProcessorAffinity = 8
$env:OPENBLAS_NUM_THREADS = $env:OMP_NUM_THREADS = '1'
$env:PYTHONPATH = 'D:/Unity/Projects/Tavda-Q04-draft/lib'
$env:PYTHONUTF8 = '1'
python -B replay.py
```

Python 3.12 and Shapely 2.1.2. Frozen inputs.json is sufficient for replay with the pinned district and local Terrarium and GEDTM30 sources. freeze.py reproduces it given the exact original OSM extract by hash. Live map responses can change. Keep third-party imagery, raw XML and browser scratch out of the package. Generator and QA adapted from Q15/pass2, projection and terrain checked against Q16. pins.json and corner_pins.json identify the tested data. repeat.sha256 covers 21 products across two runs. An early run detected drift in the corner input digest file while Q33 was being regenerated. The earlier digest list was overwritten, so the exact changed entry is unconfirmed. Current pins were verified against disk and overlapping neighbor pins before and after both matching runs. Stop and inspect changed hashes before using newer inputs.

## Open for the integration lead

- Check Q61 and preserve both short path movements in [evidence.md](evidence.md). The Q33 owner's qa.json separately reports 4.25282 m of material disagreement at the Q14/Q33 border, X −469 near Z 89.747–94, involving Srednyaya 46033707. This lies outside Q34. Recheck the latest Q14/Q33 pair before district assembly. No shared source edits here.
- Reconcile the dated imagery, Sennaya / 9 January island, Kalinina branches, service aprons and unknown drainage with independent street coverage and surveyed controls. Sector poses in sectors.csv are proposed level views at 1.72 m and still need captures. Check in Unity 6000.3.30f1 with URP 17.3.0, traverse both ways using a physical controller and inspect oblique seams, collision, visual appearance and frame cost. Editor, Player, field precision and owner acceptance remain unverified.
- Recommended continuation is Astra High for coordinated integration. Shared checks, metadata, Atlas updates, publication decisions and review belong to the lead.
