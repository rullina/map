# September trees at School No. 1

[SchoolCars baseline](../../District19/captures/SchoolCars.png) · [Selected stems](selection.csv) · [Field sources](../../Q01/SOURCES.md)

## Evidence

Thirteen western and nineteen eastern model trees come from the [seeded Q01 inventory](../../../tools/Q01/plants.csv). The 20 September 2024 overhead view supports general cover. Branches, species, heights and individual locations remain estimates. July 2020 evidence belongs to the two separate gate trees. The September preview is active in frames 0 and 5. Frame 2 uses the gate pair. The other four frames retain the original strip.

The CSV lists one-based inventory lines, world positions, model radii, original materials and zero-based face ranges. Eastern spans also match the [T01 mask](../../District15/plant-mask.csv). Original silhouette bounds use the reflected SchoolCars camera at (−1209, 51, −283), target (−1223, 36, −309), 42° vertical field, 1600 × 900.

## Geometry

The first revision's opaque clusters formed diamond silhouettes. The final version replaces those clusters with fine wood and folded sprays. Both layers share world origin (−1219, 35, −356).

- The Q01M layer keeps 35,732 faces, 4,028 solid triangles and seven materials. Its 96,292 vertices include a tapered stem, three forks and nine small twigs per selected tree. Only the trunk collides. Its grade ring and root depth remain fixed. Above ground, the collider narrows with the visible taper.
- The TVD1 layer adds 45,952 wood triangles and 129,024 foliage triangles. Each tree has 1,008 folded sprays. The two-sided cutout reuses the project's [birch atlas](../../../tools/District19/birch.py) at threshold 0.31. All three branch joins start at the exact fork tips. The new mesh is 10,432,144 bytes with 231,456 vertices and no collider.
- Each new root flare has four or five ridges fitted to the ground. Its contact edge extends 45–60 mm below the modeled grade. The 32 flares add 4,864 triangles without changing any leaf, branch or collider. Their placement, shape and color are estimates. The leaf shader now measures height from the flared base. Inspect crown brightness, ground contact and overlap with the trunk near the first fork.
- The five Pushkina inspections hide both September renderers and the source collider. Their historical remainders replace only the selected parcel. Check switching back, vegetation visibility, shadows, clearance and cost in Unity.

The last two CSV columns count four-pixel samples from the original selected crown surfaces and the new Q01M wood layer alone. The TVD1 leaves are absent from this diagnostic. It cannot establish canopy density. The test uses Q01 exterior geometry, the terrain, the parking remainder and strip vegetation. Other detail studies, including the detailed vehicles, are outside the test.

## Replay

From the checkout, run the Q01 environment with a single numerical thread. For a fresh build omit the canopy check flag. Keep range reports outside Assets.

```text
python -B tools/District20/TREE/school.py
python -B tools/District20/TREE/check.py . --scratch . --report selection-check.csv
python -B tools/District20/TREE/canopy.py --root . --out Assets/StreamingAssets/Details --check
python -B tools/District19/Materials/check_materials.py
```

For an independent comparison, save the original School-canopy.bytes and School-canopy.json from commit f4212c4 under BASELINE. Generate the canopy without --check and add --report ranges.json outside Assets. Use this report for the following command. The check compares the source and revised material slots, all 32 planted stems, every original triangle and the new rings against the Q01 floor.

```text
python -B tools/District20/TREE/check_stems.py --root . --baseline BASELINE --report ranges.json
```

The optional [Blender job](../../../tools/District20/TREE/author.py) reads Q01M wood from the checker's optional author JSON. It excludes the separate foliage stream. The authoritative sources are [school.py](../../../tools/District20/TREE/school.py) and [canopy.py](../../../tools/District20/TREE/canopy.py).
