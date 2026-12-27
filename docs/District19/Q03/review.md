# Q03 · 69 Kirova · optional September 2024 inspection

**Inspection available.** The district stays intact until selection. [District 19](../Desktop.md) tested the optional replacement and return in Play Mode. Visual and owner review remain open. [Evidence and dates](evidence.md) · [Measured data](../../../tools/District19/Q03/probes.json)

## Reproduce

Use clean base `308c627be6149702612258d82ec5e3fb83acad2b`, the unchanged Model16/Q03 pack, Python with NumPy and Shapely 2, and one numerical thread. Set `TAVDA_BASE` to that baseline and `MODEL16` to the archive containing Q03. Run in PowerShell 7.4+ from `tools/District19/Q03` with a temporary directory outside both inputs.

```powershell
$env:OPENBLAS_NUM_THREADS=$env:MKL_NUM_THREADS=$env:OMP_NUM_THREADS='1'
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
$python = (Get-Command python).Source
$base = $env:TAVDA_BASE
$model = "$env:MODEL16/Q03"
$stage = Join-Path ([IO.Path]::GetTempPath()) ([guid]::NewGuid().ToString("N"))
& $python -B switch_test.py $base $model
& $python -B geometry_test.py $base $model
& $python -B probe_test.py $base $model
& $python -B paired_rays.py $base $model
& $python -B drape_test.py $base $model
& $python -B parcel.py --stage $base $model $stage
& $python -B parcel.py --check $stage
```

Stop on any failure. The last two commands exercise a single-row fragment. Never replace the shared index with it. Check the joined index separately with `python -B parcel.py --check ../../../Assets/StreamingAssets/Details`. It requires one matching row, both binary hashes and 44 content-addressed textures. Preserve the baseline when running the source tests. Use `python -B probe_test.py $base $model --print-json` to inspect drift. Review changes before updating expected data.

## Integrated switch

1. The [source entry](../../District16/sources.json) pins Q03, 274846233, 2024-09, review, replacement string 274846233 and yaw 0. The runtime row writes numeric replacement 274846233 and frame 0. Keep the Q02 Kirova branch separate. Identify House57 by ID even though its baseline index remains 5.
2. The [inspection loader](../../../Assets/Scripts/Tavda/TavdaParcels.cs) resolves `Sites[274846233]` under the studied Q03 neighborhood and prepares an inactive sibling of the original site. Apply `parcel.world_xyz` once, identity rotation and unit scale. The old site's 162.09° yaw belongs to the original. Require one renderer and a separate 248-triangle mesh collider. Keep the 36 registered sites, 17 holds, neighboring 274846296, ten median objects, shared details, terrain and filtered caches intact.
3. Selection enables the studied neighborhood, disables the original site as a whole, enables the inspection and synchronizes physics. Comparing the previous neighborhood with J releases the inspection. Reinspect to return. The two-child switch and rollback simulation below applies only to the earlier isolated proposal.
4. The [Editor checks](../Desktop.md) covered selection, the wicket and storage rays, neighborhood comparison, reinspection and return. Check that a failed import preserves the previous inspection and leaves no duplicate geometry. Verify visibility and collision after direct date and parcel changes in both neighborhood modes. Verify actual IDs, pose, study settings and input state across transitions in Editor and Win64. Keep house, yard and garden decisions separate.

## Measured comparison

Both envelopes stay within Q03 (X −1069 to −769, Z −206 to 94), at least 78.19 m from the edge. The nearest of 11 road profiles is Kirova way 132733471. Only the front planting strip meets the shoulder edge, with less than 0.000001 m² overlap. The visual hull clears asphalt by 0.65 m. The solid hull clears the shoulder by 7.65095 m and asphalt by 8.30095 m. On gravel the margins are 9.20249 m visual and 9.20621 m solid. Retained houses, estimates and details clear the visual hull by 27.58274, 16.59367 and 4.34000 m respectively. The closest neighboring box is 274846296/430667539530394375, 0.31127 m from the western gatepost. These are projected geometry measurements, subject to the survey limits in the evidence record.

[Paired ray data](../../../tools/District19/Q03/paired_rays.json) uses the same nine eyes and nine diagnostic rays. Each pair lists the original 69 and storage 296 hits independently. Both sides of each triangle count. The four pinned FBXs use baked local coordinates, checked against their metadata bounds and triangle counts. This covers 158,331 original and 57,811 storage triangles. The gate and shallow storage roof have at least 0.13513 m between their projected hulls. No storage triangle intercepts the nine central sightlines before the new house or yard. Off-axis visibility still needs joined frames.

Across 288 ground-cover vertices and 64 bottom corners of 16 solids, visible and welded ground differ by at most 0.000001 m. The four turf and yard tops sit 3 mm above the surface. The drive sits 16 mm above it. The wicket bottom is 59 mm above terrain, leaving 43 mm above the drive finish. Main walls extend 180 mm into the ground.

The 169 original renderers divide into 163 reference and six garden. All 47 enabled boxes are in reference. Adjoining 274846296 keeps 43 + 9 renderers and 18 + 6 boxes. The switch model verifies component membership, branch activity, duplicate rejection, interruption after either deactivation or activation, each individual box leak and rollback in both J states. These are source checks and a simulation. Verify actual instance IDs, active colliders, matching frame and restored input state at runtime.

Read `probes.json` in metres, numeric east/up/south. The full-precision parcel transform is authoritative. For each view replay eye and target with vertical FOV at 1024 × 640, no FitDistrict or FollowGround. Preserve the final horizontal reflection. Yaw and pitch fields prefixed unity use Unity rotation. Heading is clockwise from north and source pitch is positive up. Overhead uses a 58 m orthographic width with image up toward heading 17.91°. Convert Blender sunlight (x,y,z) to (x,z,−y) and normalize for matching direction. Hold the light and visible layers fixed between captures, including estimates. The before pose equals front.

- Seven standing poses agree with the welded district floor and Q03 terrain to 1 mm at 1.72 m eye height. Front, corner, west and elevation are on asphalt, side on gravel, gate and detail on grass. Use these as inspection cameras. Rear and overhead are elevated. Minimum standing plan clearance is 1.59853 m against the candidate solids, 1,020 other site boxes and retained triangles. The 23 gate approach eyes span 11 m in 0.5 m steps. Their continuous centerline clears the projected obstacles by 0.50 m, leaving 0.08 m beyond radius 0.42 m. Stop before the closed gate.
- Each ray returns the closest [name or prefab/fileID, distance] per layer within 60 m, or null. `visual` uses front-facing GLB triangles. `solid` uses the independent collision GLB. `legacy` uses only old site boxes. `context` includes other paired prefab boxes, retained houses, estimates and details. `previous` uses the original quarter houses, estimates and details. `floor` and `surface` are welded walk and visible terrain. All except visual use two-sided tests. Modes select layers for comparison. Keep rendering and physics comparisons separate. Quarter rays include decorative triangles. Nearby box hits cannot establish rendered occlusion by FBX trim or foliage.
- Front center at 38.948° meets the new wall at 15.01279 m. The old box differs by only 0.009 mm. Use the dedicated Storage ray to catch leaked boxes. Inspection sees box 7470091488183601831 at 1.519265 m. Rollback sees old box 1361002200706297718 first at 1.116537 m. J previous meets wood siding at 1.506132 m. Wicket meets the new closed leaf at 7.10 m and the old box at 7.118991 m. J previous misses it. All 60 samples clear the frame only after excluding the wicket leaf. No passage or animation implied.
- The detail ray strikes a recessed sash 0.154 m behind the collision shell. Verify this approximation and the side sash visually. Inspect turf at +3 mm, drive at +16 mm, eaves and gate from both approaches. The saved Blender comparison omits part of the original and adjoining geometry. Capture the complete neighborhood before, during, with J previous and after rollback. Keep any mismatches open.
