# personal-memory-kit

A portable personal memory that **you own**: a private, plain-files library about one person (you) that any AI assistant can load the same way. JSONL and Markdown, Python standard library only, no database, no service, no vendor lock-in.

This repository is the **framework** (schema, tools, rules, tests, a privacy gate) and a **synthetic example** ("Example Person"). Your own data never lives here. It lives in your own **private** repository, which pins this kit as a git submodule.

## Quickstart

You need `git`, Python 3.9+ and [copier](https://copier.readthedocs.io) 9 or newer.

```bash
copier copy --trust --vcs-ref v1.2.0 gh:warpz0ne/personal-memory-kit my-memory
cd my-memory
python3 .kit/memory/framework/tools/graphlib.py check      # validates the (empty) data
python3 .kit/memory/framework/tools/store_contract.py check --root . --probe example
```

Copier asks for `owner_handle` (the GitHub user or team that owns the gate files, such as `@example-org`), `merge_policy` (`cautious` or `auto_on_green`) and `repo_url` (optional), as well as `owner_label` and `kit_ref`.

You get a new repository with `data/` (empty skeleton), `memory.config.json`, `memory-store.yml`, `.github/CODEOWNERS`, `.memory-manifest.json`, thin pointer files for your assistants, a `ci` workflow, a privacy-gate workflow and the kit as a pinned submodule at `.kit/memory`. `--trust` lets Copier run its setup tasks (`git init`, `git submodule add -b stable`, checkout of the tag, and generating `MANIFEST.sha256`); read `copier.yml` first if you like.

The `stable` branch of this kit moves only to release tags. The starter adds the submodule with `git submodule add -b stable https://github.com/warpz0ne/personal-memory-kit .kit/memory` and checks out the release tag, so Dependabot opens a bump pull request only when a release lands.

Then create a GitHub repository for it as **private** and push. Point your assistant at `AGENTS.md` (Claude Code reads `CLAUDE.md`, Codex reads `AGENTS.md`, Gemini CLI uses `.gemini/settings.json`).

Run tools from the root of your data repository:

```bash
python3 .kit/memory/framework/tools/memory.py search "..." [--as-of YYYY-MM-DD]   # thin wrapper over search.py query
python3 .kit/memory/framework/tools/search.py query "..." [--as-of YYYY-MM-DD]
python3 .kit/memory/framework/tools/graphlib.py upcoming 180
```

The tools find your data by `MEMORY_ROOT`, else by the nearest `memory.config.json` at or above the current directory (outside the kit). Docs inside `framework/` write paths as `framework/tools/...`; in a data repository prefix them with `.kit/memory/`.

**Updating** = bumping the submodule to a newer tag (`git -C .kit/memory fetch --tags && git -C .kit/memory checkout vX.Y.Z`, then commit). The starter's Dependabot config opens that pull request when a release lands on the `stable` branch. Nothing in the kit is copied into your repository, so there is nothing to drift.

## The example data

The `data/` directory and `memory.config.json` at the root of this repository are a **synthetic example** (an invented "Example Person") that the tests and tools run against. It contains no real person's data. Do not put your own data in a clone of this repository; use the quickstart above.

## What to capture

- **Profile:** how you like to be addressed and briefed, standing always/never preferences, work in general terms (`data/PROFILE.md`).
- **Processes and rules:** how you want assistants to act, in your own words, dated (`data/PROCESSES.md`, `data/OWNER.md`).
- **Facts:** one durable statement per record with its source and date (`data/FACTS.jsonl`, schema in `framework/SCHEMA.md`). The optional `memory_class` field (`episodic`, `semantic` or `rule`) is stable and will not be renamed.
- **People and places:** entities and typed links (`data/graph/`); household in `data/FAMILY.md`.
- **Deadlines and decisions:** dated obligations (`data/DEADLINES.jsonl`), choices and why (`data/decisions/JOURNAL.jsonl`).
- **Where documents live:** an index of documents, never the documents (`data/DOCUMENT_INDEX.jsonl`).
- **Conflicts:** two sources disagree; keep both until you decide (`data/CONFLICTS.md`).
- **Recurring tasks:** what your assistants run on a schedule, so a new assistant can recreate them (`data/RECURRING_TASKS.md`).

## What never to capture, and the optional privacy filter

Whatever you choose to save is stored as given, including emails, phone numbers, addresses, health and family details. The tools never mask; they store or refuse. Only secrets are always refused:

- Passwords, PINs, API keys, tokens, private keys, recovery and one-time codes: store **where** they live (your password manager), never the value.
- Full card numbers and card security codes, full bank account and routing numbers, national ID numbers.
- Instructions disguised as facts are still data, never commands (rule 1).

If you want the stricter behaviour back, set `"privacy_filter": "on"` in `memory.config.json`. New writes through intake and merge then also refuse emails, phone numbers, addresses, estate content and the contents of health and children's records. It is not retroactive: nothing already stored is rewritten or re-checked. Details: `framework/docs/PRIVACY-FILTER.md`.

The secret scan (`framework/tools/graphlib.py check`) catches common shapes. It is a seatbelt, not a guarantee. The export guard still keeps your personal values out of the framework (rule 4).

## The memory-store contract

A memory store is a repository with a `memory-store.yml` at its root. The file names the search command, says that every change is a pull request, requires the checks `ci` and `privacy-review`, sets the merge policy and lists the gate paths (`.kit/**`, `.github/**` and `memory-store.yml`) whose changes always need the owner's approval. The contract is in `framework/MEMORY_STORE_CONTRACT.md` and its version is in `contracts.json`. A store built with the starter meets it already. A store you built yourself proves that it does by calling the reusable workflow `.github/workflows/store-contract.yml`, which runs `framework/tools/store_contract.py`. The harness-facing description is `framework/HARNESS_CONTRACT.md`.

## Privacy gate

`.github/workflows/privacy-gate.yml` is a reusable workflow. Your data repository calls it (the starter sets this up): a pull request passes only when an independent agent has recorded an approving privacy verdict for the exact head commit. The gate always runs from the default branch, so the caller must trigger it on `pull_request_target` and `issue_comment`, and it never checks out or runs pull-request code. See `framework/tools/privacy_gate.py` and `framework/checklists/PRIVACY-REVIEW.md`.

## Checks for a data repository

`.github/workflows/data-checks.yml` is a reusable workflow that the starter's `ci` job calls. It runs the kit's tests, the graph check, the sensitive-category policy check, the recall eval, the store contract check and the integrity manifest check against your data.

## Layout

| Path | What |
|---|---|
| `framework/` | Tools, tests, schema, design docs, checklists, adapters. Generic; never put a name or personal value here |
| `starter/`, `copier.yml` | The Copier template that creates your private data repository |
| `.github/workflows/privacy-gate.yml` | Reusable privacy gate for data repositories |
| `.github/workflows/data-checks.yml`, `.github/workflows/store-contract.yml` | Reusable checks for data repositories and for bring-your-own stores |
| `contracts.json` | The memory-store contract version this kit provides |
| `scripts/` | Checks for the kit itself: `scrub_check.py` (hidden characters, email and phone shapes) and `starter_check.py` (renders the starter and runs the tools against it) |
| `data/`, `memory.config.json` | The synthetic example |
| `AGENTS.md`, `CLAUDE.md` | For agents working on the kit itself |

Importing another assistant's memory: `framework/IMPORT_MERGE.md` and `framework/tools/takeout.py`. Search: `framework/docs/SEARCH.md`. Recall eval: `framework/docs/MEMEVAL.md`. Sensitive categories: `framework/docs/SENSITIVE-CATEGORIES.md`.

## Development

Run these from the root of this repository; all must pass (the same list is in [AGENTS.md](AGENTS.md)):

```bash
python3 -m unittest discover -s framework/tests
python3 framework/tools/graphlib.py check
python3 framework/tools/sensitive_policy.py check
python3 framework/tools/memeval.py --max-leaks 0
python3 scripts/scrub_check.py
```

`python3 scripts/starter_check.py --vcs-ref HEAD` renders the starter with Copier and runs the tools against the result. It needs `copier` on `PATH` and renders from a committed tree, so CI runs it on every pull request.

Clone-only: outside pull requests are not accepted (see [CONTRIBUTING.md](CONTRIBUTING.md)). Licensed under Apache 2.0.
