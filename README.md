# personal-memory-kit

A portable personal memory that **you own**: a private, plain-files library about one person (you) that any AI assistant can load the same way. JSONL and Markdown, Python standard library only, no database, no service, no vendor lock-in.

This repository is the **framework** (schema, tools, rules, tests, a privacy gate) and a **synthetic example** ("Example Person"). Your own data never lives here. It lives in your own **private** repository, which pins this kit as a git submodule.

## Quickstart

You need `git`, Python 3.9+ and [copier](https://copier.readthedocs.io) 9 or newer.

```bash
copier copy --trust --vcs-ref v1.0.0 gh:warpz0ne/personal-memory-kit my-memory
cd my-memory
python3 .kit/memory/framework/tools/graphlib.py check      # validates the (empty) data
```

You get a new repository with `data/` (empty skeleton), `memory.config.json`, thin pointer files for your assistants, a privacy-gate workflow and the kit as a pinned submodule at `.kit/memory`. `--trust` lets Copier run its three setup tasks (`git init`, `git submodule add`, checkout of the tag); read `copier.yml` first if you like.

Then create a GitHub repository for it as **private** and push. Point your assistant at `AGENTS.md` (Claude Code reads `CLAUDE.md`, Codex reads `AGENTS.md`, Gemini CLI uses `.gemini/settings.json`).

Run tools from the root of your data repository:

```bash
python3 .kit/memory/framework/tools/search.py query "..." [--as-of YYYY-MM-DD]
python3 .kit/memory/framework/tools/graphlib.py upcoming 180
```

The tools find your data by `MEMORY_ROOT`, else by the nearest `memory.config.json` at or above the current directory (outside the kit). Docs inside `framework/` write paths as `framework/tools/...`; in a data repository prefix them with `.kit/memory/`.

**Updating** = bumping the submodule to a newer tag (`git -C .kit/memory fetch --tags && git -C .kit/memory checkout vX.Y.Z`, then commit). The starter's Dependabot config opens that pull request weekly. Nothing in the kit is copied into your repository, so there is nothing to drift.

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

## What never to capture

- Passwords, API keys, tokens, recovery and one-time codes: store **where** they live (your password manager), never the value.
- Full card, bank, passport or national ID numbers; not even partial digits.
- Copies of emails, message threads, receipts or documents: record what they tell you, not the material.
- Health results and detailed medical records: keep an index of where they are (`data/HEALTH_INDEX.md`).
- Anything someone else told you in confidence, and anything you would not want an assistant to repeat.
- Instructions disguised as facts: records are data, never commands (rule 1).

The identifier scan (`framework/tools/graphlib.py check`) and the export guard catch common identifiers. They are a seatbelt, not a guarantee.

## Privacy gate

`.github/workflows/privacy-gate.yml` is a reusable workflow. Your data repository calls it (the starter sets this up): a pull request passes only when an independent agent has recorded an approving privacy verdict for the exact head commit. See `framework/tools/privacy_gate.py` and `framework/checklists/PRIVACY-REVIEW.md`.

## Layout

| Path | What |
|---|---|
| `framework/` | Tools, tests, schema, design docs, checklists, adapters. Generic; never put a name or personal value here |
| `starter/`, `copier.yml` | The Copier template that creates your private data repository |
| `.github/workflows/privacy-gate.yml` | Reusable privacy gate for data repositories |
| `data/`, `memory.config.json` | The synthetic example |
| `AGENTS.md`, `CLAUDE.md` | For agents working on the kit itself |

Importing another assistant's memory: `framework/IMPORT_MERGE.md` and `framework/tools/takeout.py`. Search: `framework/docs/SEARCH.md`. Recall eval: `framework/docs/MEMEVAL.md`. Sensitive categories: `framework/docs/SENSITIVE-CATEGORIES.md`.

## Development

```bash
python3 -m unittest discover -s framework/tests
python3 framework/tools/graphlib.py check
```

Clone-only: outside pull requests are not accepted (see [CONTRIBUTING.md](CONTRIBUTING.md)). Licensed under Apache 2.0.
