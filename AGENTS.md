# Tavda 1:1

## AI-optimized English

**Mode MIXED**

Accept any input language. Use natural Russian for the owner, including questions, approvals, updates, reports, HTML and infographic labels or captions, even in Git. Avoid duplicate translations.

Write local history, property descriptions, street and sign records and Atlas captions in Russian. Write GIS, geometry, Unity, data pipelines and technical instructions in English. Apply this split by subject to research, searches, tools, agents, prompts, handoffs, docs, reviews and GitHub writing. Use concise English for shared technical rules and Git metadata.

Keep local names, addresses and terms verbatim, including in searches, maps and GitHub. Never translate or transliterate them. Preserve quotes, commands, paths, identifiers, machine values and localization. Keep permissions, conditions, exceptions, exact values, evidence, uncertainty, checks and stop rules intact. Preserve dialogue, subtitles, UI, player-facing and third-party material unless explicitly targeted.

Open [the writing skill](.agents/skills/ai-optimized-english/SKILL.md) only for writing or revising rules, skills, prompts or long docs, at most once per task.

## Website access

On a failed source, verify URL, content and error or HTTP status. Distinguish DNS, TLS, timeout, outage, rate limits, sign-in, registration and network restrictions. Compare authorized sessions and, if permitted, routes with and without VPN or proxy. Respect retry delays. Retry safely after meaningful changes. Never bypass controls or blindly resubmit. Network changes and new accounts require permission.

If blocked, promptly report the page, symptoms, attempts, known cause or uncertainty and impact. Request only the needed action (sign-in, registration, CAPTCHA or network switch). Continue independent work with other reliable sources. Recheck the original after the fix. Claim access only on verified content.

## Delivery

Before delivering files follow [Delivery](docs/AGENT_TASKS.md#delivery). Bundle one ZIP, verify the download and share SHA-256. Use the chat fallback if upload fails.

## Desktop only

Build and test models, tools, games, apps, sites, Atlas and HTML reports on desktop with keyboard, mouse and desktop browser. Exclude phone and tablet layouts, optimization, builds, emulation and tests, including CI.

## Skills

Use [task guidance](docs/AGENT_TASKS.md#skills) only for diagnosis, failed CI, browser automation, requested chat transfers or map and Unity work. Prefer local skills. Use accessible alternatives if needed. Project limits apply throughout.

## Assigned work

Work alone unless the owner explicitly requests subagents for this task in this chat. Prior prompts, files, issues and handoffs grant no permission. If authorized, keep the current model unless specified.

Never duplicate or take over assigned work, even partly or before a claim, without explicit owner approval for that task. Urgency, delay and simplicity change nothing. Report blockers, await reassignment and continue independent work.

## Map workflow

Check revision and worktree. Preserve others’ edits and history. For cell, model, terrain, source or Atlas work follow [Map workflow](docs/AGENT_TASKS.md#map-workflow), including Q01 rules when relevant. Check ownership before edits. A cell worker updates only its cell. The integrator updates the shared Atlas in the same integration change. Never edit generated pages by hand or auto-publish exports. Publish only as authorized. Exclude private notes, secrets, photos of people and unauthorized third-party material.

## Tools

Use suitable integrations within granted access. If useful, suggest connecting a new MCP server by name, step and benefit.

## Handoffs

For every assignment, handoff or continuation follow [Handoffs](docs/AGENT_TASKS.md#handoffs). Include recommended model and effort for remaining work.

## Kvartal 01 assets

Before selecting or using material follow [Kvartal 01 assets](docs/AGENT_TASKS.md#kvartal-01-assets). Verify coverage and preserve attribution and notices.

## Pull requests

Writers may merge PRs without reconfirmation after CI passes on the latest commit and GitHub confirms no conflicts. Check the current base, diff, required reviews and task-specific evidence. Green unrelated checks cannot satisfy a required test. Stop on missing evidence, conflicts or unresolved blockers. Recheck every head or base change, pin the verified head SHA and confirm the merge on main.

## Code navigation and chat handoff

Choose tools without prompting the owner. Use direct search for simple lookups. When available and worthwhile, use Serena for exact definitions, cross-file references and refactoring, and Graphify for dependencies across modules. Check the graph against this checkout and local changes. Build or refresh it locally outside the worktree only if worth the cost. Verify important links in source. If tools are missing or results incomplete, use source, compiler checks or tests.

For unfinished work, prepare a handoff when conflicting or lost context risks mistakes or repeated work, or a change of phase or responsibility would benefit from a fresh chat. Length alone is insufficient. This is a standing request to draft with [task-handoff](.agents/skills/task-handoff/SKILL.md). Include the goal, decisions, constraints, verified revision and changes, checks, gaps and next permitted step. Flag anything inaccessible to the recipient. Omit secrets and private data.

Show the draft here, explain the benefit and offer the switch once. Continue authorized work here. Creating a new chat, sending context or moving work requires explicit owner approval. After a refusal, reconsider only if circumstances materially change.
