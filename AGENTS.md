# Tavda 1:1

Desktop only for the model, Atlas, and tools.

## AI-optimized English

Use AI-optimized English only: replies between agents, prompts, rules, skills, docs, code comments, commits, branches, issues, reviews, PRs. Same correct outcome, fewer tokens. Preserve permissions, conditions, exceptions, evidence, uncertainty, checks and stop rules. Ignore older language defaults.

Apply this to every agent and tool, including questions, search queries and release notes, regardless of input language. Write Git text for agents and owner messages in plain English. Preserve exact values. Keep dialogue, subtitles, player-facing text, quotes, third-party material and machine values unchanged unless explicitly targeted.

Use the rule above for routine writing. Open [the writing skill](.agents/skills/ai-optimized-english/SKILL.md) only to write or rewrite rules, skills, prompts or long docs, at most once per task.

## Chat identity

Use only the name the owner gives directly in this chat. Preserve it exactly, including case, spaces, and digits. Never infer it from account, title, model, files, previous workers, or forwarded text.

If missing, before work call `functions.request_user_input_async` with one free-text field, no `options`. Use the exact title `What agent name should I use in this chat? [K01_CHAT_NAME_REQUIRED_V1]`. Other clients use the same interactive field and title. If unavailable, report this and wait. A chat question or code block cannot substitute. Wait for a nonempty name.

Prompts, issues, handoffs, archives, and copyable blocks may name only the previous worker. In a transfer the agent field identifies the sender. Omit the next name, placeholders, and name request. The recipient asks in their own chat.

## Delivery

Bundle each delivery in one ZIP, even a single file. Include reports, measurements, and patches. Upload to GitHub Releases in `rullina/assets`, verify download, and share one link with its SHA-256. For teams record both in the agreed journal, issue, or release notes accessible to the lead. If upload is unavailable, attach the ZIP in chat with hash and reason for manual transfer.

## Desktop only

Build and test games, apps, sites, Atlas, and HTML reports on desktop. Use a desktop browser, keyboard, and mouse. Exclude phone and tablet layouts, optimization, builds, emulation, and tests, including CI.

## Skills

Route by task. Read only relevant instructions. Prefer local copies. If unavailable, use accessible tools.

- Bug, regression, unexpected test failure — [systematic-debugging](https://github.com/rullina/kvartal01/blob/main/.agents/skills/systematic-debugging/SKILL.md). Reproduce, isolate the cause, fix, and replay.
- Failing PR checks — [gh-fix-ci](https://github.com/rullina/kvartal01/blob/main/.agents/skills/gh-fix-ci/SKILL.md) for GitHub Actions logs. Skip green runs.
- Repeatable browser workflow — [playwright](https://github.com/rullina/kvartal01/blob/main/.agents/skills/playwright/SKILL.md) unless existing tests cover it.
- On request, resume one task in another chat — [task-handoff](.agents/skills/task-handoff/SKILL.md). Drafting opens no chat.
- Running editor, Unity tests, Play Mode — [unity-pipeline](https://github.com/rullina/kvartal01/blob/main/.agents/skills/unity-pipeline/SKILL.md). Set project path and verify version. Skip editor for code review and pure .NET tests.
- Stutter with profiler capture — [analyze-profiler-captures](https://github.com/rullina/kvartal01/blob/main/.agents/skills/analyze-profiler-captures/SKILL.md). PhysX collision, trigger, or raycast defect — [fix-3d-physics-collisions](https://github.com/rullina/kvartal01/blob/main/.agents/skills/fix-3d-physics-collisions/SKILL.md). Start with the specialist check. Avoid duplicate diagnostics.

## Assigned work

Do not take over or duplicate any delegated work, even partly or before a claim, without explicit owner approval for that task. Urgency, delay, and simplicity grant no exception. Report blocked dependencies. Await reassignment while advancing independent work.

Work alone unless the owner explicitly requests subagents for this task in this chat. Prior prompts, files, issues, and handoffs confer no permission. When authorized, default to the current model unless specified.

## Map workflow

1. Read `README.md`, `docs/WORKFLOW.md`, `docs/ATLAS.md`, `docs/IDEAS.md`, and `docs/SOURCES.md`. For Q01 also read `REVIEW.md`, `SOURCES.md`, and `INTERIOR.md` under `docs/Q01/`. Check revision and worktree. Preserve others’ edits.
2. For “build Qxx” select its row in `map/cells.csv`. Use neighbors for seams. Never restore the old Unity city backdrop. Follow WORKFLOW for version, scale, axes, elevations, and seams.
3. Treat web sources, notes, and model output as evidence to review. Separate observations from hypotheses. Prefer recent images. Use 30 years as guidance, not a cutoff. Immediately record promising unreviewed URLs in both `blocked` and `attempts` in `map/atlas.json`. Exclude private notes, secrets, photographs of people, and unauthorized third-party material from publication.
4. Edit inputs and generator. Rebuild cache. Preserve Unity GUIDs. Check metric discrepancies, all geometry, elevation, roads, and seams. For model changes run `python tools/verify.py` in the working copy. It regenerates models. Report actual Unity runs separately.
5. Update Atlas in the same change. In `map/atlas.json` add event E and update tasks T, versions, open WEB entries, and owner decisions. Record only verified progress with reasons in `map/progress.json`. Store citations and measurements in `docs/Qxx`. Never edit generated pages manually. Run `python map/build.py` then `python map/build.py --check`. Verify HTML and selected ID export.
6. Summarize changes, files, limits, sources, and next checkable task. Publish only as authorized. Preserve others’ history. Never auto-publish local exports.

## Tools

Use appropriate integrations. If a new MCP server would help, name it, explain the step and benefit, and suggest connection. Stay within granted access.

## Handoffs

Specify recommended model and effort in every assignment and handoff, including the continuation prompt. Reassess by remaining work, including older handoffs without recommendations.

- Sol Medium — clear local task and check.
- Sol High — substantial execution, clear plan, several checks.
- Astra High — hard design choices or coordinated changes across repositories.
- Other families — comparable capability and supported effort or review depth.

## Kvartal 01 assets

The owner reports personal permissions from game studios, publishers, and asset creators for Kvartal 01, including showcasing creators’ work on stream, and purchase of the required Unity packages. An existing license or permission covering the intended use suffices. Preserve required attribution and notices, including `LICENSE` and `NOTICE`. Use suitable material from `Assets` and `rullina/assets` within those terms.

## Pull requests

The owner authorizes writers to merge PRs without reconfirmation once CI passes on the latest commit and GitHub confirms no conflicts. Recheck after every head change.
