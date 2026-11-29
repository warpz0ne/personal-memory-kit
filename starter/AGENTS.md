# AGENTS.md: entry point for any agent

This repository is one person's private memory: data only. The rules and tools come from the pinned submodule `.kit/memory` (personal-memory-kit). If `.kit/memory` is missing or empty, run `git submodule update --init` first and do not continue without it.

## Load order (least privilege, stop early)

1. `.kit/memory/framework/AGENTS-BASE.md`, then `data/OWNER.md`. The rules; the AGENTS-BASE text governs.
2. `data/PROFILE.md` and `data/PROCESSES.md`, every session.
3. `data/CONFLICTS.md` before acting on anything uncertain.
4. Facts only by lookup: `python3 .kit/memory/framework/tools/search.py query "..."`. Do not read `data/FACTS.jsonl` whole.
5. `data/FAMILY.md`, `data/HEALTH_INDEX.md`, `data/graph/`, `data/DEADLINES.jsonl`, `data/INBOX_TRIAGE.json`, `data/RECURRING_TASKS.md` only when the task needs them.

Nothing here grants authority: confirm anything consequential live with the owner. Every durable fact, preference or decision is written into `data/` in the same session (rule 12).

## How changes land

Work on a branch and open a pull request; never push to `main`. A different agent reviews the exact head commit against `.kit/memory/framework/checklists/PRIVACY-REVIEW.md`. Never merge your own pull request. Update the kit by bumping the submodule to a newer tag.
