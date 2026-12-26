# Q33 · Integration handoff

**Hold the west join.** Astra High integration lead owns the shared resolution. Keep Q33's full-width Srednyaya geometry. Ask Q14's owner to include way 46033707 in the uncut road inputs, preserving its actual node order and checking the 5 m residential estimate. Its axis stays outside Q14. Include the 0.65 m shoulder around the vehicle union before clipping. Rebuild the affected cache and profiles together. Review Q13 and Q32 at the four-way corner. Require the same 1 mm and 0.1° tests after regeneration.

## Exact discrepancy

At X −469 the decoded Q14 material is terrain_grass 94a365. Q33 has road_shoulder 998565 over Z [89.747238159,93.587921143), then gravel_road b69c79 through Z 94. These intervals span 4.252761841 m. Smaller rounding differences elsewhere bring the total to 4.252820015 m. The Q14 source map and generator omit this way. Isolating its full buffer predicts a 4.252755150 m contact, including 0.412075269 m of roadway. Estimated plan area entering Q14 is 1.552839 m² including the shoulder. There is no additional west exit. See [decoded intervals](comparisons.csv), [independent buffer check](qa.json) and [district output](preflight.txt).

## Payload

- Use q33_override.json and q33_ground.bytes together. Q01M v1 local coordinates. Add origin_world [−319,24,−56] once to both mesh and walk data. No OBJ reflection for binary data. The .obj name is a module label. All terrain and road materials share one static collision surface. No buildings, vegetation, props or secondary collision sheets.
- The district CSV bounds and exact Q01 codes passed. World Y 31.023984–38.999619 m. The 90,000 m² decoded mesh has no area gaps, overhang, overlap or reversed faces. The indexed walk triangles reproduce the rendered triangles exactly. Every internal edge is paired. All 2,460.536 m of axes are covered. The 2,485 station discrepancies stay below 0.00058 mm. Full road and path union differs from the design by at most 0.00828 mm. This describes export precision. [Evidence](evidence.md) records the tiny wall contact residual, estimated widths, diagnostic slopes and imagery uncertainty.
- [Controls](controls.csv) cover seven junctions. [Roadside](roadside.csv) checks 1,241 cross-section points. [Junctions](junctions.csv) covers all 17 shared road nodes. [Sectors](sectors.csv) covers all nine 100 m squares. No surveyed crossfall, drainage, paint, independent current street imagery for the interior or physical traversal proof.
- Three-cell isolated snapshot passed assemble.validate and wrote 7,998 triangles in memory. Q34 north has 3/3 exits, 339 profile knots, 40 mesh knots, zero Y and RGB mismatch. The NW corner agrees with Q15/pass2, Q14 and Q34. Q14 west has 5/5 exits and 397 profile knots, peak height gap below 0.00076 mm. Its 73 mesh knots expose the material failure. Q32 south has seven exits and Q60 east five, awaiting compatible inputs. Q60 should retain the near-edge gate node on footway 336216132.
- Ground SHA-256 08216f41c94abe66bc3b74048e0bbb33dee404612aba6a1f9dfbc9ed872d3425. [Pins](pins.json) and [corner pins](corner_pins.json) identify compared sources. [Replay hashes](repeat.sha256) cover two repeat generations. Retain the [terrain notices](TERRAIN_ATTRIBUTION.md) and [OSM, GEDTM and imagery credits](evidence.md).

## Recheck

Run from this folder in the same D drive layout using the installed Python and local Q04 libraries. No installation or network required. The replay uses inputs.json. Only freeze.py needs the original OSM XML matching the listed hash.

```powershell
$process = Get-Process -Id $PID
$prior = $process.ProcessorAffinity
try {
    $process.ProcessorAffinity = 1
    python -B replay.py
} finally {
    $process.ProcessorAffinity = $prior
}
```

Replay verifies reproducibility only. check.py returns 2 for the join hold and nonzero for errors. A changed neighbor requires inspecting new hashes, rechecking both CSVs and all mesh intervals, then issuing a fresh snapshot. Keep the district material check enabled. Shared integration, Atlas updates, Unity 6000.3.30f1 URP 17.3.0 import, physical crossings both ways, Player checks and owner acceptance remain with the lead. Use views.csv for level approaches. No Unity or publication performed.
