# Continue on the owner’s PC

## Manual desktop walkthrough · [issue #46](https://github.com/rullina/map/issues/46)

Use the District 19 Windows build, the [review sheet](District19/Walkthrough.html) and [camera controls](../README.md#open-the-model). Keep the matching sheet with each export. [District 18 evidence](District18/Desktop.md) describes the previous release.

```text
Use Astra High. Follow AGENTS.md and the manual walkthrough in docs/NEXT.md.
Review issue #46 locally with the District 19 Windows x64 Player, keyboard and mouse.
Record revision, resolution and route. Separate movement defects from visual issues.
Rank findings, list untested areas and ask the owner to set the next map priority.
No map edits, claims or publishing. Keep Kvartal gameplay and destruction trials separate.
```

1. Launch `Tavda.exe` without `-verifyTavda`. Compare June 2019 and June 2024 at 59 Kirova from the same pose. Inspect 57 separately. Return to the opening and check the original light.
2. Open **Routes** → **Kirova · Q01 to Q02**. Cross and return. G follows terrain and can pass through walls. On clear ground, press P and test contacts along both approaches. Record blocked starts separately. Compare 63, 65 and 67 Kirova together, then 69 separately. Check all five Pushkina inspections and both sides of 6 Proletarskaya.
3. Inspect the school approach and entrance at **Pushkina · Gate**, a parked vehicle at **Survey · School parking**, and trees at **Survey · School trees · July 2020**. Check scale, collision, visibility and transitions. Use F6 for a [provisional interior](Interiors/HANDOFF.md), Home to reset and Esc to check the return pose. I cycles separate school sketches. No doorway connection is verified.
4. For each finding give the cell, address or ID, preset or XYZ and direction, date, layers, steps, expected and observed result, and a reproducible view.

## Street detail still to verify

See [35 marked Windows views](District19/visual-review.csv) and the [ranked checks](District19/Desktop.md#what-to-inspect). The southern cut at [107 Kirova](District19/Edge/review.md) is visible from the inspection camera. Check the Q32 border profile before an extension. The district still has 24 loaded cells.

At the school, compare the [entrance](District19/captures/Gate.png), [parking](District19/captures/SchoolCars.png) and [rear facade](District19/captures/RearSchool.png) with dated photographs from matching angles. The lettering, cars, wall finishes and faceted tree crowns remain simplified. Check the road shoulder at 65 Kirova in motion. Keep unseen yard details provisional.

## Completion criteria

Deliver a local route summary with ranked findings, untested areas and the owner’s decision or pending status. Only the owner can accept the appearance. Follow [assignment rules](../AGENTS.md#assigned-work) even before a claim. If blocked, report it, await reassignment and continue independent work.

## Separate technical replay for the integrator

Use a clean isolated copy of the assigned revision. Use Unity 6000.3.30f1 and URP 17.3.0. Record the SHA, actual versions and resolution. Never migrate the main project. If blocked, record the exact reason. Follow the [desktop procedure](District19/Desktop.md) with fresh logs.

- Start Play in `Assets/Scenes/TavdaMain.unity`. Run `Tavda3D.TavdaDesktopReview.Begin()` before moving. Wait for a fresh `Review/result.txt` with `PASS`, then run `Tavda3D.TavdaDistrictCheck.Run()` in Play. Require both Q01 rebuilds, 12 modules, both loading modes, valid shaders and zero traversal failures. Stop Play after the result.
- Run the documented Win64 verification in a visible, unobstructed window without input. Require exit 0, PASS, 35 camera renders and the separate HUD framebuffer `Screen.png`. Compare matched Editor and Player views for orientation, gate lettering, rear wall and wheel contact. Check that each restored opening matches its original byte for byte.
- **District 19 reference, 27 December 2026, cfc1ff6** · Offline checks covered 38 internal borders and 164 shared exits. The Editor covered 24 cells, 208 views and 328 legs over 78,720 steps. Both runtimes passed 26 property inspections, six light samples and 105 interior visits and resets. Earlier five-cell and 207-view reports cover older revisions.
- After additions, compare the assigned [district](../Assets/StreamingAssets/quarters/district.json) and [property](../Assets/StreamingAssets/Details/parcels.json) manifests with the runtime menus and test expectations. Identify each property by ID and date. Check direct switches, paired geometry and collision, an unchanged neighbor and restoration. Report new counts separately.
- For T-01, T-06 and T-08 keep full porch-to-street PhysX traversal, outer links, fence contacts and performance budgets open until measured. Record controller dimensions, step, slope and contact gaps. Profile first use and warmed B/V comparisons at fixed pose, light and resolution. Record hardware, CPU/GPU times, memory, triangles and draw calls where available.

Send anonymized evidence and gaps to the integrator. Follow the [workflow](WORKFLOW.md) for authorized changes and [delivery rules](AGENT_TASKS.md#delivery) only at final review. Recommend Astra High for cross-cell integration.
