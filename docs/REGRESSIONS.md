# Final checklist only

Open this file only during final acceptance or a requested final regression review. It is not a startup reading list or a CI input.

1. Record candidate revision, environment and scope. Replay every applicable existing ID before recording new defects. Include closed IDs. Mark unrelated ones N/A with a reason.
2. Fix returns at the source. Repeat the failing case and affected neighboring checks on the rebuilt candidate. Keep the same ID and original evidence.
3. Append new defects, even when fixed during this review. Give each a stable ID, affected revision, reproduction pose or command, expected and observed behavior, cause if known, fix, evidence and retest. Never replace prior history.
4. Append one dated result per ID or group with identical outcome. Use PASS, FAIL, BLOCKED or N/A. Identify pending evidence. Withhold sign-off on any applicable failure or missing check.

## Backfilled issues from earlier reviews

| ID | Symptom and cause | Replay and expected result |
|---|---|---|
| MAP-01 | Missing C# types, invalid members and URP references prevented startup. | Open TavdaMain in the pinned editor, Play, rebuild twice and launch a fresh Windows Player. Inspect logs and materials. |
| MAP-02 | A 1 km background chunk replaced the site. Rebuilding could obscure duplicate geometry. | Require one active Q01, 12 modules, no legacy chunks and one active school variant. |
| MAP-03 | The view was mirrored and horizontal movement was reversed. | Face north in Game and Player. East must be right. Verify A/D and mouse rotation against landmarks in both. |
| MAP-04 | A mask left 382.90 m of road axes bare. | Intersect all 12 axes with delivered surfaces. Require full coverage within validator tolerance. |
| MAP-05 | The entrance was 17.66 m from its mapped node. | Compare the generated door center with node 1754460608. Baseline error 0.09 m. |
| MAP-06 | Separate movement surfaces produced a 65 mm road step. | Test heights against the ground mesh, then cross the porch, street edges, field and slope with a capsule in both directions. |
| MAP-07 | The gate sign read backwards in the displayed frame. | Check the baked glyphs and read both lines from the street in Game and Player. See the sign pose in the field review. |
| MAP-08 | Unverified outbuildings and surface damage appeared factual. | Verify 40 owned footprints, no speculative sheds or excavations, and separately switchable illustrative cars and plants. |

Earlier evidence is in [Q01 review](Q01/REVIEW.md) and Atlas events E-01 through E-11.

## 2026-12-26 · Q01.10 · first review 5fe256f, integrated on d67e0dc · Unity 6000.3.30f1 / URP 17.3.0

- PASS MAP-01/02/04/05/08 for the tested cache, rebuilds, launch and scripted switches. See [field review](Q01/FIELD_REVIEW.md) and [geometry report](Q01/validation.txt).
- BLOCKED MAP-03 for current physical inputs and Player frame comparison. Earlier checks at 0c8ed0f are historical.
- BLOCKED MAP-06 for the complete route. Height comparisons and the changed Rabochaya crossing passed both ways. Other routes have historical evidence only.
- BLOCKED MAP-07 for Player lettering. Game and cache passed.

### New defects

| ID | Reproduction at 5fe256f | Cause and repair | Retest on Q01.10 |
|---|---|---|---|
| MAP-09 | View the upper rear school wall above the link from (-1210,43,-375) toward (-1217,42,-354), FOV 38°. Street and trees showed through a solid wall. | A hand-entered edge ran in reverse. Derive both upper faces from shared connector edges, facing out. | PASS. Wall hides the background and all four connector triangles face out. |
| MAP-10 | Enable illustrative details at parking view 9, (-1208,46,-287) toward (-1226,36,-321). Roofs and outer panels disappeared, exposing inner parts. | A reflected car basis inverted sides and caps. Reverse body loops only. | PASS. Six closed outward shells. Inspect each roof, side and end against the saved Game frame. |
| MAP-11 | Free flight over the school hid changes in elevation. Compare uphill and downhill travel on Narodnaya. | Add level presets, collider-following eye height and 50 m grade readings. | PASS in scripted Game checks. Manual G key pending. |

Use `python tools/verify.py --final` for the geometry portion only. This tests the rebuilt Unity buffers. Compare [matching Game frames](Q01/FIELD_REVIEW.md) separately. Final acceptance remains open.
