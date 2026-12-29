# Cell workflow

[Current queue](ATLAS.md) · [Decisions](IDEAS.md) · [PC checks](NEXT.md) · [Source catalog](SOURCES.md)

## From request to patch

Check [write scope](AGENT_TASKS.md#write-scope) first. On a worker branch, keep records in the assigned cell and run regenerating checks in a separate copy. The cell status is the worker's Atlas update. Shared builds and updates below belong to the integrator.

1. Record the commit and the cell ID and bounds from [cells.csv](../map/cells.csv). Identify neighbors, the owner’s request and acceptance criteria. Distinguish scene observations, objects created on Play, files on disk and report claims. Save comparable views before editing.
2. Create a cell record in `docs/Qxx`. For a new cell, reuse the [Q01](Q01/REVIEW.md) table structure with fresh observations. For each of nine 100 m sectors, record overhead and eye-level views, elevations and gaps. Check edges, private yards, vacant lots and shortcuts separately.
3. Fix startup, scale and alignment first. Then address terrain and roads, major structures and entrances, fences and trees. Refine small objects and textures after validating the basics. For each edit record sector, ID, observation, link, date, accuracy, conclusion, code change and test result.
4. Identify Blender renders accurately. Never present them as editor screenshots. For repeatable views, record XYZ, direction, FOV and resolution. Keep a consistent time period. Apply [source rules](SOURCES.md) to public material and [log access failures](LOCAL_AGENT.md).
5. Before delivery, build, compare with the previous version, document unresolved differences and update Atlas. Deliver the source and cache patch, check log and a short next task. Commit coherent changes without rewriting history.

Recommend a [model and effort](../AGENTS.md#handoffs) for the remaining work with every task or patch handoff.

## Lessons from the original archive

| Finding | Prevent recurrence |
|---|---|
| A 1 km background chunk was mistaken for the work area | Use the CSV row for the 300 m square. Keep the city layer in Atlas. |
| Accurate exterior walls still left the door axis 17.66 m from its node | Check entrances independently of the outline. The gap is now 0.09 m. Get a separate source for height. |
| A mask removed sections of Pushkina and Kalinina | Of 1,841.45 m of centerlines, 382.90 m lacked coverage. Measure the full line difference against the union of actual road polygons. Check widths and shoulders separately. |
| North was wrong and interpolation methods differed | Check widely separated nodes, both diagonals, loaded float32 values and a collider section. Use one coordinate system through export. |
| CS0246, CS0120, CS0139 and an incorrect URP GUID | Check game compilation, references, import, Play and rebuild separately. Inspect Console and shader loading in Player. |
| Speculative sheds, potholes and cars appeared factual | 33 extra buildings were removed. Keep variable details separate, scale detail to evidence and fix generator seeds. |
| Multiple school addresses and old signs | Identify the building by neighbors and geometry. Never infer plans or labels from the organization name. Record alternatives and dates. |
| One percentage conflated different kinds of readiness | Require a criterion and supporting document for every check. Track checklist completion, photo coverage and positional accuracy separately. |

## Spatial contract

Use meters. X = (longitude − 65.274283) × 58918.784086. Z = (58.043420 − latitude) × 111319.490793. Y points up. H = 44 + Y. This local spherical approximation uses a source PNG with unknown vertical datum. For OBJ, local X is mirrored and triangle winding is reversed. Binary Q01M already uses Unity coordinates. Add `origin_world` exactly once.

Include minimum X and Z and exclude maxima. Assign a building by the original grid’s center rule, averaging vertices without the closing duplicate. Keep the OSM ID even for protruding geometry. For example, 274846171 belongs to Q01 and overlaps Q02 by 0.46 m². Never duplicate it. Check every line intersecting the window, even when its starting point lies outside.

Check at least four widely spaced control points and an independent fifth. Record ΔX, ΔZ and distance with source accuracy. At the disputed Pushkina–Narodnaya node in Q01, one image gave 13.1 m with stated accuracy of 5 m. Check that the next image is independent. Do not shift the entire network based on this node.

Use `tools/Q01/grid.json` and `height_Q01.png` for terrain. Rows start in the north. Y = U16 × 70 / 65535. Both triangles share the diagonal u + v = 1. Use H from `generate.py`. Clip surfaces to both triangles, avoid double coverage and maintain one ground surface. Offset markings visually only. For depressions, verify actual depth and update surface, collider and profiles together.

Compare [boundary heights](Q01/border_heights.csv) from both sides, including breakpoints, profiles between nodes and [16 exits](Q01/seams.csv). Match width, direction, material, Y, sidewalk, shoulder and any ditches. Cross both ways and check for duplicates and flicker. Use the [district manifest and joint tests](Q01/DISTRICT.md). Keep Q01 independently loadable. Every building requires [per-property reconstruction](../.agents/skills/tavda-map/references/properties.md), including original or licensed textures and dated street details. A footprint proxy cannot pass visual review.

Boundary files use `side,m from west or north edge,X,Z,ground Y`. The reader also accepts the original Russian header. Keep column order and units unchanged.

Start with [T-06 preflight](Q01/T06_PREFLIGHT.md) for the Q01–Q02 terrain seam. It checks the shared boundary profile. Test geometry and the scene separately.

## Run from the project root

Use Unity 6000.3.30f1 LTS, revision `2fdaaa454674`. Hub reads [ProjectVersion.txt](../ProjectSettings/ProjectVersion.txt). [manifest.json](../Packages/manifest.json) pins URP 17.3.0.

Tested with Python 3.12. Install dependencies in a virtual environment. Save edits first and run in a working copy because verification rewrites derived files twice.

```sh
python -m pip install -r tools/Q01/requirements.txt
python map/build.py
python tools/verify.py
```

Geometry inputs in `tools/Q01` are `source.json`, `grid.json`, `height_Q01.png`, `palette.txt`, `generate.py`, `streetscape.py`, `crossing.py` and `interior.py`. Generation writes `tools/Q01/models`, `rooms.json` and `Assets/StreamingAssets/quarters`. Git excludes reproducible OBJ and MTL files. The editor needs the tracked cache and all `.meta` files. Verification compares SHA-256 across two runs and checks geometry, materials, road lines, outlines, room areas, triangles, slopes, foundations, boundaries, metadata and Atlas. Review `git diff` after changes. Offline checks cannot complete [editor verification](NEXT.md).

## Update Atlas

Design stores terrain decisions, the plan lists work and the journal records results. Open the files locally without keys or a server. Qualify asset task IDs by repository, for example `map/T-03`. [Game roadmap](https://github.com/rullina/kvartal01/blob/main/docs/ROADMAP.md) · [Design](https://github.com/rullina/kvartal01/blob/main/docs/DESIGN.md) · [Assets](https://github.com/rullina/assets/blob/main/README.md)

- Update `version`, `date` and `active` in `map/atlas.json`. The `facts` apply to Q01. Prepend `[ID, ISO date, cell, title, change and verification, path]` to `events`. Keep previous events. Each `tasks` row is `[ID, cell, P0–P3, status, title, criterion, path]`. Keep IDs stable through `next`, `wip`, `after`, `done` and `future`.
- Each `ideas` row is `[ID, group, priority, decision, title, text, source]`. Keep the original v1 keys in files and exports. Atlas displays the group keys as Ideas, Wishes, Constraints and References, and the decision keys as Consider, Keep, Defer and Remove. Group values are `Идеи`, `Хотелки`, `Ограничения`, `Референсы`. Decision values are `Рассмотреть`, `Оставить`, `Отложить`, `Убрать`. Keep agent proposals under consideration until the owner decides. Accepting an idea leaves its test open.
- Each `blocked` row is `[WEB-ID, cell, priority, service, URL, reason, check]`. Store the latest attempt date by ID in `attempts`. Record every failure immediately. Log all results, including negative ones, in the cell journal.
- In `map/progress.json`, key `items` by ID. The `done` indices run from 0 to 9. Never reorder criteria without migration. Each `tests` row holds the name, common criterion and Q01 evidence in that order. Record separate evidence for the next cell. Never copy Q01 checkmarks. Preserve the selected order in `queue`.
- Compare the `tavda-handoff-v1` package version with main. Merge notes, local decisions and tasks by ID. Verify every new checkmark. Show both versions on conflict. Never replace repository files with a local export. The action log excludes per-keystroke drafts. Read current values from `progress`.
- Run the commands below. The builder copies JSON, Q01 sectors, seams, junctions, active building centers and generated plant positions into HTML and regenerates `docs/ATLAS.md`, `docs/IDEAS.md`, `docs/WEB_BACKLOG.md` and `map/cells.csv`. Check links, names, dates and evidence for losses. Commit data, page and journal together.

```sh
python map/build.py
python map/build.py --check
```

To edit the map, extract into a new directory outside the repository. It contains `template.html`, `app.js`, `data.json` and WebP images. Replace views after model changes. Always source sectors, seams and junctions from `docs/Q01`. After terrain changes, update `grid.data` in `data.json`, the profile and elevation labels. Preserve existing cell numbers.

```sh
python map/build.py --extract ../atlas-edit
python map/build.py --from-dir ../atlas-edit
python map/build.py --check
```

In a desktop browser, test both `?lang=en` and `?lang=ru`. Search for Q02, Pushkina 29 and Пушкина 29, plan and checkmark, decision and note, reload, export and restore, elevation selection, gallery, AI package and WEB. Export a backup before switching versions or browsers.

The progress transfer test opens local `index.html` offline in a fresh profile and leaves user data untouched. Run locally with these commands.

```sh
python -m pip install -r tools/requirements-atlas.txt
python -m playwright install --only-shell chromium
python tools/test_progress_import.py -v
```

If Chromium is installed, set `CHROMIUM` to its path instead of installing it.

GitHub Actions runs **Atlas offline checks** on Atlas changes in PRs targeting `main` and pushes to `main`. You can also run it manually from Actions. It checks generated files and browser behavior. It does not launch Unity.
