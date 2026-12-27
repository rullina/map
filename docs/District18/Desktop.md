# Tavda district 18 desktop review

27 December 2026 · Unity 6000.3.30f1 · Windows x64 · merge 9b64ed4 plus the desktop fixes

## Reproduce

Use a clean desktop copy and a separate log folder per run. Open Assets/Scenes/TavdaMain.unity in Play Mode. Run `Tavda3D.TavdaDesktopReview.Begin()`, wait for Review/result.txt to contain PASS and run `Tavda3D.TavdaDistrictCheck.Run()`. Stop Play Mode after the district result. The editor copy used Unity Pipeline for automation. The standalone build used the repository package manifest.

Build StandaloneWindows64. Run this in the extracted Win64 directory in a normal, visible desktop window. Keep it unobstructed and avoid input while the checks move the camera.

```powershell
.\Tavda.exe -verifyTavda -screen-fullscreen 0 -screen-width 1600 -screen-height 900 -job-worker-count 2 -force-d3d11 -logFile "$PWD/player.log"
```

Expect exit 0, Review/result.txt containing PASS, ten camera images and Screen.png with the HUD. Ordinary startup skips the review. Tab opens views and F6 opens the separate interiors prototype.

## Results

| Check | Evidence |
| --- | --- |
| Editor | Two workers. 0 console errors, 0 console warnings. Auto tick restored, editor exit verified. The raw D3D12 log reported one 25,151,616-byte upload above the 16 MiB buffer size. No corresponding failure in the console, route checks or captures. |
| Q01 | Two rebuilds, each with 112,406 triangles and 3,688 matched collider heights. |
| District | 24 cells, 208 views, 6,218 mesh renderers including hidden variants. 328 traversal legs over 78,720 steps. Worst XZ miss 0.0001 m, zero failures. |
| Win64 | Build succeeded. RTX 3060, Direct3D 11, 1600 × 900 window. Player returned PASS and exited 0. |
| Both runtimes | Six parcel inspections, June 2019 and June 2024 at 59 Kirova, one active historical collider with 1,224 triangles, six daylight samples, label counts, downhill ground following, 105 interior visits and resets, return to original pose. |
| Frame checks | Ten matched camera views. Largest per-channel mean absolute difference below 0.88 on a 0–255 scale. Each run restored the opening image byte for byte. Screen.png is the Windows framebuffer. The other images are camera renders. |
| Offline | 38 borders, 164 shared exits, 5,847 welded vertices, zero internal open edges. 3,524 unique Unity GUIDs. 28 browser import tests, 3 live data tests, 11 border tests, 5 terrain tests and 12 attribution tests passed. |

[Player opening](captures/Desktop/Screen.png) · [Later study](captures/Desktop/Later.png) · [Rear school](captures/Desktop/RearSchool.png) · [Parking](captures/Desktop/SchoolCars.png) · [Gate](captures/Desktop/Gate.png) · [Overview](captures/Desktop/District.png)

## Limits

The gate reads correctly, the upper rear wall is opaque, and the six school cars have closed bodies. Trees and cars still use simplified geometry. Survey coverage varies across cells. Street dates are reconstructions. Interiors remain separate studies. Physical input, full porch-to-street walking, individual foliage, unfinished fence contacts, performance budgets and owner acceptance remain open. The winter view checks light only. See [regression history](../REGRESSIONS.md) and [handoffs](Closeout.md).

Automation references used for this run include Unity CLI build-run-test.md and Unity Pipeline connectivity.md, commands/editor-lifecycle-and-observability.md, commands/scripts.md, commands/runtime.md, commands/capture.md and commands/wait.md.
