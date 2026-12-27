# Tavda 1:1 · Atlas and School No. 1

[Q01.18 · June 2019 street, sun clock and Field Atlas](docs/District18/README.md) · [3D field guide](docs/District18/FieldAtlas.md) · [Environment decisions](docs/District18/Environment.md)

[Q01.17 · Five optional Unity property views](docs/District17/README.md) · [107 Kirova](docs/District17/captures/Q33.png) · [48 Lenina](docs/District17/captures/Q16.png) · [77 Lenina](docs/District17/captures/Q35.png)

[Q01.16 · Terrain lighting and two optional property views](docs/District16/README.md) · [57 Lenina](docs/District16/captures/Q18.png) · [92A Maksima Gorkogo](docs/District16/captures/Q36.png)

[Q01.15 local merge](docs/District15/README.md) · 24 connected terrain tiles · 207 Unity views · [held studies](Studies/README.md) · [district overview](docs/District15/captures/MergedDistrict.png). The older downloads and figures below refer to previous versions.

**[Q01.14 · Eastern block](docs/Q04/DISTRICT.md)** · **[Q01.13 · Satellite yard studies](docs/Q01/YARDS.md)** · **[Q01.12 · Kirova property review](docs/Q02/INTEGRATION.md)** · [Unity before and after](docs/Q01/FIELD_REVIEW.md) · School No. 1 and surroundings · 450,000 m² · **Unity 6000.3.30f1 LTS** · URP 17.3.0

**[Live work map and parallel cells](docs/LIVE.md)** · **[Progress on desktop](index.html#progress)** · **[Continue on PC with one prompt](docs/NEXT.md)** · [Plan and journal](docs/ATLAS.md) · [Design](docs/IDEAS.md) · [Before and after](docs/Q01/REVIEW.md) · [Download project](https://github.com/rullina/map/archive/refs/heads/main.zip)

Tavda Atlas tracks geometry and terrain checks. Use `rullina/kvartal01` for game implementation and design, and `rullina/assets` for material selection and test rigs. Both links appear in the offline Atlas **Sources** menu (called “Источники” in the Russian view). [Game Atlas and Design](https://github.com/rullina/kvartal01/blob/main/docs/map/UPDATE.md) · [Assets](https://github.com/rullina/assets/blob/main/README.md)

Start opposite the two candidate 57 sites and 59 on Kirova. **K** compares the 2018–19 studies and the previous street without moving the camera. Use **Tab** for individual frontages. The exposed frame at 59 reflects a dated construction view.

For the joined area, press **Tab** and choose **District · Overview**. The road network is a preview. Each building needs [individual Blender and photographic review](.agents/skills/tavda-map/references/properties.md).

For school grades select **Narodnaya · Downhill** or **Rabochaya · Uphill**. Press **G** to toggle between free flight and 1.72 m above the terrain. [Grade profiles](docs/Q01/RELIEF.md)

Use [Task Handoff](.agents/skills/task-handoff/SKILL.md) to resume one task in another chat.

![Tavda Atlas map and checks](docs/views/atlas.png)

<a name="открыть-атлас"></a>
## Open Atlas

Download and extract the ZIP on a PC. Open **index.html** in a desktop browser. That file alone runs the map. GitHub displays its HTML source. The map, search, terrain and views work without external tiles. External links require a network connection.

- Atlas uses English unless the browser language is Russian. **EN** or **RU** opens the other language in a new tab. Download unsaved edits before switching. To select English directly, open `index.html?lang=en#progress`. Both languages use the same v1 backup format.
- Search for Q02, Pushkina 29 or Пушкина 29, select a cell or use the arrow keys. The 1,156 cells are for planning. Unity previews Q01, Q02, Q03, Q04 and Q06. M isolates Q01. Its neighbors are Q06 north, Q04 east, Q02 south and Q08 west.
- Click the school image for nine views. Select a point in Terrain to see its north–south profile. Q01 has 7.77 m of modeled relief. The cell record lists sectors and road exits.
- Expand a checklist row for details. Q01 has passed 5 of 10 checks. The owner verified the Win64 Player build and PhysX routes at `0c8ed0f`. Gameplay view checks continue. [Unity results](docs/Q01/REVIEW.md#editor-and-win64-player-verification--q016)
- Bookmark a cell to add it to the plan. Design stores ideas, wishes, constraints and references. The journal combines published events with the last 200 local actions. Sources lists links for a local browser.
- If saved progress changes after loading or last saving in this tab, autosave keeps new edits only in the open tab. Download this tab’s progress before reloading. Tabs do not merge automatically.
- **Progress** opens the Q01 report. Use `index.html#progress` for direct access. Filter tasks, expand checks and browse the nine Blender views. The report shows published evidence separately from local checklist totals.
- **Sector details** opens nine 100 m sectors in any selected cell. For Q01, select a building, tree or shrub on the plan. Click empty space for a new observation. Save the photo URL, date if known, viewpoint and finding. Only **Matched to photo** counts as a local match. [Survey method](docs/Q01/SURVEY.md)
- **File** exports and loads JSON backups. Before replacement, review changes to checks, notes, queue, ideas and decisions. Download current progress to keep a copy. Import stops if stored progress changed since this tab loaded or last saved. Download this tab’s edits if needed, reload and retry. File read and storage write failures also preserve current progress. Export before moving the file or changing browsers or versions. The AI button downloads the selected cell with notes, decisions and tasks. Review it before sharing. Local edits reach GitHub only after review and commit.
- **Add missing** imports only new cell, survey, queue, decision and idea records. Existing records, even empty ones, remain unchanged. New cells go to the end of the queue. Current history and version stay intact. A decision for a matching idea ID with different content does not transfer.

## Open the model

Install Unity 6000.3.30f1 LTS in Unity Hub. Choose Add and select the folder containing `Assets`. Open `Assets/Scenes/TavdaMain.unity` and press Play. Check the running editor or Player version in the `[Q01] Unity …` log line. The camera menu uses Russian on Russian systems and English elsewhere. Data loads from StreamingAssets. The first launch requires no Python generation. [Unity release](https://unity.com/releases/editor/whats-new/6000.3.30f1)

| Key | Action |
|---|---|
| Tab | 24 Kirova views, district overview, eight routes and 14 school views |
| K | Compare the two Kirova layers from the same pose |
| M | Switch between district and school only |
| Right mouse button, WASD, Q/E | Rotate and fly. Shift speeds up and Ctrl slows down |
| I | Cycle through ground floor, upper floor and exterior |
| B / V | Toggle speculative details / vegetation |

| School and yard | Classroom |
|---|---|
| ![School](docs/views/fresh_bird.webp) | ![Classroom](docs/views/fresh_inside.webp) |
| ![Entrance](docs/views/fresh_eye.webp) | ![Section](docs/views/fresh_second.webp) |

Blender rendered these views from project geometry. The [illustrative interiors](docs/Q01/INTERIOR.md) use floor areas and photos. The actual layout is unknown. Six cars and two flower beds illustrate one possibility. Unconfirmed potholes have no effect on physics.

## Continue work

For Kvartal 01, use existing assets from `Assets` and `rullina/assets` within the owner’s purchased licenses and personal permissions. [Asset rules](AGENTS.md#kvartal-01-assets)

[Agent instructions](AGENTS.md) · [Workflow and build](docs/WORKFLOW.md) · [Sources](docs/SOURCES.md) · [Q01 checks](docs/Q01/SOURCES.md) · [Unavailable pages](docs/WEB_BACKLOG.md) · [Local search](docs/LOCAL_AGENT.md)

[Cell CSV](map/cells.csv) · [Events, tasks and decisions](map/atlas.json) · [Checks](map/progress.json) · [Atlas build](map/build.py) · [Unity generator](tools/Q01/generate.py)

Geodata © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). [Elevation attribution](docs/Q01/TERRAIN_ATTRIBUTION.md). Manrope font, SIL OFL 1.1. All other materials retain their respective rights.
