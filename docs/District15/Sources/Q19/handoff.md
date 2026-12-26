# Q19 · Offline integration handoff

Astra High owns combined integration. Reference checkout D:/Unity/Projects/Tavda-District at 8c99b0e6cc8c983e0667c72e6f687e17587fa1df. Local source and handoff are in D:/Unity/Projects/Tavda-Map/Q19/pass2. [Measurements and uncertainties](evidence.md) · [Source rights](licenses.md) · [Placement](placement.json).

## Load once

1. Verify SHA256SUMS.txt. In an isolated integration copy place q19_ground.bytes and q19_override.json under Assets/StreamingAssets/quarters. Place seams.csv and border_heights.csv under docs/Q19. Preserve existing Unity metadata for matching paths and create metadata for new imports in that copy.
2. Register Q19 once in the candidate loader. Use the one static ground module and its welded walk indices. Add origin_world [−1219, 20, −956] once to local XYZ, identity rotation, scale [1,1,1]. Ground and walk use the same local coordinates. The binary uses Unity axes. The OBJ orientation flag is for the optional OBJ exporter. Use the walk mesh as the sole ground collider. The paint_q19_crossing_band key follows the loader's paint exclusion. Ground and walk keys are in placement.json. Replacement IDs for buildings, lots, vegetation, vehicles, poles and other props are empty.
3. Compare the pinned neighbors in neighbors.json. Q06 comes from the district source, Q20 from its cell root and Q18 from its revised pass2. Run the district paired checks after import and compare rendered material intervals against the saved Q06, Q18 and Q20 interval CSVs. Confirm each shared cut at eye level, especially the three cuts on 135152562, the 273934387 diagonal, garage shoulders and the Rabochaya descent. Check for duplicate collision, steps, gaps and visual breaks in both directions. Q40 remains open. Check the six north cuts against its eventual complete profile and surface.
4. Check the combined Editor and Player, physical traversal, seams, performance and daylight appearance. Check the native gradient, the visible crossing swaths and unresolved widths against measured references. Owner visual acceptance remains pending.

## Offline checks

| Neighbor | Reciprocal cuts | Profile knots | Actual material intervals | Peak mesh gap, mm | Mismatched material length |
|---|---:|---:|---:|---:|---:|
| Q06 south | 11 | 391 | 61 | 0.000239 | 0 m |
| Q18 east | 7 | 351 | 51 | 0 | 0 m |
| Q20 west | 8 | 413 | 57 | 0.000001 | 0 m |
| Q40 north | 6 awaiting peer | open | open | open | open |

The assembler read all 3,718 triangles from Q01M v1. There are 11,154 render vertices and 1,968 unique walk vertices. The plan union is 90,000 m², with zero uncovered terrain or duplicate area. Vertices, centroids and edge midpoints differ from the native terrain by at most 0.000758 mm. Float32 conversion leaves about 0.0000012 m of summed axis discrepancy. The largest residual area on an individual intended road surface after wall cuts is 0.000526 m². These numerical residuals are below the offline checks. See tests.json, areas.csv, wall_cuts.csv, transition_probes.csv and neighbors.json. The latter lists exit differences in order of X, Z, ground Y, surface Y, width (metres), heading opposition error (degrees) and the two source surface tags.

The original 15-file handoff and subsequent register retain their frozen hashes. The deliverable contains source measurements, the ground candidate and its validation. Only the new pass2 directory was written.

## Reproduce locally

Run replay.ps1 with PowerShell in a disposable copy of this directory under the same Q19 parent layout. It rebuilds the candidate with the existing Python and D:/Unity/Projects/Tavda-Q04-draft/lib packages, using one CPU thread for BLAS and OpenMP. Python runs with bytecode disabled. The script rebuilds from the included reduced source.json, verifies frozen inputs in place, reads the local neighbor buffers and compares SHA-256 for 18 outputs. The original generation and repeat passed. A peer hash change requires a fresh comparison. The source reduction script is optional for audited re-extraction from the original OSM response identified in source.json. Keep restricted imagery outside the deliverable.
