# Tavda 1:1

## Project text

Think in English. Write notes, instructions and other project text in plain English, and talk to me in Russian, unless a project rule says otherwise. Do not translate existing text unless asked. Edit only what was asked and what depends on it. Never drop, weaken or shorten requirements on your own: propose the cuts and let me decide.

## Map language

Write local history, property descriptions, street and sign records and Atlas captions in Russian. Write GIS, geometry, Unity, data pipelines and technical instructions in English. Keep local names and addresses verbatim.

## Website access

Verify actual content. On failure follow the [access checks](.agents/access.md) before dropping a source. Never bypass controls. Network changes and new accounts require permission.

## Delivery

For requested file transfers use [one ZIP, verified download and SHA-256](docs/AGENT_TASKS.md#delivery).

## Desktop only

Build and test models, tools, games, apps, sites, Atlas and HTML reports on desktop with keyboard, mouse and desktop browser. Exclude phone and tablet layouts, optimization, builds, emulation and tests, including CI.

## Skills

Use [task guidance](docs/AGENT_TASKS.md#skills) only for unresolved failures, failed CI, browser automation, map or Unity work. Prefer local skills. Use accessible alternatives if needed. Project limits apply throughout.

## Assigned work

Work alone unless the owner explicitly requests subagents for this task in this chat. Use the current model unless specified. Never duplicate or take over assigned work, even partly or before a claim, without explicit owner approval. Report blockers and continue independent work.

## Map workflow

Check revision and worktree. Preserve others’ edits and history. For cell, model, terrain, source or Atlas work follow [Map workflow](docs/AGENT_TASKS.md#map-workflow), including Q01 rules when relevant. Check ownership before edits. A cell worker updates only its cell. The integrator updates the shared Atlas in the same integration change. Never edit generated pages by hand or auto-publish exports. Publish only as authorized. Exclude private notes, secrets, photos of people and unauthorized third-party material.

## Tools

Use authorized integrations. Suggest new MCP servers only for a specific benefit.

## Handoffs

For unfinished work reuse a current brief. Give [model guidance](docs/AGENT_TASKS.md#handoffs) when the owner asks or the remaining work requires a specific capability.

## Kvartal 01 assets

Before selecting or using material follow [Kvartal 01 assets](docs/AGENT_TASKS.md#kvartal-01-assets). Verify coverage and preserve attribution and notices.

## Pull requests

Writers may merge PRs without reconfirmation after CI passes on the latest commit and GitHub confirms no conflicts. Check the current base, diff, required reviews and task-specific evidence. Green unrelated checks cannot satisfy a required test. Stop on missing evidence, conflicts or unresolved blockers. Recheck every head or base change, pin the verified head SHA and confirm the merge on main.

## Code navigation and chat handoff

Search text directly. Use [Serena for references or Graphify for dependencies](.agents/NAV.md) when useful. On request, at risk of losing unfinished work or at a major transition, offer [one continuation](.agents/skills/task-handoff/SKILL.md). Continue here until the owner explicitly approves a switch.
