# U02 · Win64 frame sampling

Build TavdaMain as StandaloneWindows64 with Unity 6000.3.30f1. Keep the default district, HUD and quality settings. No scene edits. Only the exact flag `-perfTavda` starts sampling. The Editor excludes the sampler. The flags `-verifyTavda`, `-checkEast` and `-checkKirova` take precedence in either order.

## Run on a visible desktop

From the integrated repository in PowerShell 7, set the executable and Python paths to the local installations. Use a fresh log directory per process. Keep the window focused, unobstructed and stationary. Avoid input, background load, screen capture and attached profilers.

```powershell
$exe = (Resolve-Path ./Win64/Tavda.exe).Path
$python = (Get-Command python).Source
$tools = 'tools/District19/U02'
$run = (New-Item -ItemType Directory -Path ("../TavdaPerf-" + [guid]::NewGuid().ToString("N"))).FullName
& $exe -perfTavda -screen-fullscreen 0 -screen-width 1600 -screen-height 900 -job-worker-count 2 -force-d3d11 -logFile "$run/player.log" | Out-Null
$code = $LASTEXITCODE
$code | Set-Content -Encoding ascii "$run/exit.txt"
if ($code -ne 0) { throw "Inspect $run/player.log" }
& $python -B "$tools/validate.py" . $run --player-exit $code --input-mode unattended | Set-Content -Encoding utf8 "$run/summary.json"
if ($LASTEXITCODE -ne 0) { throw 'Discard invalid capture' }
(Get-Content -Raw "$run/summary.json" | ConvertFrom-Json).views | Format-Table id,switchMs,steadyFps,drawCalls,gpuMsCount
```

Require exit 0, one completion marker and 32 valid views at 1600 × 900 using Direct3D 11. This covers six fixed views and the 26 inspections. Reject mixed catalogues, missing samples, pose changes and partial runs. State the source revision, hardware, driver, quality, API and pacing. Compare first selection and sibling revisits separately for 63–67 Kirova. No acceptance threshold is implied.

## What the numbers measure

- The default June 2019 opening has already rendered. The route switches to June 2024 (`Later`), revisits June 2019 (`Opening`) from the same pose, then calls `InspectParcel` once per property in the exact order of the baked catalogue. It returns to study 0 for RearSchool, SchoolCars, Gate and District. Parcel IDs and dates follow `Assets/StreamingAssets/Details/parcels.json`. An unknown date stays unknown.
- Each view has 368 consecutive Stopwatch wall intervals in milliseconds. The first begins immediately before selecting the study or loading the parcel. `switchMs` is the first of eight `firstMs` samples. The next 60 form `warmupMs`. Only the final 300 enter `steadyMs` and `steadyFps` (1000 divided by mean milliseconds). The total is 368 × (6 + property count). The first inspection of a shared edition also loads its neighbors. The parser reports count, minimum, mean, nearest-rank p50/p95/p99 and maximum per window.
- Intervals include normal rendering, waits, scheduling and sampler overhead between coroutine resumes. First use includes selection and lazy loading, where applicable. Shared resources can already be cached. These are process-local transitions. They do not establish cold launch, upload duration or GPU completion latency.
- Optional FrameTimingManager CPU and GPU observations arrive asynchronously. The sampler ignores unavailable data, nonpositive or nonfinite times and timestamps that fail to advance. It drops the first eight fresh observations during each steady window. Up to 292 observations per metric describe results received during that window. They have no exact wall-frame pairing. Missing GPU time gives an empty raw list, count 0 and a null summary. No estimate replaces it.
- Unity allocated and reserved bytes and the latest draw calls, batches and triangles are snapshots after the steady window. They exclude unsupported counters (raw −1, summary null). Unity allocator totals differ from process memory and VRAM. Hardware RAM and VRAM figures describe capacity.

## Offline checks and integration controls

Run the following from the integrated repository. The optional PowerShell preflight uses installed Win64 Mono reference assemblies and Roslyn. It skips the unrelated URP renderer feature, suppresses CS0649 for deserialized fields and exercises pure C# methods. Run it in a separate shell to confine environment changes.

```powershell
& $python -B "$tools/test_metrics.py" -v
& $python -B "$tools/test_compare.py" -v
& $python -B "$tools/test_integrity.py" .
pwsh -NoProfile -File "$tools/test_gates.ps1" -Map .
pwsh -NoProfile -File "$tools/preflight.ps1" -Data D:/Unity/Editors/6000.3.30f1/Editor/Data -Scratch ("D:/TavdaCheck-" + [guid]::NewGuid().ToString('N'))
```

At cfc1ff6 the [desktop check](../Desktop.md) passed alone and with both flags. Each run exited 0, saved 35 identical camera views plus a separate HUD framebuffer and produced no performance report. Keep ordinary interactive startup and a deliberate loss of focus as separate manual checks.

## Compare contact shadows

Keep the default run folder as `$on`. Repeat the command with a fresh directory and append `-noTavdaSSAO`. Keep the second folder as `$off`. Confirm the window stayed visible and the desktop was unattended during both runs. Keep player.log, exit.txt and TavdaPerformance.json together in each folder.

```powershell
& $python -B "$tools/compare.py" $on $off ./Frame-times.html --unattended
if ($LASTEXITCODE) { throw 'No valid pair. Inspect both runs.' }
```

The [report generator](../../../tools/District19/U02/compare.py) recalculates both distributions from the raw intervals. It requires opposite shadow markers, successful exits, distinct start times and matching build, hardware, settings and camera poses. A locked, interrupted or incomplete capture cannot support a comparison. Supply a new output path. Add `--gallery` beside Review.html in the Windows archive to enable links to the [verified renders](../frames.json).

The report shows first-frame, median and 95th percentile wall times for each view. Sort by time with shadows on, absolute difference or original route order. The summary pools the steady windows, giving all views equal weight. A single pair can include background activity and cache effects. The report omits hardware and build identifiers. Keep the full logs locally.

The first two attempts at cfc1ff6 exited 1. The first detected a focus, input or display change. The second detected focus loss or input. Both processes closed without a completed sample. The paired comparison passed synthetic data and browser tests. Those checks provide no measured frame rate.
