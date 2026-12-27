# Q01.18 · A dated street and a movable Sun

The district opens on [59 Kirova in June 2019](captures/front.png). Check the [upper wall](captures/damage.png), [original camera](captures/Opening.png) and [same pose in June 2024](captures/Later.png). The owner identifies fire damage. Images show exposed rafters, missing wall sections and surviving window frames. Charring is interpreted. The incident date, rear construction and garden use remain open. [Evidence](K59/evidence.md) · [Placement](K59/placement.json) · [Checks](K59/checks.json)

Use Tab for the dated view or the six other property inspections. [57 Kirova](captures/court.png) is the sixth and uses June 2024. Compare the [previous yard](captures/OldCourt.png) and [frontage](captures/stationC.png). Each version switches both visibility and collision.

## Sun study

In Tab choose 21 June, 20 September or 21 December 2026 and scrub local time UTC+05. [Summer](captures/Summer.png), [autumn](captures/Autumn.png) and [winter](captures/Winter.png) change light only. Dated structures stay fixed. Sky colors and brightness are artistic. The [solar calculation](../../Assets/Scripts/Tavda/TavdaSolarPosition.cs) uses east, up and south at 58.043420° N, 65.274283° E. Azimuth runs clockwise from true north. [Independent checks](../../tools/District16/Solar/README.md) cover 24 reference cases without atmospheric refraction.

## Reproduction

Run python tools/District16/fire59.py to validate the bake. Supply the K59 folder to rebuild from [source hashes](fire-sources.json). Also run tools/District16/check_parcels.py. [Replay script](../../tools/District16/Fire59.cs.txt) · [Receipt](captures/fire59.txt)

Unity 6000.3.30f1, URP 17.3, two workers. The 2019 asset has 120,381 visual triangles, 29 materials and one 1,224-triangle collider. All 24 cells loaded. Switching dates, inspecting 57, toggling the street and restoring the original light passed. Six light samples matched direction and direct intensity conditions. Opening and restored PNGs matched byte for byte. Zero console errors or warnings. Editor closed. Traversal, Player performance and owner acceptance remain open.

[Field Atlas](FieldAtlas.md) · [Environment](Environment.md) · [Terrain attribution](TERRAIN_ATTRIBUTION.md). Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL 1.0. Astra High for visual decisions and Sol Medium for repeatable checks.
