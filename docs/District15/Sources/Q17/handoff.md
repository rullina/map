# Q17 ground | Astra High integration

Use the Q17 candidate in the isolated district staging copy. Confirm checksums.sha256 and the peer hashes in neighbors.json before joining. The frozen first pass stays in the parent folder.

1. Stage q17_ground.bytes and q17_override.json together in Assets/StreamingAssets/quarters. Stage border_heights.csv and seams.csv under docs/Q17. The OBJ name is a logical module identifier. Unity reads the binary Q01M v1 cache. Replace the Q17 ground slot once, including its walk contribution. House IDs and all building, plant and vehicle replacement sets are empty. [Exact IDs](replacement.json)
2. Add [−619, 16, −956] once to local XYZ in metres. Use identity rotation and unit scale. Keep binary X as supplied. The district assembler applies the OBJ reflection and winding change only when exporting OBJ. North and west edges are Q17-owned. Retain a single material and ground layer at each point, including painted surfaces.
3. Rebuild the combined walk surface from current manifests in the district origin frame. The existing loader creates the selected collider through Q01. For each Q17 walk vertex use local + Q17 origin − district walk origin. Weld shared edge subdivisions to the union of breakpoints and retest contact. A standalone Q17 manifest alone does not activate district collision. Check the loader’s 65,000 walk-vertex limit.
4. In the isolated staging copy run the district pair checks again after any changed inputs. Traverse Gorkogo and the service exit across Q18 both ways. Cross the park walk into Q16 in both directions, then inspect the corners, panel-fence approach, shoulder continuity, paint and culling at eye level. Verify physical traversal, duplicate colliders, lighting, performance, load/unload and repeat builds in the pinned Unity Editor and Win64 Player. Owner acceptance is pending.

## Pair results

| Peer | Profile knots | Actual material intervals | Peak mesh gap | Material conflict |
|---|---:|---:|---:|---:|
| Q16 south | 365 | 33 | 0.000239 mm | 0 m |
| Q18 west | 337 | 37 | 0.000120 mm | 0 m |

The district assembler and district_edges passed both pairs and their 6,096-triangle combined exterior. Q16 has one reciprocal footway. Q18 has two reciprocal exits with matching widths, headings and surface tags. Its pass2 check independently pins this Q17 cache. No disagreements were found on these edges. Q36 lacks an east reciprocal check for Gorkogo. Q38 lacks a north surface comparison. No north road exits were found. The Q01 grid grade on Gorkogo conflicts with the Copernicus surface trend. Keep the district grid for this candidate. [Evidence and limits](evidence.md) · [District report](district_check.json)

## Reproduce offline

From the original Q17/pass2 location, run the following PowerShell commands. They use existing tools, the local pinned survey inputs, the adjacent work folders and the read-only district checkout. The scripts create temporary staging directories inside pass2. Verify the frozen and adjacent hashes before running a replay.

```powershell
$env:TEMP = $PWD.Path
$env:TMP = $PWD.Path
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
& D:/Unity/Projects/Tavda-Q06-draft/env/Scripts/python.exe -B verify.py
```

The replay reads both candidate meshes from disk, checks the actual station intervals and regenerates the local reports. Review neighbors.json and district_check.json for HOLD or OPEN results even when the Q17 geometry passes. Match within 1 mm and 0.1° using the district rules. Resolve conflicting geometry at the owning source and regenerate both exports. Keep uncertain drainage and paint limits open. Preserve the imagery and terrain notices.
