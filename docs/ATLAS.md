# Tavda Atlas · Q01.9-interiors.1

2026-12-27 · [Map](../index.html) · [Workflow](WORKFLOW.md) · [Data](../map/atlas.json)

Unity **6000.3.30f1** · URP 17.3.0

## Active cells

### Q01 · 5 of 10

- [x] **Bounds and scale**. Verified 300 × 300 m. X runs from −1369 to −1069, Z from −506 to −206. North is −Z. Check absolute alignment separately.
- [x] **Building footprints**. Verified 40 footprints. Two adjacent outlines inform seam checks. Their models are unloaded.
- [x] **Roads and paths**. All 12 centerlines are covered. No plan-view gaps found along 1,841.45 m of source lines. Widths are estimates.
- [x] **Terrain and collider**. 17,010 samples on one surface. At 0c8ed0f a Unity capsule traversed the porch, crossing, road edges, field and open slope. Subsidence and ditches need survey data.
- [x] **Rebuild and files**. Regeneration and offline checks passed. At 0c8ed0f in Unity 6000.3.30f1, Pass 1/2 and Pass 2/2 succeeded. The Win64 Player built with zero errors and warnings.
- [ ] **Georeferencing**. At Pushkina and Narodnaya, separate captures gave offsets of 13.1 m in 2024 and 2.1 m in 2021. Both list 5 m accuracy. Obtain independent ground control or orthophoto alignment.
- [ ] **Facades and rooms**. Official facade photos and area figures are available. Verify window axes, finish color, roof and room layout. Distinguish numbers 27 and 29.
- [ ] **Yards and street details**. Use recent images to check passages, sidewalks, parking, lights, signs, plaques, flower beds and potholes. Cars and flower beds can be hidden. Potholes remain unconfirmed.
- [ ] **Neighbor seams**. 16 exits and 1,324 profile values are available. Detailed models of Q02, Q04, Q06 and Q08 are unavailable for traversal tests.
- [ ] **Unity checks**. At 0c8ed0f the initial frames matched byte for byte at 1344 × 814. A/D worked in Game and Player. The Q01.9 sign passed cache validation. Check the lettering in Game and Player and test the right mouse button separately in Player.

## Plan

### T-10 · P0 · Q01 · Later

**Register interior views with the district**. Confirm each entrance, floor level, orientation, room scale and walkable route before connecting it to the street. [Source](../docs/Interiors/README.md)

### T-01 · P0 · Q01 · In progress

**Verify in Unity**. At 0c8ed0f the Win64 Player built with zero errors and warnings. Both passes succeeded. Check the Q01.9 stadium and sign, the right mouse button in Player and the remaining views and layers per protocol. [Source](../docs/Q01/REVIEW.md)

### T-08 · P0 · Q01 · In progress

**Compare the build with published views**. At 0c8ed0f Game and Player matched byte for byte at 1344 × 814. Orientation and A/D were confirmed. The corrected Q01.8 sign cache passed the lettering check. Capture Game and Player frames and test the right mouse button in Player. [Source](../docs/Q01/REVIEW.md)

### T-02 · P0 · Q01 · In progress

**Check intersection alignment**. At Pushkina and Narodnaya, WV02 on 2021-04-15 gave 2.1 m and WV03 on 2024-09-20 gave 13.1 m. Obtain ground control or an independently georeferenced orthophoto. [Source](../docs/Q01/visual_check_wayback.csv)

### T-03 · P1 · Q01 · In progress

**Survey all nine sectors**. Use the sector checklist for each 100 m square. Verify ground, facades, paths, street furniture and individual plants against located photos. Record gaps separately. [Source](../docs/Q01/SURVEY.md)

### T-04 · P1 · Q01 · Needs review

**Check the school mock-up**. Use available areas and photos. Verify floors and finishes. Compare the facade of number 29 with a recent image. [Source](../docs/Q01/INTERIOR.md)

### T-05 · P0 · Q01 · Done

**Sloped surfaces**. At 0c8ed0f a temporary capsule crossed the porch, crossing, road edges, field and open slope. [Source](../docs/Q01/REVIEW.md)

### T-06 · P1 · Q01 · Later

**Check boundary seams**. Once a neighbor is selected, check all exits, elevations, building ownership and fences. [Source](../docs/Q01/seams.csv)

### T-07 · P1 · Q01 · Done

**Isolate the first cell**. One cell remains in the project. The map background moved outside Unity. [Source](../docs/Q01/validation.txt)

## Journal

### E-37 · Q01 · 2026-12-27 · Interior team handoff

32 reports received. 105 playable studies remain provisional. Recovered 28 access checks. Hotel No. 1 needs a layout comparison. No new acceptance. [Materials](../docs/Interiors/HANDOFF.md)

### E-36 · Q01 · 2026-12-27 · Citywide interior studies

Playable prototype with placeholder art. 105 partial views at 62 of 325 listed venues. 39 candidate building matches. No verified street connections, complete 1:1 interiors or final art approval. Use F6. Visual refinement deferred. [Materials](../docs/Interiors/README.md)

### E-28 · Q01 · 2026-12-26 · English Atlas and tools

Added English desktop labels and translated field guidance. Kept v1 backup keys, measurements and acceptance unchanged. No new Unity or survey evidence. [Materials](../docs/WORKFLOW.md)

### E-27 · Q01 · 2026-12-26 · Stadium and live cell status

Revised the track, striped frames, goal areas and screens using the school photograph. Offline checks sampled 17,010 points. Added a shared work map for Q02–Q11. Field coverage, neighbor traversal and current Unity tests remain open. [Materials](../docs/Q01/REVIEW.md)

### E-26 · Q01 · 2026-12-26 · Photo review by sector

Added 14 topics per sector and linked 40 buildings, 251 illustrative trees and 195 illustrative shrubs to the plan. No new field observations or acceptance marks. [Materials](../docs/Q01/SURVEY.md)

### E-25 · Q01 · 2026-12-26 · Desktop progress report

Added a filterable Q01 report with nine Blender views. Two offline builds reproduced all twelve modules. Unity and the Q02 seam remain open. [Materials](../index.html)

### E-24 · Q01 · 2026-12-26 · Simpler chat setup

Removed the identity prompt and the related handoff restrictions. Assignment ownership is unchanged. [Materials](../AGENTS.md)

### E-23 · Q01 · 2026-12-25 · Agent reading and merge safeguards

Moved task-specific instructions behind required links. Kept assignment rules. No change to model evidence or acceptance. [Materials](../AGENTS.md)

### E-22 · Q01 · 2026-12-25 · Shared English guidance

Centralized the agent rule and translated technical reviews, source guidance and Atlas records. Preserved identifiers, decisions, check status and Unity evidence. No new model or acceptance claims. [Materials](../AGENTS.md)

### E-21 · Q01 · 2026-12-25 · English task and verification guidance

Translated agent prompts and checklist guidance. Kept checklist indices and reviewed the Q01 evidence against the recorded revision. No new Unity acceptance. [Materials](../docs/WORKFLOW.md)

### E-20 · Q01 · 2026-12-21 · Assignment ownership

Only explicit owner permission allows taking over or duplicating assigned work, even in part or before ВЗЯЛ. When blocked, await reassignment and continue independent work. [Materials](../AGENTS.md)

### E-19 · Q01 · 2026-12-21 · Chat setup (retired)

Superseded by E-24. [Materials](../AGENTS.md)

### E-18 · Q01 · 2026-12-20 · Handoff model and effort

Recommend a model and effort for remaining work in assignments and transfers. [Materials](../AGENTS.md)

### E-17 · Q01 · 2026-12-19 · Source attribution check

Main gained a CSV checker, instructions and a synthetic example. Twelve Python tests passed. [Materials](https://github.com/rullina/map/pull/16)

### E-16 · Q01 · 2026-12-19 · Local backup protection

Git ignores dated backups in subdirectories. The index check catches forced additions. [Materials](https://github.com/rullina/map/pull/17)

### E-15 · Q01 · 2026-12-19 · Import missing records

Main gained selective progress import without replacing existing records. A trial merge passed 21 desktop Chromium tests. [Materials](https://github.com/rullina/map/pull/6)

### E-14 · Q01 · 2026-12-19 · Desktop checks only

The owner selected desktop exclusively. Test progress import and recovery in desktop Chromium. [Materials](../docs/WORKFLOW.md)

### E-13 · Q01 · 2026-12-19 · Game Atlas and asset links

The “Источники” menu links to the game Atlas, Design, asset selection and test rigs. [Materials](../README.md)

### E-12 · Q01 · 2026-12-19 · Ready-made Kvartal 01 assets

Rules cover purchased Unity packages and materials under the owner’s personal permissions. [Materials](../AGENTS.md)

### E-11 · Q01 · 2026-12-18 · Entrance sign readability

Corrected both lines in the generator and rebuilt the cache. Old lettering order failed and the new cache passed. Game and Player confirmation pending. [Materials](../docs/Q01/REVIEW.md)

### E-10 · Q01 · 2026-12-18 · Game and Win64 Player

Verified build, both rebuilds, frame orientation and PhysX routes at 0c8ed0f. The entrance sign was mirrored. Player right-click pending. [Materials](../docs/Q01/REVIEW.md)

### E-09 · Q01 · 2026-12-18 · Second dated intersection capture

Measured four junctions on WV02. Pushkina × Narodnaya differs from WV03. Keep geometry under review. Saved sources and readings. [Materials](../docs/Q01/visual_check_wayback.csv)

### E-08 · Q01 · 2026-12-18 · Unity opening view

Fitted the opening field of view to nine published markings. Final Game and Player comparison pending. [Materials](../docs/Q01/REVIEW.md)

### E-07 · Q01 · 2026-12-18 · Game frame orientation

Projection revealed mirroring. Added a URP pass and aligned camera controls. Cache reproduced exactly. Unity frame check pending. [Materials](../docs/Q01/REVIEW.md)

### E-06 · Q01 · 2026-12-18 · Unity target

Owner selected Unity 6000.3.30f1 LTS and URP 17.3.0. Verified revision and URP GUIDs. Compilation and launch in the new editor pending. [Materials](../docs/Q01/SOURCES.md)

### E-05 · Q01 · 2026-12-18 · Atlas and Design

Map, terrain, checklists, journal, queue, page registry, export and agent tasks. Track evidence separately from decisions. [Materials](../map/progress.json)

### E-04 · Q01 · 2026-12-18 · Facade and two floors

Corrected canopy and door using school photos. Added a call button, screens and field lights. Layout remains hypothetical. [Materials](../docs/Q01/INTERIOR.md)

### E-03 · Q01 · 2026-12-18 · Optional decoration

Removed 33 unverified structures. Six cars and two illustrative flower beds near the gate. Vegetation moved to a separate layer. [Materials](../tools/Q01/streetscape.py)

### E-02 · Q01 · 2026-12-18 · Background and road step removed

Excluded 71 city chunks from Unity. Roads and terrain now share one collider. Removed the 6.5 cm step. [Materials](../docs/Q01/terrain_check.txt)

### E-01 · Q01 · 2026-12-18 · Independent review

Fixed C# errors, north orientation, 382.90 m of uncovered axes and the school entrance. OSM node offset fell from 17.66 to 0.09 m. [Materials](../docs/Q01/roads.csv)

