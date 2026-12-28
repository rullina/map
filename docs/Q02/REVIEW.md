# Kirova · Q02 · desktop draft

26 December 2026 · base d67e0dc6e160cab612f5d33ccba32197382afceb · local only. [Evidence](SOURCES.md) · [Controls](controls.csv) · [Ownership](ownership.csv) · [Slopes](slopes.csv) · [Continuations](continuations.csv) · [Regression handoff](HANDOFF.md).

**Partial street. Withhold district acceptance.** The full private view follows two blocks from Rabochaya via Narodnaya to Zavodskaya. The Q02 cache clips to X [−1369,−1069), Z [−206,94), with the three short Kirova east links and the separately assigned Uritskogo extension. No third block or town hall. Ground spans the tile to support edge tests. Open areas outside the street are unmodeled. No sector qualifies as complete.

## Use the ZIP

Extract the entire archive. Start Win64/Kirova.exe for the two blocks or open Review.html. Tab cycles 12 views. Hold right mouse to look. WASD moves, Shift speeds up. R switches between ground +1.65 m and free flight. Q/E lower/raise in free flight. The readout compares draft ground 50 m along the current heading. A camera follows ground through props for inspection. It is not a walking character. B toggles illustrative windows, siding, gates, fence panels, wires, markings, surface patches and curb proxies. V toggles plants, F street furniture and G house shells. H hides the panel. Esc quits. The optional command-line flag `-tile` shows Q02 alone, including the seam links. Views 1 and 10 then move inside the tile and cannot show the Rabochaya signal.

Editor and Player captures use an offscreen URP camera, 1600 × 900, north at top of view 11. In each poses.csv, bearing rotates clockwise from north, pitch positive down, vertical FOV in degrees. Street views 1/2 and 4/5 show both directions. 3/9/10 show junctions, 6/7 facades, 8 footway, 11 overhead, 12 grade. Compare project geometry, never infer actual widths from these views.

## Geometry and terrain

- X east, Z south, Y up. H = 44 + Y in meters. Q01M v1 origin (−1219,35,−156) added once to every module and walk mesh. Preserve axis conventions on import. Unity uses stored winding. The repo OBJ exporter mirrors X and reverses winding.
- OSM lengths north 158.912 + 161.401 = 320.313 m and south 160.074 + 159.016 = 319.090 m. Axes 34–37 m apart at nodes. Each direction has independently clipped geometry. Median land is part of the same surface. Four map tree rows inform illustrative spacing. The placement, height and species of each tree are estimates. Shoulder estimate 0.65 m. The warm road material at untagged cross streets is provisional. No assumption that both flanks have a paved sidewalk.
- 18 owned outlines, 24 in private context. Roof form, height, siding, trim, flues and fenestration are inferred. No interiors, door routing or official numbering. Facade decoration and soft access patches are switchable. Gates follow approximate OSM fences with illustrative spacing. Their gaps carry no routing permission. No inferred cut into a slope.
- Native z12 Terrarium points at source col 104 row 163 coincide with the northwest sample in tools/Q01/grid.json. 361/361 U16 codes matched the Q01 PNG using floor((H−44) × 65535/70). Frozen native.json spans columns 103–121 and rows 175–195 inclusive. No shift, smoothing or new grid. Use Y = U16 × 70/65535 and diagonal u+v=1. Ground rendering clips materials to each original triangle. Only the welded triangle surface collides underfoot. No second road collider. House shells, trunks and street hardware have separate colliders. Decorative details are visual only.
- [Profiles](slopes.csv) follow stored way order, resetting station by section at actual DEM triangle breaks. North N2 falls from H 82.000 to 79.602 m westbound, peak −6.118%. South S2 rises from H 79.999 to 82.000 m eastbound, including +6.124% over 12.242 m at station 68.033–80.274. Copernicus there falls from Y 38.588 to 38.194 m. Source disagreement even changes the sign. Get levels before accepting a steep pitch. S1 endpoints are equal while intermediate elevations vary.
- A1/B1/C1 cover most of the road and median, verified only along the sampled strip. B2/C2 include the eastern south frontage, spur and final junction. C3 includes the 48.589 m Uritskogo continuation to Zavodskaya. A2 and A3/B3/C3 lack a systematic survey. West context belongs to other cells. [Inventory](inventory.csv) provides reference positions for modeled groups.

## Reproduce on desktop

Apply the binary patch to a clean clone of the base. Python 3.12.2, requirements from tools/Q01/requirements.txt. The following commands run from the root. Use a new output directory for review. Generation needs no network.

```powershell
python -m pip install -r tools/Q01/requirements.txt
python -B tools/Q02/street.py
python -B tools/Q02/street.py --review ../kirova-both
python -B tools/Q02/test_street.py ../kirova-both
python -B tools/Q02/edges.py
python -B tools/assemble.py Q02 --out ../kirova-obj
```

Repeat generation and compare hashes of q02_* files, docs/Q02 CSVs and private files. The versioned selections are sufficient. Optional source audit with rasterio 1.5.2 and the original hash-checked files uses `python tools/Q02/controls.py map.json cop.tif terr`. A new live OSM response will have different metadata. Do not substitute it silently. Source records use English transliteration of address suffix A. Preserve ID and source notes.

To reproduce the preview use a disposable second clone with the same base, Unity 6000.3.30f1, URP 17.3.0. Keep its original renderer, textures and scripts. Copy tools/Q02/KirovaReview.cs.txt to that clone as Assets/KirovaReview.cs. Put only the private q02_*.bytes and q02_override.json in Assets/StreamingAssets/both, and their clipped equivalents in Assets/StreamingAssets/tile. Create and save an empty scene named Assets/KirovaReview.unity, open it and press Play. Boot runs only in that scene. Build only that scene for Win64. The supplied setup.cs is a Unity Pipeline script eval snippet for the disposable clone. For automated Player captures use `Kirova.exe -survey D:/Checks/Both` then `Kirova.exe -tile -survey D:/Checks/Tile`. Each run exits after its 12 views and route tests. The shared TavdaMain scene and loader still load Q01 only.

Unity CLI 1.4.0 and Pipeline 1.2.0 used solely in the preview. References consulted included projects-templates.md, connectivity.md and the commands pages for editor lifecycle and observability, scripts, runtime, scenes, capture and build and compilation. The isolated editor closed gracefully with Play stopped and auto tick restored.
