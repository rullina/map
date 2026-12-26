# Q36 | Integration handoff

**Astra High** for district integration. Use the root pair q36_override.json and q36_ground.bytes together. Add origin_world [−319, 16, −956] once to local Unity XYZ, including walk vertices. Use +X east, +Y up, +Z south, H = 44 + Y. X [−469,−169), Z [−1106,−806) m. Both edge endpoints are present for continuity. The OBJ name follows the district manifest convention. The binary is the delivered module. No house IDs, separate paint overlay or second ground collider.

## Verified offline

District revision 8c99b0e6cc8c983e0667c72e6f687e17587fa1df, district/school clean at intake. Q36 is a standalone folder. [Pins](pins.json) identify the tested inputs, Q17/pass2 and Q35 root. The isolated assembler validated all three manifests, ownership, profiles and exits, then wrote 5,620 exterior triangles in memory. The district edge checker passed. Q35 independently reports four matching raw ways in its QA.

| Edge | Exits | Profile knots | Binary intervals | Max gap, mm | Material or RGB mismatch |
|---|---:|---:|---:|---:|---:|
| West to Q17 | 1 | 333 | 33 | 0 | 0 m |
| South to Q35 | 4 | 340 | 40 | 0.000239 | 0 m |

Q36 has 1,304 upward triangles, 3,912 render vertices and 722 welded walk vertices. All triangle positions match the walk array. Mesh union covers 90,000 m², with zero missing or outside area and negligible floating-point overlap. Checked 598 axis stations plus 18,246 native triangle intersection samples. Peak native discrepancy below 0.00042 mm. This measures numeric consistency only. Full active road ribbon boundary error below 0.008 mm, cumulative axis sliver 0.00263 mm. No mapped footprint intrusions. Read [areas](areas.csv), [widths](width_checks.csv), [all edge cuts](edge_materials.csv), [shared intervals](comparisons.csv) and [exit gradients](joined_grades.csv). A 25 m half-window ends at the short service endpoint 1.659 m into Q35. This route has a mapped gate.

Use replay.ps1 in the assigned layout. Python 3.12 uses the existing Tavda-Q04-draft/lib, Terrarium, GEDTM30, district source and neighbors. Replay uses one CPU, excludes downloads and compares 21 file hashes twice. The archive contains frozen public inputs. Optional references.py and freeze.py refresh live sources only for a new study in a separate copy with a work directory. Keep work private. Run package.py only after review. Check Q36.sha256 beside the local ZIP. No upload authorized.

## Open items for the lead

1. Keep way 828835428 on hold and obtain recent views of the lawn and gated approach. Verify width estimates, crossing placement, shoulders and drainage. Resolve the opposite Gorkogo grade signs with independent levels. [Evidence and rights](evidence.md) · [Profiles](grades.csv) · [Diagram](relief.svg)
2. Pair Q63 with the east exit of 1139260038 and both shoulder cuts. Q37 has no road exit here. Check the full north border when available. Recheck every pin after changes. Keep rail surfaces, buildings, vegetation, signs and gate hardware under separate ownership.
3. In the integration copy preserve metadata and credits, update Atlas, then test the combined Unity 6000.3.30f1 URP 17.3.0 scene and Player. Walk both ways with a physical controller over each exit and the crossing. Inspect the shoulder boundaries, west bend, paint, corner, shadows and contacts from 1.72 m above ground. [Camera positions](poses.csv) include off-road survey sections. Owner review remains open. No Unity, visual acceptance, shared edits or publication in this worker pass.
