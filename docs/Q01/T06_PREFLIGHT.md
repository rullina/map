# T-06 · Terrain seam preflight

**Candidate Q02.** The nominal grid joins Q01 south to Q02 north. The [workflow](../WORKFLOW.md) uses Q02 as the next example. This selects a test edge only. Q02 readiness remains unverified.

At preflight only Q01 was published. All four sides had 331 samples each. Nominal alignment, direction, whole meters, spacing and corners passed. Without a Q02 profile, the two-sided comparison remained pending. T-06 stays open.

## Reproduce

Run from the root without Unity or extra packages.

```sh
python tools/check_border_profile.py --neighbor Q02
python tools/test_border_profile.py -v
```

The first command reads the [nominal grid](../../map/cells.csv) and [published profiles](border_heights.csv) without regenerating terrain. The second uses synthetic cases including between-sample discrepancies. Use `tools/Q01/terrain_check.py` to compare the table against the exported Q01 surface.

## Check a Q02 profile

Export the north edge **from Q02’s own surface**. Never copy Q01. Match `border_heights.csv` headers and format for side, along-edge offset, X, Z and local ground Y in meters. Order N/S west to east and E/W north to south. Include both endpoints, whole meters and all slope breaks. Maximum spacing is 1 m with 0.1 mm coordinate tolerance.

```sh
python tools/check_border_profile.py --neighbor Q02 --candidate path/to/q02-north.csv
```

Compare piecewise linear profiles at both sets of nodes. Nonzero exit indicates format, coverage or direction errors, or deviation above 1 mm. This tolerance measures digital agreement in a shared horizontal and vertical system. It says nothing about survey or registration accuracy. Report revision, Q02 profile source, node count and maximum discrepancy. Passing neither verifies the neighbor in Unity nor closes T-06.
