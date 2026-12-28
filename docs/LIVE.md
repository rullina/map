# Live Atlas

Open **Progress** in the hosted Atlas or a desktop copy. Over HTTP(S), the visible report checks the public `atlas-live` snapshot every 15 seconds. Pushes to `main` or `work/Q*` trigger GitHub Actions. Allow for publication and CDN delay. Offline copies cannot reserve cells.

Project checks come from main. Branch reports cannot grant acceptance. The Q01 gallery follows the deployed version. Private notes, photos and browser checkmarks stay local.

The [current district](District19/README.md) adds 20 inspection views. The [District18 desktop review](District18/Desktop.md) loaded 24 connected cells. Offline checks covered 38 internal borders and 164 shared exits. The [district manifest](../Assets/StreamingAssets/quarters/district.json) lists loaded cells. M isolates Q01 and returns to the district. The [five-cell preview](Q01/DISTRICT.md) is historical. Loaded cells can still have active owners and unresolved reviews.

The [manual walkthrough](NEXT.md) for [issue #46](https://github.com/rullina/map/issues/46) is review only. No claims, edits or publication. The owner chooses priorities and accepts visual results.

## One cell per chat

For separately authorized cell work, use Sol High or equivalent. Follow [assignment rules](../AGENTS.md#assigned-work) from the moment work is assigned. Check cell and property ownership, including unmerged work. Copying a prompt starts no chat and grants no assignment. Never duplicate or take over work without explicit owner approval. If blocked, report it and await reassignment while continuing independent steps.

**Only with publication authority**, start from current main in a clean isolated clone. Both `claim` and `report` commit status changes and push the branch. An empty expected remote ref lets only one claim succeed. Stop on a rejected claim. Do not take over an existing branch.

For example, if explicitly assigned a new Q02 branch, run `python tools/cell.py claim Q02`. Work in `tools/Q02/`, `docs/Q02/`, `cells/Q02/` and `Assets/StreamingAssets/quarters/q02_*` with matching metadata. Preserve existing work. Follow [the spatial contract](WORKFLOW.md#spatial-contract). Keep Q01 independently loadable. Use a separate manifest with the Q01M v1 format, your own bounds, origins, building IDs and terrain. Never edit shared files, the HTML or other cells from a worker branch. The cell’s status file supplies its Atlas update. The integrator handles shared changes and Atlas updates after review.

Commit reviewed changes locally first. Each authorized report pushes all commits on your cell branch.

```sh
python tools/cell.py report Q02 research "Reviewing street evidence"
python tools/cell.py report Q02 blocked "Independent elevation reference missing"
```

Valid phases are `research`, `model`, `verify`, `blocked` and `review`. For review or sector claims, cite an existing file in that cell. Use `--evidence docs/Q02/REVIEW.md --sectors A1 B1` only after it documents full coverage of both sectors. The list replaces the prior list. Use `--sectors` alone to clear it. Keep descriptions public and concise. Never include personal data. If authorized, open a PR with evidence. Only an integrator can accept checks in main. Delete the worker branch after review if authorized.

## Assembly

For an exterior export, run `python tools/assemble.py Q01 --out ../district` with an unused output directory. Add reviewed connected cell IDs before `--out` as needed. The preflight requires unique building ownership, matching bounds, connected tiles, four boundary profiles per cell, compatible road exits and at most 1 mm height disagreement along every shared edge. It checks the union of profile breakpoints. Supply `docs/Qxx/border_heights.csv` and `seams.csv` in Q01 format.

The output is a combined exterior OBJ and MTL in metres. As in the original exporter, OBJ mirrors X and reverses winding. It omits floor alternatives. This checks exported geometry only. The integrator verifies the joined scene and Q01 isolation separately in Unity, including materials, traversal and performance.
