# Q03 street fronts | Q01.15 review

**Fix the street name in the view menu.** Both sampled Pushkina fronts and the Zavodskaya control display as Kirova with their internal prefix still attached. A reviewer could attribute feedback to the wrong street. The destination uses the correct site position. Keep the group name, IDs and geometry unchanged.

## Review sheet

| OSM way ID | Source street | Menu street | Recorded width × depth (m) | Largest span difference (mm) |
|---|---|---|---:|---:|
| 274469320 | Kirova | Kirova | 9.10 × 7.94 | 5.8 |
| 274469324 | Kirova | Kirova | 8.43 × 13.48 | 7.3 |
| 274846218 | Pushkina | **Kirova** | 10.15 × 9.48 | 3.9 |
| 274846223 | Pushkina | **Kirova** | 9.88 × 8.97 | 3.0 |
| 274846110 | Zavodskaya control | **Kirova** | 14.24 × 9.93 | 15.8 |

All five IDs occur once in the site list, replacement entries and proxy removal list. Prefab roots match placement within 1 mm and recorded orientation within 0.1° at unit scale. Main collider sizes match the recorded dimensions, including two equal sections for the control. Projecting mapped walls onto prefab axes gives the span differences above. These measure internal agreement only. The sources share geometry.

## Evidence and scope

- Local main at `D:/Unity/Projects/map`, `6f08a3ecb2239390b780d198279c8937df56f6bd`. The related handoff points to this merge. Sampled delivered studies, all still previews. Existing `docs/District15/Sources/Q03/properties/pair_checks.txt` covers placement and traversal. This check follows street identity into the menu.
- Joined the local OSM extract `../Tavda-Q03-draft/map.json` by way ID and version to `tools/Q03/osm.json`, then matched street tags to named road ways in `docs/Q03/roads.csv`. The frozen record keeps the number but drops the street at `tools/Q03/freeze.py` line 32. © OpenStreetMap contributors, ODbL 1.0. The sampled way edits date to April 2014. No live registry check.
- In the properties folder above, `SOUTH.md` lines 9–16 document July 2018 Kirova views. `SIDE.md` lines 65–78 document September 2014 side streets and define K as Pushkina and Z as Zavodskaya. The 2024 reference date does not establish present appearance. No image, Unity, runtime collision or owner acceptance check.
- `Assets/StreamingAssets/Paired/Q03/sites.json` supplies the labels. Under `Assets/Scripts/Tavda/`, `TavdaNeighborhood.cs` lines 103–117 decode only P and U before defaulting to Kirova. `TavdaWorldBootstrap.cs` line 406 registers those views. `TavdaFreeCameraController.cs` lines 208–226 use the group prefix for navigation and the full name for each button.

## Regression and integration

Run `python -B check_fronts.py` beside this file with the local projects in place. The checker interprets the literal C# branches offline. Current exit 1 reproduces three mismatches. In memory, adding K → Pushkina and Z → Zavodskaya and stripping one prefix character passed all five IDs plus synthetic P, U and unprefixed alphanumeric controls. No shared files changed.

**Next step for the integrator (Sol Medium)** — add those branches before the fallback in Q03 only. Keep “Kirova east” as the group. Require exit 0, then verify the five button names and unchanged destinations in the next authorized Unity review.
Integration update · Both missing branches are now implemented. The same checker passed on all five sites. Retain the initial failures above as the baseline.
