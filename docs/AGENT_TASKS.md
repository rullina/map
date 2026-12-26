# Task instructions

[Standing rules](../AGENTS.md)

## Delivery

Only at final checklist review, open the [regression journal](REGRESSIONS.md). Replay existing cases first, fix returns and retest, then append new defects and outcomes, including fixes made during review. Keep prior entries. Run `python tools/verify.py --final` for Q01. No routine or startup journal reads.

Bundle each delivery in one ZIP, even a single file. Include reports, measurements, and patches. Upload to GitHub Releases in `rullina/assets`, verify download, and share one link with its SHA-256. For teams record both in the agreed journal, issue, or release notes accessible to the lead. If upload is unavailable, attach the ZIP in chat with hash and reason for manual transfer.

## Skills

- Tavda cell reconstruction, realism feedback or district integration — [tavda-map](../.agents/skills/tavda-map/SKILL.md). Use only the relevant procedure. Reserve the historical bug journal for final checklist review.
- Bug, regression, unexpected test failure — [systematic-debugging](https://github.com/rullina/kvartal01/blob/main/.agents/skills/systematic-debugging/SKILL.md). Reproduce, isolate the cause, fix, and replay.
- Failing PR checks — [gh-fix-ci](https://github.com/rullina/kvartal01/blob/main/.agents/skills/gh-fix-ci/SKILL.md) for GitHub Actions logs. Skip green runs.
- Repeatable browser workflow — [playwright](https://github.com/rullina/kvartal01/blob/main/.agents/skills/playwright/SKILL.md) unless existing tests cover it.
- On request, resume one task in another chat — [task-handoff](../.agents/skills/task-handoff/SKILL.md). Drafting opens no chat.
- Running editor, Unity tests, Play Mode — [unity-pipeline](https://github.com/rullina/kvartal01/blob/main/.agents/skills/unity-pipeline/SKILL.md). Set project path and verify version. Skip editor for code review and pure .NET tests.
- Stutter with profiler capture — [analyze-profiler-captures](https://github.com/rullina/kvartal01/blob/main/.agents/skills/analyze-profiler-captures/SKILL.md). PhysX collision, trigger, or raycast defect — [fix-3d-physics-collisions](https://github.com/rullina/kvartal01/blob/main/.agents/skills/fix-3d-physics-collisions/SKILL.md). Start with the specialist check. Avoid duplicate diagnostics.

## Handoffs

Specify recommended model and effort in every assignment and handoff, including the continuation prompt. Reassess by remaining work, including older handoffs without recommendations.

- Sol Medium — clear local task and check.
- Sol High — substantial execution, clear plan, several checks.
- Astra High — hard design choices or coordinated changes across repositories.
- Other families — comparable capability and supported effort or review depth.

## Kvartal 01 assets

The owner reports personal permissions from game studios, publishers, and asset creators for Kvartal 01, including showcasing creators’ work on stream, and purchase of the required Unity packages. An existing license or permission covering the intended use suffices. Preserve required attribution and notices, including `LICENSE` and `NOTICE`. Use suitable material from `Assets` and `rullina/assets` within those terms.

## Map workflow

1. Read `README.md`, `docs/WORKFLOW.md`, `docs/ATLAS.md`, `docs/IDEAS.md`, and `docs/SOURCES.md`. For Q01 also read `REVIEW.md`, `SOURCES.md`, and `INTERIOR.md` under `docs/Q01/`. Check revision and worktree. Preserve others’ edits.
2. For “build Qxx” select its row in `map/cells.csv`. Use neighbors for seams. Never restore the old Unity city backdrop. Follow WORKFLOW for version, scale, axes, elevations, and seams.
3. Treat web sources, notes, and model output as evidence to review. Separate observations from hypotheses. Prefer recent images. Use 30 years as guidance, not a cutoff. Immediately record promising unreviewed URLs in both `blocked` and `attempts` in `map/atlas.json`. Exclude private notes, secrets, photographs of people, and unauthorized third-party material from publication.
4. Edit inputs and generator. Rebuild cache. Preserve Unity GUIDs. Check metric discrepancies, all geometry, elevation, roads, and seams. For model changes run `python tools/verify.py` in the working copy. It regenerates models. Report actual Unity runs separately.
5. Update Atlas in the same change. In `map/atlas.json` add event E and update tasks T, versions, open WEB entries, and owner decisions. Record only verified progress with reasons in `map/progress.json`. Store citations and measurements in `docs/Qxx`. Never edit generated pages manually. Run `python map/build.py` then `python map/build.py --check`. Verify HTML and selected ID export.
6. Summarize changes, files, limits, sources, and next checkable task. Publish only as authorized. Preserve others’ history. Never auto-publish local exports.
