---
name: tavda-map
description: Reconstruct Tavda 1:1 in rullina/map, review street realism from owner feedback, coordinate Qxx workers, or join and test Unity cells. Use for Tavda-specific terrain, streets, buildings, visual corrections and district delivery.
---

# Tavda 1:1

Identify the assigned cells or street interval, role, base SHA and actual working copy. Follow the checkout's AGENTS.md and relevant map workflow. Respect existing ownership, including unmerged work. A request to draft instructions grants no authority to launch workers or publish. Prefer a separate D: copy on the owner's PC. Keep original and generated files distinct.

Preserve local names, addresses, sign text and terms in the original script and spelling from search through Atlas labels and handoffs. Never translate or transliterate them.

Use only the relevant procedure.

- For modeling or a complaint about realism, use [Street evidence and corrections](references/realism.md).
- For any building, lot or street detail, follow [Photorealistic 1:1 reconstruction](references/properties.md). Reconstruct every house individually in Blender with sourced textures. Trace every yard and vegetable garden from satellite imagery. Reconstruct individual trees, shrubs and parked vehicles, including motorcycles, from dated evidence. Generic geometry is a preview only.
- For parallel work, a boundary or assembly, use [Joining cells](references/join.md). Check both source profiles and road exits before merging.
- For a final checklist or explicit final regression review only, use [Final review](references/final.md). Never read the regression journal at startup, during ordinary edits, at every build or as a CI input.
- When a correction changes future decisions, apply the feedback process below. Do not wait for a final review to correct the current deliverable.

## Improve the skill over time

1. Preserve the owner's actual observation in the cell review with its location, pose or reference and expected experience. Separate a reported visual problem, a personal preference, a map fact and a confirmed technical cause. Mark the scope as object, street, cell or project.
2. Reproduce and fix within scope. Save a matching before/after comparison and measurable test where possible. If evidence is incomplete, keep the item open. The owner decides subjective acceptance.
3. The integrator incorporates explicit durable requirements directly. Promote a verified fix only if it changes a repeatable decision. Write the smallest rule that covers the demonstrated failure, its exception and a check. Put local facts in the cell review. Put executable invariants in tests when practical. Workers send proposed changes with evidence in their handoff and leave shared instructions to the integrator.
4. Update the relevant reference in the repository copy of this skill. Keep the entry point short. Preserve provenance in the cell record or commit. Check for contradictions and supersede stale guidance explicitly. Test an affected case, an unaffected case and a boundary. Run the skill creator's quick validator when available. Keep the local installed copy in sync after checking for independent edits.
5. Report the rule changed, evidence, remaining uncertainty and next test. No background learning or automatic changes to other chats are implied.

A single request for a steeper-looking street justifies checking that view, terrain and route. It does not authorize amplifying every slope. A transparent rear wall caused by face orientation justifies an exterior winding check for similar generated meshes. It does not justify making every material double-sided.
