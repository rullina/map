# Q32 north seam gate

Run with Python 3.10+ from this tool folder. The gate uses the standard library and the pinned checkout's profile validator.

```text
python -B test_check.py MAP_ROOT
python -B check.py --root MAP_ROOT --baseline
python -B check.py --root MAP_ROOT --candidate Q32_DELIVERY
```

Use the base Map checkout for MAP_ROOT and the Q32 desk's deliver folder for Q32_DELIVERY. An integration directory can serve as both roots if the pinned baseline files still match. Candidate mode requires the Q32 override, Q01M cache, border profile CSV and seam CSV at their normal repository paths. Exit 0 returns JSON with hashes and measured residuals. Exit 1 reports the first failing check.

Text fingerprints normalize CRLF to LF. Mesh fingerprints cover the original bytes.

The gate measures Q32 north and Q33 south across X −469 to −169 m at Z 94 m. It compares actual cache vertices and material/RGB over the union of breakpoints, including narrow shoulders. It checks the four declared profile sides for anchors and corner consistency, then compares the shared profile with the corresponding cache and neighbor. Seven way IDs must cross exactly once on each side, with opposing outward headings within 0.1° and reciprocal XZ, Y and width within 1 mm. Both caches must match the pinned source-band reference within 1 mm of cumulative material/RGB disagreement.

The NW endpoint check includes the real Q14 south cache and its 0.730274 m off-axis road and shoulder spill. A full traversal through Q13, other Q32 seams, runtime collision, visual review and independent ground truth are outside this gate.
