# District 19 desktop review

27 December 2026 · Unity 6000.3.30f1 · URP 17.3.0 · D3D11 · Windows x64 · based on 308c627

## Results

| Check | Evidence |
| --- | --- |
| Editor | The first Play Mode run loaded 24 cells, 227 site IDs and 208 camera presets. It saved 35 camera renders at 1600 × 900. The Editor game view itself was 640 × 480. |
| School | Two rebuilds each matched 3,688 collider heights and 112,406 triangles. The [separate probe](S01/review.md) passed twice. Each trip covered 293.08 m in 7,338 advances with eight face hits and four blocked approaches. The probe started and ended outside. |
| District | 6,220 renderers including hidden variants, 328 traversal legs, 78,720 steps, worst XZ miss 0.0001 m and zero failures. |
| Walk | 492 supported footprints across 164 exits. The walking controller crossed Q01 to Q06 in both directions. Two step durations produced six school contacts each. Two approaches to the southern boundary allowed retreat. Unsafe starts, object cleanup and camera restoration passed. |
| Inspection | 26 separate property views, both dates at 59 Kirova, six solar samples, 105 room visits and returns. The first reset restored pose but changed pane shading and roof pixels. Highest channel mean absolute difference between the first and restored renders was 0.344 on a 0–255 scale. |
| Offline | 26 source packs restored from 142 inputs. Two consecutive bakes matched the original detail hashes. Seven [Q04 checks](Q04/review.md) passed. The Field Atlas opened 29 models in desktop Chromium. |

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
