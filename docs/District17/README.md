# Q01.17 · Three additional exterior studies

Open TavdaMain in district mode, press **Tab** and select **Inspect** for one address. **Return to district at this position** removes the model and its collision. These manual selections isolate dated work for comparison. They do not populate the whole district. [Two earlier addresses and terrain](../District16/README.md).

| Property | Unity views | Evidence and limits |
| --- | --- | --- |
| 48 Lenina · Q16 | [Shop](captures/Q16.png) · [court](captures/Q16Rear.png) · [plan](captures/Q16Top.png) | [Survey](Q16/evidence.md) · [checks](Q16/checks.json). Retain 46 Lenina. Ground and structure observations differ in date. The retail photos are undated. Shared court, gate position, rear finish and cultivation remain open. |
| 107 Kirova · Q33 | [Front](captures/Q33.png) · [rear](captures/Q33Rear.png) · [plan](captures/Q33Top.png) | [July 2026 references](Q33/evidence.md) · [inventory](Q33/inventory.json). Eight rear approaches and fourteen crown groups. Stem locations, parked vehicles and the rear still need confirmation. The southern district boundary is visible to the left. |
| 77 Lenina · Q35 | [Front](captures/Q35.png) · [rear](captures/Q35Rear.png) · [plan](captures/Q35Top.png) | [June 2019 references](Q35/evidence.md) · [inventory](Q35/inventory.json). Pollarded trunks and shrubs, frontage and approaches. Review the partial screen before extending the neighboring fence. East and rear garden coverage remains incomplete. |

The three additions contain 327,719 visible triangles and 3,234 collision triangles. Single origins, separate collision meshes, no terrain edits. The Q16 collision GLB has no material. Its importer now builds one index range for physics. Visible geometry still requires materials. Only the pinned Q33 and Q35 alpha masks use the new leaf settings. No blanket two-sided materials.

## Verification on 26 December 2026

- [Pinned inputs](../District16/sources.json) · [Unity cameras and roof probes](capture.txt) · [replay](../../tools/District16/Lighting.cs.txt) · [offline measurements](measurements.json). Rebuild via `python tools/District16/parcels.py PATH_TO_MODEL16`, then run `python tools/District16/check_parcels.py` with NumPy and Shapely 2.
- All five cameras stand 1.72 m above the walk surface. All five projected collision meshes clear the mapped asphalt, gravel, unpaved roads and sidewalks. The smallest measured gap to asphalt is 0.000892 m at X −601.12209, Z −679.08414 near 48 Lenina. This is digital clearance only. Verify the approach with a physical controller. The previous 46 Lenina geometry remains 10.502 m from the new projected collision mesh.
- Unity 6000.3.30f1, URP 17.3.0, Pipeline 1.2.0. Each roof probe hit. Switching left one selected property active. Reset disabled its rendering and collision. All 36 captures including warmups matched byte for byte between runs. Console reported zero errors and warnings. The editor closed with exit 0.
- The native Direct3D 12 log reported the existing 25,151,616-byte upload above 16 MiB plus a 128 MiB scratch threshold during the rapid replay. Test frame times in a Player before judging performance. No new Player, physical traversal or owner approval. The next integration pass needs Astra High for existing proxy removal, the exposed southern boundary and pending street and garden evidence.

Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). Retain terrain notices for [Q16](Q16/TERRAIN_ATTRIBUTION.md), [Q33](Q33/TERRAIN_ATTRIBUTION.md) and [Q35](Q35/TERRAIN_ATTRIBUTION.md). External photographs are viewing references. Check rights before distribution.
