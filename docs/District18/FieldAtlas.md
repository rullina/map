# Field Atlas · desktop guide

Open the extracted Field Atlas folder’s **index.html** in desktop Chrome or Edge. Keep all neighboring files and subfolders. The viewer runs offline without a server. External report links require internet access. Check the footer for **Q01.19**. [District 18 readers](#district-18-archive) have an earlier set of inspections.

## Find an address

1. Press **Ctrl+K** and search for a street, square ID or experiment. For a list of verified model links, choose **Progress → Unity studies → Inspect 3D**.
2. Compare the evidence date and source ID with the [District 19 address list](../District19/README.md). The **26 optional inspections** include separate views of 63, 65 and 67 Kirova. The historical June 2019 replacement at 59 Kirova counts separately. Its fire date remains unknown. Both yard comparison images at 57 Kirova show June 2024.
3. In **Models**, use **Street**, **Orbit view**, **Above** and **Wireframe**. The studio renders 29 game meshes under browser lighting. They cover 27 properties, the motorcycle with sidecar and the school gate tree. The original nine models have four extra camera poses each. Hide leaves to inspect foliage geometry. Use images labeled **Unity** to judge the game renderer. **Earlier draft** preserves older evidence.

**Progress** groups [41 records from 36 handoffs](../../tools/District19/Ledger/README.md) into 27 Unity studies, zero drafts and 14 holds. The roadside tree mask beside 57 Kirova remains on hold. A source match establishes which mesh the viewer displays. Only the owner can approve resemblance.

## Explore the district

- **District** shows the joined walking mesh and 974 simplified building footprints across 24 squares. Heights, forms and vegetation include estimates. Drag to orbit, right-drag to pan and scroll to zoom. Select **Squares** for every ID. Open a square for its evidence or the school card for illustrative floors.
- **Fly** starts a timed five-beacon survey. Steer with WASD or arrows, boost with Shift and land with Esc. Follow the gold arrow back to School No. 1. The separate eight-stop field route awards stamps for observations.
- **Mind map** connects the school, streets, terrain, vehicles, homes and environment work. Select a branch to expand it. Select the center or **All branches** to return.
- **Experiments** shows sun angles, shadows and reports. The time slider changes light independently of evidence dates. Captures use fixed lighting samples. See the [environment decisions](Environment.md).
- Try **Snow** or **Mud** at 57 Kirova and **Autumn** on the gate tree. **Original** restores the dated appearance. These illustrations leave Unity materials, terrain and collision unchanged. E04 opens the tracks experiment and E10 opens a synthetic ice dam test. Q01, Q02 and Q06 link to street profiles.
- **Export field notes** before moving the folder or changing browser profiles. The JSON contains notes, visited square IDs and stamps. Saving stays local. It grants no approval, changes no game asset and sends no message.

## Desktop checks

The 27 December 2026 desktop Chrome run used the [offline build and tests](../../map/FieldAtlas/README.md). The packer collected 112 unique images and ten reports. The browser decoded 104 distinct card images.

| Check | Observed result |
|---|---|
| Atlas with `--all` | All 29 meshes rendered with matching triangle counts. The test found 24 square pins, checked reports, lighting, notes and export, and collected eight stamps. Zero page or console errors and zero HTTP(S) requests. |
| Flight | Progress filters showed 27, 0 and 14 rows with keyboard focus preserved. Steering, landing, five beacons, restart, graph and research navigation passed. |
| Wave | Street profiles, tracks page, pool, camera poses and sun chart passed. Snow, mud and autumn previews restored the original appearance exactly in the tested views. |

These checks cover the browser. Unity rendering, collision, real-world accuracy and owner review require separate evidence.

## District 18 archive

The earlier Q01.18 release recorded 41 entries from 36 handoffs. One historical replacement and six optional inspections matched Unity. Twenty drafts awaited review and 14 entries remained on hold. In that edition **Drafts** opened 53, 61, 63, 65 and 67 Kirova. Q01.19 now lists those addresses under **Unity studies**.

[District 18 overview](captures/Atlas-District.png) · [Mind map](captures/Atlas-Mind-map.png) · [Flight](captures/Atlas-Flight.png) · [59 Kirova](captures/Atlas-Kirova.png) · [Release notes](README.md)
