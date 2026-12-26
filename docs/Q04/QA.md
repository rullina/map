# Q04 | Verification and handoff

**Status blocked for district assembly.** Base d67e0dc6e160cab612f5d33ccba32197382afceb. Scope tools/Q04, docs/Q04, cells/Q04 and q04_* cache with metadata only. No remote assignment, publication, global acceptance or shared project change. [Evidence](SOURCES.md) · [Relief and sectors](REVIEW.md)

## Reproduce

Use the base plus patch. Python 3.12, NumPy 1.26.4, Shapely 2.1.2 for the independent worker checks. Pillow 9.5.0 was used only for the optional source extraction. Generate from committed inputs using the repository root.

```
python tools/Q04/generate.py
python tools/Q04/check.py
python tools/Q04/preview.py Preview.html
python tools/assemble.py Q04 --out ../Q04-obj
python tools/check_source_attribution.py docs/Q04/credits.csv
```

Use a fresh destination for OBJ. With the lead's coordination folder as the extra argument to check.py, regenerate pair measurements against Q01 and Q03 CSVs. These are independent of scene loading. Reproducing the check preserves known failures in exits_check.csv. Use the stock joint assembly gate before integration. Do not replace a neighbor's CSV with generated Q04 values.

| Check | Observed |
|---|---|
| Two final builds | 26 identical SHA-256 values across cache, metadata, measurements, SVG and HTML. Local ZIP includes a separate full inventory. |
| Assembly | Stock Q04 standalone pass, 28,607 triangles. 2,870 ground, 1,411 homes, 4,860 optional detail and 19,466 estimates. Origin (−919,34,−356) added once. OBJ reflects X and reverses winding. |
| Surface | 90,000 m² union, 0 m² measured overlap and gap. 1,828.165 m on 11 axes, zero missing length. Ground normals upward, all serialized faces nondegenerate and consistent with stored normals. Max Y error 0.000000377 m at 11,480 serialized vertices and face centers versus native triangles. |
| Buildings | 62 unique centers including whole protrusions, zero duplicate Q01 IDs, no overlapping owned footprints. Minimum clearance test above 0.5 m from road surface. Only three OSM door nodes on the five-level block. Other entrances estimated. |
| Terrain | 1,320 preview samples, four consistent corners. Agreement at both T06 diagonals and final grid nodes checked numerically. [Equal-scale side views](equal_scale.svg) and 1:1 mesh kept separate from enlarged chart. |
| Q01 west | 361 combined knots, maximum 0.005 mm Y difference. Raw Copernicus T06 versus Q01 differs up to 1.443136 m. [Actual exported west strips](west_materials.csv) sampled 0.1 mm inside each tile. Four surface names and RGBs agree and both shoulder widths agree within 1 mm. Paint continuity unverified. |
| Q03 south | 354 preview knots within 0.000052 mm, 301 T06 knots within 0.0000501 mm. All three exits agree in width, tag, direction, X/Z and Y. Actual Q03 materials, ownership, physics and fence alignment still require joint review. Shared southwest preview corner includes Q01/Q03, Q02 not loaded. |
| Exit failures | [Residuals](exits_check.csv). Two of four west axes exceed 1 mm Z tolerance. Pushkina +2.821 mm and Kalinina north +2.132 mm. Q01 source rounds to centimetres. Raw Q04 retained. Stock Q01 Q04 assembly stops at 46033690. Q05 and Q15 have no counterpart supplied here. |
| Unity | Temporary isolated D: export, 6000.3.30f1 revision 2fdaaa454674, URP 17.3.0. Batch editor, no graphics. MeshFilter and MeshCollider used the same Q04 ground. 1,828 interior samples, zero missed downward rays, maximum 0.0000114 m error. Static radius 0.32 m capsule checks against building mesh yielded zero overlaps. Ends within 1 cm of the border omitted. Exit 0. Initial import noted a SpeedTree7 billboard dependency warning. No rendered Unity view, runtime loader, player build, Play Mode, input, cross-cell walk or dynamic collision test. No live pipeline connection or package change. |
| Desktop | Standalone Chrome WebGL opened offline via file URL. Captured overview, two streets and all nine sectors in plan and eye modes. Street and sector selection, reversal, station slider, estimates and bare ground exercised without page errors. No official imagery embedded. |
| Repository | 3 local synthetic Live tests against a disposable local repository and 11 border tests passed. Attribution fields passed. Atlas build check passed. Stock verify.py passed in a disposable Q01 baseline export. With added Q04 cache, Q01/validate.py line 34 asserts exactly 12 files matching *.bytes. Reproduced failure. Scope prevents shared validator edits. |

For Unity replay copy Q04Probe.cs into Assets/Editor in a separate disposable export only. Keep the CSV under docs/Q04. Use Unity's batch mode with -nographics -quit -projectPath targeting that export and -executeMethod Q04Probe.Run. The probe does not save a scene. No verification script is installed under Assets in the patch.

## Final regression log for lead

Final-only history review used docs/Q01/REVIEW.md and workflow lessons. No separate bug journal found in the repository or coordination folder.

- Fixed last-row/column T06 bounds failure. Select the last interval with fraction one at the outer edge. Replayed all 121 nodes.
- Fixed empty geometry iteration and indentation in the exit writer. Replaced a temporary header-only seam export. 16 complete rows verified.
- Fixed the border CLI input. It expects a single opposite side. Full profiles still go to the assembly reader.
- Fixed transient interrupted generator write. Rebuilt and compared final outputs twice.
- Fixed float32 T-junction slivers by noding the complete material and facet boundaries before triangulation. Initial missing area 0.000200 m² and missing axis length 0.0000935 m. Repeated mesh and Unity checks pass.
- Fixed preview self-shadow bands on walls by limiting shadow reception to terrain. Sector changes now select the corresponding profile station.
- Open issues are the shared cache file-count assumption, the two west exits, uncertainty in actual grade, and all unobserved doors and drainage. Do not assign Q04 checklist completion from these tests.

**Integrator task · Astra High.** Choose one coordinate precision contract, reconcile Q01 from source and retest both affected road cuts. Limit Q01 cache counting to its own manifest while preserving independent cell validation. Require all shared edges within 1 mm, matched materials and traversal both ways before district acceptance.

## Join replay after the first freeze

Applied tavda-map SKILL.md, references/join.md, realism.md and final.md. The baseline lacks docs/REGRESSIONS.md and Q01.10 support. Historical ID replay is BLOCKED. Q01 sign, school, vehicle and input cases are N/A for this worker. Shared surface, axes, ownership, coverage and visible face checks repeated. Review docs/NEXT.md for the separate Player tests still required.

First freeze 3b2bdbf had a different grass color on 192.265 m of the southern boundary despite matching road exits. Remapped the residential finish to terrain_grass, preserving yard polygons and all heights. At 86 combined edge offsets against Q03 aad0638, total residual color difference is 0.0134 mm from float32 boundary rounding. No mismatch spanning 1 mm. Supersedes the earlier open Q03 material note. Use the later commit. Integration and owner acceptance remain open.
