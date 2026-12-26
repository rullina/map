# Live Atlas

Open the hosted Atlas or use the progress tab in the desktop copy. The joint map reads a small public JSON snapshot from the `atlas-live` branch every 15 seconds while visible over HTTP. Each push to `main` or `work/Qxx` triggers GitHub Actions. Allow time for Actions and the CDN. Unsaved work, private notes, photos and local browser checkmarks stay off the feed. Offline snapshots cannot reserve a cell. The detailed Q01 gallery follows the deployed version. Project checks in the joint map come from main. Sector reports come from the working branch and cannot grant acceptance.

The [local district preview](Q01/DISTRICT.md) joins Q01, Q02, Q03, Q04 and Q06. These cells have existing owners. Check their status before assigning any property.

## One cell per chat

Use Sol High or equivalent. Start from current main in an isolated clean clone. Use the corresponding Atlas prompt. Q02–Q11 are proposed parallel slots. Q12 is a reserve. Check assignments before claiming. The branch creation uses an empty expected remote ref so only one claimant can win. Stop on a rejected claim. Do not take over an existing branch. No chat starts when a prompt is copied.

For example, once assigned Q02, run `python tools/cell.py claim Q02`. Work in `tools/Q02/`, `docs/Q02/`, `cells/Q02/` and `Assets/StreamingAssets/quarters/q02_*` with matching metadata. Preserve existing work. Follow [the spatial contract](WORKFLOW.md#spatial-contract). Keep Q01 independently loadable. Use a separate manifest with the Q01M v1 format, your own bounds, origins, building IDs and terrain. Never edit shared files, the HTML or other cells from a worker branch. Its public status file is the Atlas update. Integrate global changes from main after review.

Commit reviewed changes locally first. These commands push all committed changes on your cell branch.

```sh
python tools/cell.py report Q02 research "Reviewing street evidence"
python tools/cell.py report Q02 blocked "Independent elevation reference missing"
```

Valid phases are `research`, `model`, `verify`, `blocked` and `review`. Use `--evidence docs/Q02/REVIEW.md --sectors A1 B1` only after the cited file documents full coverage of both sectors. The list replaces the prior list. Use `--sectors` alone to clear it. Keep descriptions public and concise. Never include personal data. Open a PR with evidence. Only an integrator can accept checks in main. Delete the worker branch after review if authorized.

## Assembly

Use `python tools/assemble.py Q01 --out ../district` with a new output directory. Add other reviewed IDs after their files have landed. The preflight requires unique building ownership, matching bounds, connected tiles, four boundary profiles per cell, compatible road exits and at most 1 mm height disagreement along every shared edge. It checks the union of profile breakpoints. Supply `docs/Qxx/border_heights.csv` and `seams.csv` in Q01 format.

The output is a combined exterior OBJ and MTL in metres. As in the original exporter, OBJ mirrors X and reverses winding. It omits floor alternatives. This is a geometry review step. A multi-cell Unity loader, materials, interactive traversal, enabled cells and performance require separate acceptance. Q01 remains the only playable scene tile.
