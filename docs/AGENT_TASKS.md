# Task instructions

[Standing rules](../AGENTS.md)

## Delivery

Only at final checklist review, open the [regression journal](REGRESSIONS.md). Replay existing cases first, fix returns and retest, then append new defects and outcomes, including fixes made during review. Keep prior entries. Run `python tools/verify.py --final` for Q01. No routine or startup journal reads.

For requested file transfers bundle the files, including any requested reports, measurements or patches, in one ZIP. Upload to GitHub Releases in `rullina/assets`, verify the download and share the link and SHA-256. If upload fails, give the ZIP, hash and reason in chat. An answer, PR or continuation alone needs no archive.

## Skills

- Tavda cell reconstruction, realism feedback or district integration — [tavda-map](../.agents/skills/tavda-map/SKILL.md). Use only the relevant procedure. Reserve the historical bug journal for final checklist review.
- Bug, regression or unexpected failure — reproduce, isolate the cause, fix within scope, replay and check nearby cases. Use `systematic-debugging` for unresolved causes. Reuse a specialist's evidence for the same revision and conditions. If stuck, change the hypothesis or report the missing evidence.
- Failed GitHub Actions check — inspect that head's failing job with `gh-fix-ci` or the integration. Share only relevant sanitized evidence. Fix within the authorized scope. Ask for any missing authority. For external CI give the details URL. Pending or missing checks leave CI unverified.
- Repeatable browser workflow — reuse existing tests or use `playwright` in an isolated desktop profile. Keep credentials, sessions and personal data private.
- Use [task-handoff](../.agents/skills/task-handoff/SKILL.md) for a continuation. Avoid duplicate briefs.
- Live Unity, tests or Play Mode — use `unity-pipeline` only when needed. Confirm target path, version and authority before modifying editor state, packages or scenes. Preserve owner sessions. Skip editor startup for code review or pure .NET tests.
- Stutter with a capture — `analyze-profiler-captures`. PhysX collision, trigger or raycast defect — `fix-3d-physics-collisions`. Use the specialist first. Obtain approval for live recording and avoid clearing existing samples.

## Handoffs

If routing matters, name the capability needed and explain why. Prefer Sol for routine work and Astra for complex decisions or consequential checks. A recommendation does not assign work or change the active model.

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
