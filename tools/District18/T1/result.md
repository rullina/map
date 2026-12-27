# Tavda joined map audit

**Real pair • UNKNOWN for curbs, roads and duplicates.** The assigned folder initially contained only empty `work/` and `outputs/` directories. No joined export, cell bounds or revision was supplied. No actual pair could be verified. All evidence below is synthetic. Geography stayed unchanged.

## Reproduce offline

Run from this report's folder with Python 3.12 and its standard library.

```powershell
python -B .\test_pair.py
python -B .\check_pair.py .\synthetic.json
```

The checker reads one JSON file and prints findings. Exit **0** means no flags in scope, **1** means review candidates, **2** means unknown or incomplete. Unknown takes precedence. Review lines remain visible. Never infer approval or change geometry from a flag.

## Observed evidence

Python 3.12.2 ran 15 checks successfully, exit 0. They covered both axes, reverse order, corner-only contact, a corner exit, missing layers and Y, partial profiles, exact and excess tolerance, unmatched and ambiguous roads, duplicate candidates, unaffected records and byte-for-byte fixture preservation. A missing input file separately returned UNKNOWN, exit 2.

[Synthetic pair](synthetic.json) · TestWest and TestEast · shared X = 10 m, Z = 0–10 m · **exit 2 as expected**

| Check | Observed result |
|---|---|
| Curb | North endpoints agree. At Z = 3 m, west interpolates to 1.010 m and east measures 1.022 m. **12 mm jump**. South differs by exactly 1 mm and passes. |
| Shared road | West `spur` at XZ (10, 8) has zero matches. `main` matches at 1 mm offset. The interior end at (14, 2) is excluded. |
| Outside road | West `west` at (0, 6) reaches the pair perimeter. Continuation is unknown without adjacent coverage. |
| Objects | `lamp-1` repeats at different positions. `sign-1` and `sign-2` share asset and XYZ (10, 1, 6). Both need ownership review. |

Fixture SHA-256 `A6CDB1AE43B455F4B55D1A73E6B6B752CB714A0D4856977153E3D06B191D4398`

## Reuse on a real pair

Use [check_pair.py](check_pair.py) with a separate normalized snapshot following [synthetic.json](synthetic.json). Keep source revisions and original precision. This format is a proposed audit input. Native Tavda export compatibility remains unverified.

Supply two cell records with distinct string `id` values and full-edge adjacent `bounds` in [minX, minZ, maxX, maxZ] order. Use world metres, +X east, +Y up, +Z south. Apply any local origin once. Omit incomplete layers or set them to null. Empty collections assert verified absence. Two empty sides give no evidence for that layer.

- **curbs** maps each stable curb side and continuous run to increasing [station, worldY] samples from its own mesh. Station is world Z on a fixed-X edge and X on a fixed-Z edge. Include every breakpoint. Split gaps into separate runs. The checker compares linear profiles at the union of stations within overlap, reports each run's largest jump above 1 mm and marks unequal coverage unknown. A single sample checks one point only.
- **roads** lists clipped endpoints [wayID, neighborID, X, Z]. Use string IDs. The neighbor may be null off the shared edge. Include both ends of through roads. Shared exits require reciprocal IDs and the same way within 1 mm per axis in both directions. Zero matches trigger review. Multiple matches, perimeter ends and corners stay unknown. The pair perimeter may be inside a larger district.
- **objects** lists active instances [stableID, assetID, X, Y, Z] with string IDs. Repeated IDs or identical asset and exact XYZ trigger review within or across cells. Verify intentional co-location, split features and active variants before deciding ownership.

**Limits.** The checker trusts input completeness. It cannot see features omitted on both sides, infer intent, detect every near-overlap, or verify road widths, headings, materials, collision or traversal. The 1 mm rule follows the installed Tavda joining guide for digital continuity. Real acceptance requires independent source evidence and separate integration checks.
