# Continue on the owner’s PC

Copy this block for a local agent with Unity access.

```text
Use Sol High or an equivalent model for multi-step verification. Continue https://github.com/rullina/map in a separate copy. Confirm the Q01.10 patch is present or apply the supplied patch on d67e0dc. Record the exact revision. Follow AGENTS.md. Use the Completion criteria in docs/NEXT.md and the corresponding section of docs/ATLAS.md. Continue T-01 and T-08 for Q01. Open TavdaMain in Unity 6000.3.30f1, press Play and run Tavda 3D → Q01 - Rebuild twice and check. Capture the corrected sign in Game and a fresh Player. Test the right mouse button in Player. Q01.10 passed the changed crossing both ways. Replay other routes last checked at 0c8ed0f. Compare changes against that revision and repeat affected checks. If the editor or Player is unavailable, state what remains unverified and keep the task open. Update Atlas and return the patch, results and outstanding checks. Do not publish.
```

Apply the [delegation rule](../AGENTS.md#assigned-work) from assignment, even before the `ВЗЯЛ` claim. If blocked, tell the owner and wait for a reassignment decision. Continue independent steps.

## Completion criteria

1. Use a separate clean copy of main. Record its SHA and Editor version. If the editor is unavailable or needs owner action, give the exact reason. Never open the main project with automatic version migration.
2. In Unity Hub choose Add and select the root with Assets, Packages and ProjectSettings. Wait for Unity 6000.3.30f1 to restore URP 17.3.0. Open Assets/Scenes/TavdaMain.unity and press Play. The block appears only on Play. Run the editor menu check. Require both Pass 1/2 and Pass 2/2 without exceptions. Repeat after exiting Play. Check for one active Q01 with 12 child modules, no pink materials and no duplicates.
3. Compare the opening view in Game and the built Player with the [Atlas view](views/fresh_bird.webp) at 1344 × 814. Record the `[Q01] Unity …` line and resolution. Facing north, east must be on the right. Test mouse rotation, A/D and all 14 Tab positions. Test G on each grade and return to free flight. Each I switch must show one school variant. B toggles illustrative cars, sign and flower beds. V toggles vegetation. From **Pushkina · Gate**, approach until the left post clears the sign. Verify both lines, **ШКОЛА 1** and **ПУШКИНА 29**, in Game and Player. Check ground under the wheels, shadows, windows and steps.
4. The free camera passes through walls. In a temporary copy, add a PhysX test CharacterController with capsule and gravity. Record radius, step and slope. Traverse Pushkina → school approach → porch, the Rabochaya crossing, road edges, field and slope. For each issue record XYZ, direction, layer states, collider type, height difference and reproduction steps. Keep the test controller out of the clean scene. Detailed neighbors are unavailable, so crossing an outer edge cannot count as a pass.
5. Compare Profiler results before and after V and B at identical positions, resolution and lighting. Record hardware, CPU/GPU times in ms when available, memory, triangles and draw calls over a stable series after warm-up. Disabling vegetation with V is an experiment. Do not automatically remove vegetation.
6. Save anonymized evidence in docs/Q01, including overhead, eye-level entrance, slope, field and section views. Fix the cause and retest. For proven results, update facts and status in map/atlas.json and map/progress.json, add an event, run `python map/build.py` and `python tools/verify.py`. Attach a ZIP or patch. Never commit Library, Temp, IDE caches or secrets. If evidence is incomplete, report partial results and keep the task open.

7. Only during final checklist review follow [Delivery](AGENT_TASKS.md#delivery). Record unresolved cases before sign-off.

After technical verification, you may resume [reference research](LOCAL_AGENT.md).
