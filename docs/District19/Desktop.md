# District 19 desktop review

27 December 2026 · Unity 6000.3.30f1 · URP 17.3.0 · D3D11 · Windows x64 · tested source [cfc1ff6](https://github.com/rullina/map/commit/cfc1ff6134651994b936bf293660eea7fd669582)

## Results

| Check | Evidence |
| --- | --- |
| Editor | The isolated Play Mode test loaded 24 cells, 227 site IDs and 208 camera presets. It saved 35 camera renders at 1600 × 900. The Editor game view itself was 640 × 480. |
| School | Two rebuilds each matched 3,688 collider heights and 112,406 triangles. The [separate probe](S01/review.md) passed twice. Each trip covered 293.08 m in 7,338 advances with eight face hits and four blocked approaches. The probe started and ended outside. |
| District | 6,220 renderers including hidden variants, 328 traversal legs, 78,720 steps, worst XZ miss 0.0001 m and zero failures. |
| Walk | 492 supported footprints across 164 exits. The walking controller crossed Q01 to Q06 in both directions. Two step durations produced six school contacts each. Two approaches to the southern boundary allowed retreat. Unsafe starts, object cleanup and camera restoration passed. |
| Inspection | 26 optional property inspections, the June 2019 and June 2024 street, six solar samples and 105 room visits and returns. The [22 Lenina](Q20/review.md) test hit four low braces, then checked their removal when leaving the study. |
| Windows | Visible 1600 × 900 Player, two job workers, default contact shadows, PASS and exit 0. It saved the [HUD](captures/Screen.png) and 35 camera renders. Both processes closed. |
| Comparison | Each runtime restored its [opening](captures/Opening.png) byte for byte. 24 of 35 renders matched byte for byte across runtimes. The largest mean absolute difference in any color channel was 0.0010 of 255 in K61-274846215.png. [Per-view hashes and RGB errors](frames.json). |
| Offline | 26 source packs restored from 142 inputs. Two consecutive bakes matched the integrated property buffers. Seven [Q04 checks](Q04/review.md) passed. The Field Atlas opened 29 models in desktop Chromium. |

The two Player runs used the same executable. The second also supplied the performance flag. Both exited 0, produced identical sets of 35 camera renders and wrote no performance sample. The scripts leave the normal launch path independent.

## What to inspect

Open Review.html in the Windows archive. **Show detail** marks one location in the current frame. [The 35 review notes](visual-review.csv) use approximate pixel coordinates from the upper left of each 1600 × 900 Player PNG in [the manifest](frames.json). A note describes the render and a check to make next. It does not confirm a physical feature.

1. At [107 Kirova](Edge/review.md) the southern verge ends in open sky. The camera is only 1.681 m inside coverage. Q32 is the proposed next tile. Preserve the measured border and inspect Q13 at the west corner.
2. At 31 Pushkina and 53 Kirova the trees above the roofs have solid facets. Match branch gaps to dated photos before replacing the models. Revisit from the street and the school.
3. At 67 Lenina the balcony glass reads as nearly black across several floors. Compare two viewing angles, then rerun the lighting reset before changing the material.

Compare [June 2019](captures/Opening.png) and [June 2024](captures/Later.png) at 59 Kirova. Both images use the same camera. [57 Kirova](captures/House57.png) has its own hedge study. The [22 Lenina street view](captures/Q20-129176850.png) cannot establish rear-entry clearance.

Check the [school gate lettering](captures/Gate.png), [upper rear wall](captures/RearSchool.png), [parked cars](captures/SchoolCars.png) and [district perimeter](captures/District.png). The gate uses the close-up pose in the capture script.

An early cold Editor capture changed the pane and roof pixels after a reset. A warm repeat concealed the problem. After synchronous compilation alone, 7,901 pane pixels still changed. The facade shader now selects sky reflection per material in a single program. The scripted test fails on any byte difference between the first and restored PNGs.

## Reproduce

Use an isolated copy matching the tested revision. Keep each run's logs in its own folder. Preserve the repository package manifest for the Windows build. In the Editor test copy add the [school probe](../../tools/District19/School/TavdaSchoolProbe.cs) under Assets/Scripts/Tavda/Editor. Open Assets/Scenes/TavdaMain.unity and enter Play Mode. Use two job workers. Wait for the view to load.

1. Run `Tavda3D.TavdaDesktopReview.Begin()`. Wait for Review/result.txt beside the log and require PASS. Check the first and restored frames plus the distinct later view. A matching pose alone cannot verify lighting.
2. Run `Tavda3D.TavdaSchoolProbe.Run()` twice, then `Tavda3D.TavdaDistrictCheck.Run()`. Keep the complete log. Check both district and school loading. Stop Play Mode, restore auto-tick and quit the test Editor.
3. Build StandaloneWindows64 from the repository. Run from its extracted directory in a visible, unobstructed window. Use a separate fresh log directory for [frame sampling](U02/review.md).

```powershell
.\Tavda.exe -verifyTavda -screen-fullscreen 0 -screen-width 1600 -screen-height 900 -job-worker-count 2 -force-d3d11 -logFile "$PWD/player.log"
```

Require exit 0 and Review/result.txt containing PASS. Screen.png shows the Player framebuffer including the HUD. Compare the 35 remaining PNGs to the corresponding Editor renders. A scripted run does not verify human controls, photorealism or owner acceptance. The [manual walkthrough](../NEXT.md) remains open. [Earlier release](../District18/Desktop.md).

The test copy used Unity Pipeline 1.2.0. Local references included Unity CLI build-run-test.md and integration-advanced.md plus Pipeline connectivity.md, commands/editor-lifecycle-and-observability.md, commands/scripts.md, commands/runtime.md, commands/capture.md and commands/wait.md.
