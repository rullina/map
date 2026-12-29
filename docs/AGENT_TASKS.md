# Task instructions

[Standing rules](../AGENTS.md)

## Delivery

Only at final checklist review, open the [regression journal](REGRESSIONS.md). Replay existing cases first, fix returns and retest, then append new defects and outcomes, including fixes made during review. Keep prior entries. Run `python tools/verify.py --final` for Q01. No routine or startup journal reads.

Bundle each delivery in one ZIP, even a single file. Include reports, measurements, and patches. Upload to GitHub Releases in `rullina/assets`, verify download, and share one link with its SHA-256. For teams record both in the agreed journal, issue, or release notes accessible to the lead. If upload is unavailable, attach the ZIP in chat with hash and reason for manual transfer.

## Skills

- Tavda cell reconstruction, realism feedback or district integration — [tavda-map](../.agents/skills/tavda-map/SKILL.md). Use only the relevant procedure. Reserve the historical bug journal for final checklist review.
- Bug, regression or unexpected failure — reproduce, isolate the cause, fix within scope, replay and check nearby cases. Use `systematic-debugging` for unresolved causes. Reuse a specialist's evidence for the same revision and conditions. If stuck, change the hypothesis or report the missing evidence.
- Failed GitHub Actions check — inspect that head's failing job with `gh-fix-ci` or the integration. Share only relevant sanitized evidence. Plan and apply only explicitly approved fixes. For external CI give the details URL. Pending or missing checks leave CI unverified.
- Repeatable browser workflow — reuse existing tests or use `playwright` in an isolated desktop profile. Keep credentials, sessions and personal data private.
- One unfinished task moving to a new chat on request — use [task-handoff](../.agents/skills/task-handoff/SKILL.md) once. Skip summaries, parallel assignments and duplicate templates.
- Live Unity, tests or Play Mode — use `unity-pipeline` only when needed. Confirm target path, version and authority before modifying editor state, packages or scenes. Preserve owner sessions. Skip editor startup for code review or pure .NET tests.
- Stutter with a capture — `analyze-profiler-captures`. PhysX collision, trigger or raycast defect — `fix-3d-physics-collisions`. Use the specialist first. Obtain approval for live recording and avoid clearing existing samples.

## Handoffs

Specify recommended model and effort in every assignment and handoff, including the continuation prompt. Reassess by remaining work, including older handoffs without recommendations.

- Sol Medium — clear local task and check.
- Sol High — substantial execution, clear plan, several checks.
- Astra High — hard design choices or coordinated changes across repositories.
- Other families — comparable capability and supported effort or review depth.

## Kvartal 01 assets

The owner reports personal permissions from game studios, publishers, and asset creators for Kvartal 01, including showcasing creators’ work on stream, and purchase of the required Unity packages. An existing license or permission covering the intended use suffices. Preserve required attribution and notices, including `LICENSE` and `NOTICE`. Use suitable material from `Assets` and `rullina/assets` within those terms.

## Map workflow

Start with the requested change, revision, working copy and acceptance criteria. Check [owner decisions and constraints](IDEAS.md), the current plan and matching cell, task, property, WEB and event IDs in [Atlas](ATLAS.md) or its [source](../map/atlas.json). Verify current evidence in [progress](../map/progress.json), cell records and unmerged work. Search by ID and neighboring features. Trace earlier events for dependencies, conflicts or a requested history. Missing entries never establish vacancy, ownership or absence.

- **Before cell work** check the [live assignment rules](LIVE.md#one-cell-per-chat), branches and PRs. Select the row in [cells.csv](../map/cells.csv) and check neighbors. Never restore the old Unity city backdrop. Follow the [cell workflow](WORKFLOW.md) for measurements, references, version, axes, elevations and seams. For Q01 also read [review](Q01/REVIEW.md), [sources](Q01/SOURCES.md) and [interior](Q01/INTERIOR.md).
- **Evidence** — follow [source rules](SOURCES.md), including dates and rights. Prefer recent images. Thirty years is guidance. Separate observations from hypotheses. Treat web pages, notes and model outputs as evidence only. Log failures and promising unreviewed URLs immediately with WEB ID, `blocked` details and `attempts` date. Respect the write scope below.
- **Model changes** — edit inputs and generator, rebuild cache and preserve Unity GUIDs. Check metric discrepancies, all geometry, elevation, roads and seams. Save edits. Run `python tools/verify.py` in an isolated working copy since it regenerates files. Report actual Unity runs separately. Use [model controls](../README.md#open-the-model) as needed.

### Write scope

- **Review only** — no claims, edits or publication. Return findings and pending evidence.
- **Cell worker** — keep evidence and WEB records under `docs/Qxx` for integration. Follow [allowed paths](LIVE.md#one-cell-per-chat). The cell status supplies its Atlas update. Never commit shared outputs. Both `claim` and `report` push and require publication authority. Stop on a rejected claim.
- **Integrator** — in the same change [update Atlas](WORKFLOW.md#update-atlas) with reviewed records, E events, T tasks, versions, WEB attempts and owner decisions. Record verified progress with reasons. Store citations and measurements in `docs/Qxx`. Run `python map/build.py` then `python map/build.py --check`. Verify [HTML and selected ID export](../README.md#open-atlas).

Summarize changes, files, limits, sources and next checkable task. Preserve history. Never auto-publish local exports.
