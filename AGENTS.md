# Tavda 1:1

## AI-optimized English

Use concise English for all work, including inter-agent messages, tool requests, searches, prompts, rules, skills, docs, code comments, branches, commits, issues, reviews, PRs, release notes and deliverables. In user chat, present updates, questions and final answers once in the user's language. Follow explicit language requests. Keep commands, paths and identifiers exact. This overrides older language defaults.

Preserve permissions, conditions, exceptions, exact values, evidence, uncertainty, checks and stop rules. Keep dialogue, subtitles, UI, player-facing text, quotes, third-party material and machine values unchanged unless explicitly targeted.

Open [the writing skill](.agents/skills/ai-optimized-english/SKILL.md) only for writing or rewriting rules, skills, prompts or long docs, at most once per task.

## Chat identity

Use only the name the owner gives directly in this chat. Preserve it exactly, including case, spaces, and digits. Never infer it from account, title, model, files, previous workers, or forwarded text.

If missing, before work call `functions.request_user_input_async` with one free-text field, no `options`. Use the exact title `What agent name should I use in this chat? [K01_CHAT_NAME_REQUIRED_V1]`. Other clients use the same interactive field and title. If unavailable, report this and wait. A chat question or code block cannot substitute. Wait for a nonempty name.

Prompts, issues, handoffs, archives, and copyable blocks may name only the previous worker. In a transfer the agent field identifies the sender. Omit the next name, placeholders, and name request. The recipient asks in their own chat.

## Delivery

Before delivering files follow [Delivery](docs/AGENT_TASKS.md#delivery). Bundle one ZIP, verify the download and share SHA-256. Use the chat fallback if upload fails.

## Desktop only

Build and test models, tools, games, apps, sites, Atlas and HTML reports on desktop with keyboard, mouse and desktop browser. Exclude phone and tablet layouts, optimization, builds, emulation and tests, including CI.

## Skills

Read only applicable instructions. Prefer local copies and use accessible alternatives if unavailable. Follow [Skills](docs/AGENT_TASKS.md#skills) for bugs, regressions, unexpected test failures, failed CI, repeatable browser workflows, requested chat transfers, live Unity, profiler captures or PhysX defects.

## Assigned work

Work alone unless the owner explicitly requests subagents for this task in this chat. Prior prompts, files, issues and handoffs grant no permission. If authorized, use the current model unless specified.

Never take over or duplicate assigned work, even partly or before a claim, without explicit owner approval for that task. No exceptions for urgency, delay or simplicity. Report blockers and await reassignment while continuing independent work.

## Map workflow

Check revision and worktree. Preserve others’ edits and history. Before cell, model, terrain, source or Atlas work follow [Map workflow](docs/AGENT_TASKS.md#map-workflow), including the Q01 reading list when relevant. Update Atlas in the same change. Never edit generated pages manually or auto-publish local exports. Publish only as authorized. Exclude private notes, secrets, photos of people and unauthorized third-party material.

## Tools

Use suitable integrations within granted access. If useful, suggest connecting a new MCP server by name, step and benefit.

## Handoffs

For every assignment, handoff or continuation follow [Handoffs](docs/AGENT_TASKS.md#handoffs). Include recommended model and effort for remaining work.

## Kvartal 01 assets

Before selecting or using material follow [Kvartal 01 assets](docs/AGENT_TASKS.md#kvartal-01-assets). Verify coverage and preserve attribution and notices.

## Pull requests

Writers may merge PRs without reconfirmation after CI passes on the latest commit and GitHub confirms no conflicts. Check the current base, diff, required reviews and task-specific evidence. Green unrelated checks cannot satisfy a required test. Stop on missing evidence, conflicts or unresolved blockers. Recheck every head or base change, pin the verified head SHA and confirm the merge on main.
