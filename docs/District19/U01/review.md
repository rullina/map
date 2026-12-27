# District 19 · U01 desktop walking

**Scripted [Editor walk](../Desktop.md) passed.** The probe checked 492 footprints across 164 exits, both directions on Q01/Q06 way 93323493, school contacts at two step durations, southern boundary retreat, unsafe starts, cleanup and camera restoration. Manual controls, other routes and owner acceptance remain open.

Baseline `308c627be6149702612258d82ec5e3fb83acad2b`. Walking starts off. On open exterior terrain, press **P** to walk at the camera's XZ. Press **P** again to continue there in the previous fly or ground mode. **G** during walking switches to ground following. Ground following uses the original 1.72 m terrain offset. Walk mode uses a 1.72 m eye offset from the controller's feet and preserves camera FOV and look.

Use RMB to look. WASD moves in the horizontal plane. Left Shift doubles 1.65 m/s, Left Ctrl halves it and takes precedence. Q/E cannot change altitude. Tab and the Interiors menu pause walking. Release WASDQE and RMB before resuming. A teleport, successful external ground placement, actual room visit, focus loss or geometry change cancels walking. Press P again after the transition. D moves along negative camera right because `TavdaMapView` reflects display X.

## Offline replay

Run in PowerShell 7 from the integrated project root, supplying a separate scratch folder. The script uses the local Unity 6000.3.30f1 installation's .NET runtime, compiler and reference assemblies without opening the Editor.

```powershell
./tools/District19/U01/check.ps1 -Work (Join-Path ([IO.Path]::GetTempPath()) ([guid]::NewGuid().ToString("N")))
```

The managed compile omits the URP map view. Run the complete project and the native walking probe separately. [Desktop procedure](../Desktop.md)

## Desktop replay

Use Unity 6000.3.30f1, `Assets/Scenes/TavdaMain.unity`, and Windows x64. Record the integrated revision, console, view, XYZ, heading, keys, FPS and any mismatch. Repeat manual checks in a visible 1600 × 900 Player without review flags.

1. **Baseline.** Follow the [District 19 desktop procedure](../Desktop.md) in clean Play Mode and with `-verifyTavda` in a separate Player run. Expect PASS, the opening pose restored and no U01 body or HUD. Run the district check as well. Its seam controller is independent of this mode. Recheck `-checkKirova` and `-checkEast` separately for fixed-pose comparisons. Compare with [District 18](../../District18/Desktop.md) only for the earlier baseline. Preserve HQ-approved changes to unrelated counts.
2. **Movement.** Open Narodnaya · Downhill from Tab. Verify G still toggles flight and terrain follow. Start P from each mode. Inspect one upright root named `Tavda walk` with a 1.8 m × 0.32 m (height × radius) controller. Hold W downhill, reverse uphill, pitch to ±85°, test W+D, A/D and RMB drag. Right drag turns right on screen. On flat open ground, expect about 8.25 m in 5 s at normal speed above 20 FPS, including diagonals. Check both modifiers, Q/E and stationary gravity. P restores the previous mode at the new location. G switches to terrain following. The root disables immediately and disappears by frame end.
3. **Entry refusal.** In school-only mode fly over XZ (−1218.94, −356.83), inside the school roof projection. Also try inside a wall, 0.1 m inside the east edge at X = −1069.1, outside at −1068 (use Z = −250.25 for both edge tests), and on a floor sketch. P must leave position, mode and FOV unchanged with no live controller. Try open ground again. For precise XZ in Play Mode, position the idle city camera while paused, then resume before pressing P.
4. **Contact.** At Kirova · 59 · June 2024, use the closed gate approaches in `TavdaKirova.Check` for lot 274846205. Start on clear terrain near local (−7.846, 1.16, 12), facing local back. Walk straight and diagonally at the metalwork. Expect a stop or slide without crossing it. Repeat near a school wall. Check a low curb and descent under gravity. On the district seam at XZ (−1069, −250.2481792), way 46033690, cross both directions at bearing 106.965526° and its reverse. In school-only mode approach the same edge from inside. The capsule must stop on supported terrain, including after sliding. Reverse away.
5. **Menus and changes.** Hold W and RMB through Tab open/close, F6 open/close and a click on Interiors followed by Return to city. Verify no drift or accumulated mouse delta while paused or before release. Try a Tab teleport, inspect a parcel, use Return to district at this position, then change studies with T/Y. Confirm that no old body or velocity survives. Repeat K, J, U, B, V, M, I and focus loss individually, restarting P each time. K must preserve pose. M must select the rebuilt world. Try F away from a study and near an eligible address. Only an actual visit ends walking. Visit via F6 too. Hold W inside the room and press Esc. Verify the original city pose and no city movement until release. Test closing the scene while walking.
6. **Failure criteria.** Stop integration for a duplicate controller, entry inside a solid, terrain escape, wall penetration, stale input, broken legacy action, new console error or failed automation. Capture the view, active collider names, ground, controller feet and camera pose before and after.

## Limits

Only active authored colliders block movement. Some foliage, paint, glass and optional details lack collision. Entry rejects overhead solid cover, including some otherwise walkable canopies. Roof and overlap checks cannot prove enclosure for every open or incorrectly wound mesh. Movement checks terrain after each substep and rolls back outside the supported footprint or allowed foot band (−0.12 to +0.55 m). This is an exterior mode. It does not connect separate room studies to street geometry.

Both F6 and the Interiors button expose their state through `TavdaInteriors.MenuOpen`. The walk controller reads that property on each active update.
