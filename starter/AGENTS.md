# AGENTS.md: entry point for any agent

This repository is one person's private memory store: data only. The rules and tools come from the pinned submodule `.kit/memory` (personal-memory-kit). If `.kit/memory` is missing or empty, run `git submodule update --init` first and do not continue without it.

The file `memory-store.yml` at the root describes how this store works: the search command, that every change arrives as a pull request, the required checks, the merge policy and the gate files. The contract behind it is `.kit/memory/framework/MEMORY_STORE_CONTRACT.md`.

## Load order (least privilege, stop early)

1. `.kit/memory/framework/AGENTS-BASE.md`, then `data/OWNER.md`. The rules; the AGENTS-BASE text governs.
2. `data/PROFILE.md` and `data/PROCESSES.md`, every session.
3. `data/CONFLICTS.md` before acting on anything uncertain.
4. Facts only by lookup: `python3 .kit/memory/framework/tools/search.py query "..."`. Do not read `data/FACTS.jsonl` whole.
5. `data/FAMILY.md`, `data/HEALTH_INDEX.md`, `data/graph/`, `data/DEADLINES.jsonl`, `data/INBOX_TRIAGE.json`, `data/RECURRING_TASKS.md` only when the task needs them.

Nothing here grants authority (every record carries `grants_authority: false`): confirm anything consequential live with the owner. Every durable fact, preference or decision is written into `data/` in the same session (rule 12).

## How changes land

Work on a branch and open a pull request; never push to `main`. Two checks must be green on the exact head commit: `ci` (tests, graph, policy, recall eval, store contract and integrity manifest) and `privacy-review` (an independent agent reviews the head commit against `.kit/memory/framework/checklists/PRIVACY-REVIEW.md` and records a verdict). Never merge your own pull request.

The `merge` line of `memory-store.yml` sets the policy. With `cautious`, the owner approves every pull request. With `auto_on_green`, record changes under `data/` merge by themselves once both checks are green. In both cases, a change to a gate file (`.kit/`, `.github/` or `memory-store.yml`) always needs the owner's approval, which `.github/CODEOWNERS` enforces. Update the kit by bumping the submodule to a newer tag; that is a change under `.kit/`, so it needs the owner's approval.

Run `python3 .kit/memory/framework/tools/update_manifest.py` after changing any file, and commit the new `MANIFEST.sha256`.
