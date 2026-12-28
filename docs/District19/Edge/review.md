# 107 Kirova · exposed district edge

**Propose Q32 first.** It is the only tile across the southern cut beside the inspection camera. The front camera is 1.681 m north of the cut. Q32 also has the most outgoing axes (7) and the longest non-grass span (86.063 m) among all 20 full-side neighbors. Q13 remains necessary for the west corner. No terrain added or approved.

## Where the district ends

At base `308c627be6149702612258d82ec5e3fb83acad2b`, the [24 loaded cells](../../../tools/District15/bake.json) form a 1,800 × 1,200 m rectangle. X increases east, Z south and Y up. H = 44 + Y in metres with uncertain vertical datum. Grid ownership includes minima and excludes maxima.

| Exposed side | Adjoining IDs in order | Corner contacts only |
| --- | --- | --- |
| North, west to east | Q42 Q41 Q40 Q39 Q38 Q37 | NW Q43 · NE Q64 |
| East, north to south | Q63 Q62 Q61 Q60 | |
| South, west to east | Q25 Q10 Q11 Q12 Q13 Q32 | SW Q48 · SE Q59 |
| West, north to south | Q44 Q45 Q46 Q47 | |

[Perimeter](perimeter.csv) ranks eligible tiles by shortest horizontal distance from the front eye to their bounds, then exit count. Q60 is second at 134.283 m with five axes and 37.835 m of non-grass. Q13 is third at 165.725 m and takes priority over Q60 if the next objective is completing the corner. [Site](site.json) gives all eight neighbors of both Q33 and Q32.

[Exits](exits.csv) records 67 outgoing centerlines. [Surfaces](surfaces.csv) records all 240 continuous material and RGB runs along 6,000 m of actual terrain cache edges, including grass, paths, shoulders, the Q03 hazard strip and Q21 pond. Non-grass length measures occupied edge, not usable roadway. Each row uses increasing world X on N/S and Z on E/W. A material can reach an edge without an axis. Internal terrain, raised objects and decals are outside this inventory.

## Exposure at the July 2026 study

[Q33-128818913](../../District17/Q33/placement.json) lies in Q33, X [−469, −169), Z [−206, 94). Q32 starts at Z 94 and ends at 394 with the same X bounds. The [export bounds](../../District17/Q33/checks.json) leave 0.901 m south clearance for the visible model and 5.463 m for collision. The placement center has 34.259 m. These extents describe different things.

The [runtime parcel](../../../Assets/StreamingAssets/Details/parcels.json) looks from (−303.283426, 40.458308, 92.319195) toward (−325.781289, 44.96, 81.314942), vertical FOV 60°. The closest point on the boundary is on Kirova W asphalt. At the [recorded front image](../../District17/captures/Q33.png) aspect of 1344 × 814, the four camera side planes include 159.572 m of Q33’s southern edge, X −469 to −309.428. At 1600 × 900 they include 159.835 m. The camera test in `test_edge.py` reproduces the first measurement. This geometric estimate omits occlusion and near/far clipping. The [earlier inspection](../../District17/README.md) reports the edge on the left. Part of the southern rim farther west will remain exposed with Q32 alone.

The separate [study cameras](../../District17/Q33/views.json) use their own optics. The east study clears the cut by 0.688 m. The elevation study is already 66.499 m outside the district. Neither is the live front pose.

## North reference for Q32

| Way | Crossing at X, m | Estimated width, m | Core span on cut, m |
| --- | ---: | ---: | ---: |
| 46033707 Srednyaya south | −466.534 | 5 | 5.002 |
| 132733476 Kirova E | −430.882 | 7.5 | 27.152 |
| 128818929 Median walk | −359.398 | 2.4 | 9.042 |
| 46033709 Sennaya median link | −303.317 | 5 | 5.259 |
| 129211911 Kirova W | −297.358 | 7.5 | 26.426 |
| 129103867 Kirova frontage path | −262.437 | 1.7 | 6.075 |
| 134737386 Service through | −259.529 | 3.5 | 3.614 |

[Individual bands](bands.csv) show clipped, unresolved spans on the two open Q33 edges. `axis` is a point. `envelope` includes the estimated 0.65 m shoulder before overlaps or exclusions. The oblique cut changes apparent widths. Never add overlapping bands. [Resolved north widths](widths.csv) give the 17 final intervals, including grass. Asphalt covers the whole Sennaya crossing. The service road reduces visible frontage path to 4.139 m. Keep both axes in each overlap.

Srednyaya extends 0.070761 m west of Q32, or 0.730274 m with shoulder. Q14’s south mesh independently shows 0.070755 and 0.730270 m into the Q13 frontage. The centerline still lies in Q32 after 6 m (−467.550, 99.913). Hold full-width passage pending Q13 even if a centerline walk succeeds.

[Profile](border_heights.csv) derives 301 metre anchors and 30 native grid or diagonal intersections at Z 94 from the [common grid](../../../tools/Q01/grid.json) and U16 bake. It spans Y 36.999008–38.999619 m. Compare via piecewise interpolation, including every knot. [Exits](seams.csv) use actual way segments on the Q32 side for headings and the common terrain for both heights. These files describe the proposed boundary only. Never install them as Q32 exports or duplicate Q33 terrain.

## Reproduce on desktop

Use the [project dependencies](../../../tools/Q01/requirements.txt), one numerical thread and Python with bytecode disabled. From the repository root after overlay placement run the following.

```powershell
python -B tools/District19/Edge/edge.py
python -B tools/District19/Edge/test_edge.py
python -B tools/check_border_profile.py --tile Q33 --reference docs/Q33/border_heights.csv --neighbor Q32 --candidate docs/District19/Edge/border_heights.csv
```

Use `--root PATH` for a separate baseline checkout and pass that path positionally to the tests. The default command compares regenerated tables with the frozen files. Use `--write` only for deliberate fixture regeneration. Optional `--inputs PATH` checks the original pinned Q33 inputs and with `--write` also refreshes the [reduced source](../../../tools/District19/Edge/ways.json).

The reference agrees with the installed Q33 profile at 381 combined knots, peak 0.000404 mm. All seven reciprocal records pass the assembler. Cumulative material/RGB disagreement against Q33 is 0.026298 mm south and 0.027852 mm east. The mesh and profile check covers both ends and interpolated breakpoints. Two identical rebuilds and a real Q34/Q33 control exercise the checks.

Before rebaking the district, stage the independently exported Q32 manifest and ground cache under `Assets/StreamingAssets/quarters` plus all four profiles and seams under `docs/Q32` in an isolated checkout. Run `python -B tools/District19/Edge/edge.py --candidate` there. Require reciprocal IDs, surface tags, opposing headings within 0.1°, numeric seam fields and height within 1 mm, no gaps or overlaps and at most 1 mm cumulative material/RGB difference. Missing Q32 must fail. A pass covers this seam only. HQ should then replay matching desktop poses, check the new outer rim and test both directions across full approaches, especially the southwest corner. No runtime, survey or owner acceptance follows from the fixture.

## Sources and limits

- [Map grid](../../../map/cells.csv), [ground bake](../../../tools/District15/ground.py), per-cell manifests, Q01M terrain caches and `docs/Qxx/{border_heights,seams}.csv` at the named base. Keep [terrain attribution](../../Q01/TERRAIN_ATTRIBUTION.md). Terrain Tiles capture date and absolute vertical accuracy are uncertain.
- [Q33 evidence](../../District15/Sources/Q33/evidence.md) and projected source retrieved 2026-12-26. © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright). OSM-derived database and tables available under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). The reduced file preserves way versions and edit dates, which cannot establish observation dates. Use full lines with flat caps and mitred bends, buffer vehicle union before clipping, exclude building interiors from the shoulder and apply the [palette](../../../tools/Q01/palette.txt). No extrapolated lines.
- Widths and materials are preview conventions. September 2024 overhead offsets and July 2026 street observations remain separate. No inference about current surface condition, gate access, curbs or drainage. See [desktop evidence](../../District18/Desktop.md) for the earlier district only.
