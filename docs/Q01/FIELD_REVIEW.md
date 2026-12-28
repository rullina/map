# Q01.10 · Unity and street review

2026-12-26 · base d67e0dc6e160cab612f5d33ccba32197382afceb · earlier comparison 5fe256f · local candidate · desktop

[Street grades and ground-follow mode](RELIEF.md) · [Northbound samples](relief.csv)

## Matched views

| Camera | Q01.9 | Q01.10 |
|---|---|---|
| Above the school link | ![Missing upper wall](captures/oldjoint.png) | ![Continuous upper wall](captures/newjoint.png) |
| Parking, details enabled | ![Inside-out bodies](captures/old9.png) | ![Closed bodies](captures/new9.png) |

The connector view uses (-1210,43,-375) → (-1217,42,-354), vertical FOV 38°, 1000 × 600. Parking uses preset 9 at (-1208,46,-287) → (-1226,36,-321), 2542 × 1230. These are Unity renders. The older Atlas gallery contains Blender renders and is not acceptance evidence for backface culling.

The prior mesh failed outward wall testing near XZ (-1214.982,-353.424). The first failing car had signed volume −6.603 m³. After correcting the generator, the Unity buffers pass both the footprint-side probes and the directed-edge and signed-volume tests across car paint, windows and underbody. Materials remain single-sided. No change to wheel winding.

## Field details

![Crossing on Rabochaya](captures/smallroad.png)

View (-1337,36.95,-364) → (-1342,36.5,-348), FOV 55°. WEB-12 supports a west-side guardrail, crossing opening, high-visibility sign, beacon, upper panel, white center marking and alternating crosswalk colors. OSM node 1450316728 anchors this draft. Rail lengths, offsets, icon, stripe spacing and post height are estimates. The beacon is static. July 2026 details may differ from the September 2024 target. No new surveyed heights. No pothole depth or speed hump inferred.

![Entrance lettering](captures/smallsign.png)

Sign view (-1228.13,38.49,-329.11) → (-1227.30,37.97,-331.01), FOV 36°. Both lines read correctly in Game. [Overview](captures/smallnew0.png) · [Street level](captures/smallnew1.png) · [Additional view](captures/smallnew3.png) · [Floor study](captures/smallnew4.png) · [Field](captures/smallnew10.png). Full preset series in the delivery ZIP.

## Checks and limits

- Unity 6000.3.30f1, URP 17.3.0, TavdaMain in a separate working copy. The baseline had 108,577 triangles. Two new Play sessions each passed 1/2 and 2/2 with 109,408 triangles and 2,430 matched collider heights per pass. Twelve modules. Visited 14 camera presets and switched school variants, vegetation and illustrative details programmatically. No physical shortcut test implied.
- Fresh StandaloneWindows64 build succeeded in 23.9 s with zero warnings and errors. The Player initialized D3D12 on RTX 3060 and logged the Q01 startup line. This does not establish frame parity, physical input or performance. Unity pipeline was local tooling only.
- Temporary CharacterController, 1.80 m tall, radius 0.32 m, step 0.25 m, slope 45°, skin 0.03 m. From XZ (-1346.84,-351.68) to (-1331.10,-346.72) and back across the rail opening. Start each direction on q01_ground, use 330 equal horizontal increments with 0.04 m downward per increment. Zero ungrounded steps and zero reported endpoint XZ error both ways. Controller removed. No neighboring cell traversal.
- [Offline geometry](validation.txt) · [Terrain](terrain_check.txt) · [Public observations](observations-2026-12-26.json). Height residuals describe internal consistency only. Neither DEM resolution nor imagery establishes centimeter-scale relief.
- Still open for acceptance: current Player visuals and physical inputs, full route replay, Profiler series, field measurements, independent control, all nine sector surveys and detailed neighbors. Keep the checklist at 5/10.
