# Tavda 1:1 · District and School No. 1

**Школа № 1 → улица Ленина** · [Продолжить на другом ПК](docs/Q01/CONTINUE.md) · [18 ракурсов из игры](docs/Q01/SCHOOL41.md#кадры-из-игры) · [Что изменилось](docs/Q01/SCHOOL41.md) · [Материалы и источники](docs/Q01/SCHOOL41_SOURCES.md) · [Сборка и проверки](tools/school41/README.md)

В проекте Unity есть маршрут с 49 остановками и 41 дом с вымышленной планировкой. Откройте корневую папку в Unity 6000.3.30f1, выберите сцену `Assets/Scenes/TavdaMain.unity` и соберите игру для Windows x64. Обзор начинается в собранной игре. **F2** и **F3** переключают остановки, **F4** открывает дом, **F5** возвращает к школе, **P** включает прогулку, **F1** скрывает подсказки. Как выглядит школа сегодня, ещё предстоит сверить по фотографиям.

**Центр Тавды** · [Парк со стороны улицы Ленина](docs/Park/index.html) · [Покрытия и источники](docs/Park/README.md) · [Испытание машины у парка · F7](docs/Park/Traction.md)

**District 20** · [Q32, trees, school and parked cars](docs/District20/README.md) · [25-cell walkthrough](docs/District20/Walkthrough.html)

Q32 adds 300 m of ground south of 107 Kirova. The [automated desktop review](docs/District20/README.md) covered all seven crossings, the school study, vegetation and six new vehicle shells. Q13 is still outside the loaded floor.

**District 19 release** · [Windows preview](docs/District19/captures/Screen.png) · [Open the model](#open-the-model) · [26 property inspections](docs/District19/README.md) · [Desktop checks](docs/District19/Desktop.md) · [Review sheet](docs/District19/Walkthrough.html)

The existing Windows release covers 24 joined cells. Press **Tab → Inspect properties** to compare an address with the district. Use **P** on open ground for a collision-aware walk. [Issue 46](https://github.com/rullina/map/issues/46) tracks the manual review. Earlier [District 18 results](docs/District18/Desktop.md) cover the original six inspections.

[Q01.18 · June 2019 street, sun clock and Field Atlas](docs/District18/README.md) · [3D field guide](docs/District18/FieldAtlas.md) · [Environment decisions](docs/District18/Environment.md)

**[Live work map and parallel cells](docs/LIVE.md)** · **[Progress on desktop](index.html#progress)** · **[Continue the desktop review](docs/NEXT.md)** · [Plan and journal](docs/ATLAS.md) · [Design](docs/IDEAS.md) · [Before and after](docs/Q01/REVIEW.md) · [Download project](https://github.com/rullina/map/archive/refs/heads/main.zip)

Tavda Atlas tracks geometry and terrain checks. Use `rullina/kvartal01` for game implementation and design, and `rullina/assets` for material selection and test rigs. These links appear in the offline Atlas **Sources** menu. [Game design](https://github.com/rullina/kvartal01/blob/main/docs/DESIGN.md) · [Assets](https://github.com/rullina/assets/blob/main/README.md)

Use [Task Handoff](.agents/skills/task-handoff/SKILL.md) to resume one task in another chat.

![Tavda Atlas map and checks](docs/views/atlas.png)

<a name="открыть-атлас"></a>
## Open Atlas

Download and extract the ZIP on a PC. Open **index.html** in a desktop browser. That file alone runs the map. GitHub displays its HTML source. The map, search, terrain and views work without external tiles. External links require a network connection.

- Atlas uses English unless the browser language is Russian. **EN** or **RU** opens the other language in a new tab. Download unsaved edits before switching. To select English directly, open `index.html?lang=en#progress`. Both languages use the same v1 backup format.
- Search for Q02 or Pushkina 29, select a cell or use the arrow keys. The 1,156 cells are for planning. See the [Unity manifest](Assets/StreamingAssets/quarters/district.json) for the loaded cells. Q01 borders Q06 north, Q04 east, Q02 south and Q08 west.
- Click the school image for nine views. Select a point in Terrain to see its north–south profile. Q01 has 7.77 m of modeled relief. The cell record lists sectors and road exits.
- Expand a checklist row for details. At District18, Q01 had passed 5 of 10 [Atlas criteria](map/progress.json). Automated district checks do not grant visual approval.
- Bookmark a cell to add it to the plan. Design stores ideas, wishes, constraints and references. The journal combines published events with the last 200 local actions. Sources lists links for a local browser.
- If saved progress changes after loading or last saving in this tab, autosave keeps new edits only in the open tab. Download this tab’s progress before reloading. Tabs do not merge automatically.
- **Progress** opens the Q01 report. Use `index.html#progress` for direct access. Filter tasks, expand checks and browse the nine Blender views. The report shows published evidence separately from local checklist totals.
- **Sector details** opens nine 100 m sectors in any selected cell. For Q01, select a building, tree or shrub on the plan. Click empty space for a new observation. Save the photo URL, date if known, viewpoint and finding. Only **Matched to photo** counts as a local match. [Survey method](docs/Q01/SURVEY.md)
- **File** exports and loads JSON backups. Before replacement, review changes to checks, notes, queue, ideas and decisions. Download current progress to keep a copy. Import stops if stored progress changed since this tab loaded or last saved. Download this tab’s edits if needed, reload and retry. File read and storage write failures also preserve current progress. Export before moving the file or changing browsers or versions. The AI button downloads the selected cell with notes, decisions and tasks. Review it before sharing. Local edits reach GitHub only after review and commit.
- **Add missing** imports only new cell, survey, queue, decision and idea records. Existing records, even empty ones, remain unchanged. New cells go to the end of the queue. Current history and version stay intact. A decision for a matching idea ID with different content does not transfer.

## Open the model

Run `Tavda.exe` normally from an extracted Windows x64 build. For the source project, add the folder containing `Assets`, `Packages` and `ProjectSettings` in Unity Hub. Use Unity 6000.3.30f1 LTS with URP 17.3.0. Open `Assets/Scenes/TavdaMain.unity` and press Play. Check the `[Q01] Unity …` log line. School labels follow the system language (Russian or English). StreamingAssets load on Play without Python. [Unity release](https://unity.com/releases/editor/whats-new/6000.3.30f1)

The district opens at **59 Kirova in June 2019**. The owner identified fire damage. The fire date is unknown. For the same camera in June 2024, press **Tab** → **Kirova** → **Kirova · 59 · June 2024**. To return, choose **59 Kirova · June 2019 / Fire damage** in Tab. Dates apply only to the named subjects.

| Control | Action |
|---|---|
| Tab | Select **Survey · Full district** or **Inspect properties** and choose an address and date. **Back to district views** returns to the presets. **Return to district at this position** clears the inspection in place. |
| Tab → Light study | Adjust local time (2026, UTC+05). Only lighting changes. **Restore original inspection light** resets it. |
| Right mouse drag, WASD | Look and move. In flight, Q descends and E climbs. Left Shift speeds up and left Ctrl slows down. |
| P | Walk with a capsule on clear outdoor ground. P again resumes the prior mode. Release movement keys and the right mouse button after a menu. A teleport or layer change cancels walking. |
| G | Follow terrain at 1.72 m or return to flight. From P, switch to terrain following. These camera modes pass through walls. [Grade profiles](docs/Q01/RELIEF.md) |
| K / U / J | Compare Kirova, East, or the Q03 and Q06 neighborhoods. Switching to the earlier layer clears its active replacement. |
| T / Y | Toggle original and study layers / cycle observations. |
| M | Switch to Q01 alone at the school overview and back to the district opening. |
| I / B / V | Cycle school floor sketches and exterior / toggle illustrative details / toggle vegetation. |
| F6 | Choose a [separate interior study](docs/Interiors/README.md). F opens a nearby candidate when prompted. Use right mouse and WASD inside, Home to reset, PgUp/PgDn to switch and Esc to return to the city pose. |

The 26 property inspections include three synchronized views of 63–67 Kirova. F6 offers 105 partial interior views at 62 venues. No street entrance is verified for these interiors. Each property needs [individual Blender and photographic review](.agents/skills/tavda-map/references/properties.md).

| School and yard | Classroom |
|---|---|
| ![School](docs/views/fresh_bird.webp) | ![Classroom](docs/views/fresh_inside.webp) |
| ![Entrance](docs/views/fresh_eye.webp) | ![Section](docs/views/fresh_second.webp) |

Blender rendered these views from project geometry. The [illustrative interiors](docs/Q01/INTERIOR.md) use floor areas and photos. The actual layout is unknown. Six cars and two flower beds illustrate one possibility. Unconfirmed potholes have no effect on physics.

<details>
<summary>Earlier releases · figures and instructions apply only to those versions</summary>

[Q01.17 · Five optional Unity property views](docs/District17/README.md) · [107 Kirova](docs/District17/captures/Q33.png) · [48 Lenina](docs/District17/captures/Q16.png) · [77 Lenina](docs/District17/captures/Q35.png)

[Q01.16 · Terrain lighting and two optional property views](docs/District16/README.md) · [57 Lenina](docs/District16/captures/Q18.png) · [92A Maksima Gorkogo](docs/District16/captures/Q36.png)

[Q01.15 local merge](docs/District15/README.md) · 24 connected terrain tiles · [held studies](Studies/README.md) · [district overview](docs/District15/captures/MergedDistrict.png).

[Q01.14 · Eastern block](docs/Q04/DISTRICT.md) · [Q01.13 · Satellite yard studies](docs/Q01/YARDS.md) · [Q01.12 · Kirova property review](docs/Q02/INTEGRATION.md) · [Unity before and after](docs/Q01/FIELD_REVIEW.md)

[Q01.11 · Five-cell preview](docs/Q01/DISTRICT.md) · 450,000 m² · [Q01.6 · Owner tests at 0c8ed0f](docs/Q01/REVIEW.md#editor-and-win64-player-verification--q016)

</details>

## Continue work

For Kvartal 01, use existing assets from `Assets` and `rullina/assets` within the owner’s purchased licenses and personal permissions. [Asset rules](AGENTS.md#kvartal-01-assets)

[Agent instructions](AGENTS.md) · [Workflow and build](docs/WORKFLOW.md) · [Sources](docs/SOURCES.md) · [Q01 checks](docs/Q01/SOURCES.md) · [Unavailable pages](docs/WEB_BACKLOG.md) · [Local search](docs/LOCAL_AGENT.md)

[Cell CSV](map/cells.csv) · [Events, tasks and decisions](map/atlas.json) · [Checks](map/progress.json) · [Atlas build](map/build.py) · [Unity generator](tools/Q01/generate.py)

Geodata © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). [Elevation attribution](docs/Q01/TERRAIN_ATTRIBUTION.md). Manrope font, SIL OFL 1.1. All other materials retain their respective rights.
