# HARNESS_CONTRACT.md — Integration Contract

**Version:** 3.0.0 (`memory-store.yml` is now the discovery root; the kit lives at `.kit/memory` in a data repository; one merge policy section; the store contract itself is in `MEMORY_STORE_CONTRACT.md`)  
**Status:** independent privacy review required before activation

This is the minimal integration contract between a memory store built on this framework and any generic harness built separately. It contains **no personal data**. The generic harness does not need to know the owner's name, family data, or any fact values, only these paths, commands, and invariants. Which repository, which branch and what is still open for one owner is recorded in the data layer (`docs/DEPLOYMENT.md` there).

---

## Discovery

A generic harness that has been granted **read access to the memory store** discovers the contract by reading these files, in this order:

```
memory-store.yml                ← discovery root: contract version, search command, write mode, required checks, merge policy, gate paths
memory.config.json              ← where the data directory is and what its files are called
.memory-manifest.json           ← machine-readable paths and commands of this layout
MANIFEST.sha256                 ← integrity checksums of the store's own files
framework/HARNESS_CONTRACT.md   ← this file (found under the framework directory, see below)
```

The file `memory-store.yml` is the discovery root. Its rules are in `MEMORY_STORE_CONTRACT.md`. A harness must read the `contract` key first and must stop when the major version is one it does not support.

Discovery and the health check apply only to memory stores: data repositories rendered from the starter, and bring-your-own stores that meet `MEMORY_STORE_CONTRACT.md`. A harness tells the two kinds of repository it may meet apart by looking for the directory `.kit/memory/framework`.

- **A data repository made from the starter.** The directory `.kit/memory/framework` exists, because the kit is pinned as a submodule at `.kit/memory`. The tools are at `.kit/memory/framework/tools/...`. The files `memory-store.yml`, `memory.config.json`, `MANIFEST.sha256` and `.memory-manifest.json` are at the root of the data repository, together with the data directory.
- **The standalone kit.** The directory `.kit/memory/framework` does not exist, and `framework/` is at the root. The standalone kit is not a memory store. It has no `memory-store.yml` and no `.memory-manifest.json`, so a harness must not run discovery or the `store_contract.py` health check against it, and must not treat it as a store. It holds the framework, the tools at `framework/tools/...`, the starter, and synthetic example data with `memory.config.json` at the root. Its own checks are the framework tests, `python3 framework/tools/graphlib.py check` and `python3 scripts/starter_check.py`.

The commands below write the framework directory as `$FW`. Set `FW=.kit/memory/framework` in a memory store. In the standalone kit, `FW=framework` serves only for the tests and tools that are not about the store contract.

No other files need to be read by the generic harness. All personal content files are loaded at runtime only inside authorized sessions.

---

## Prerequisites

| Requirement | Version | Notes |
|-------------|---------|-------|
| Python | ≥ 3.9 | stdlib only; no pip install needed for core tools |
| git | any | read access to the private repository |
| `PERSONAL_MEMORY_REPO_PATH` env var | — | Local clone path of the private repository |
| `MEMORY_ROOT` env var | optional | Overrides where `$FW/tools/config.py` looks for `memory.config.json` |

No external services, CI artifact uploads, or dependency installs are required. All tools in `framework/tools/` use Python stdlib only.

---

## Integration commands (single-command orchestration)

All commands run from the root of a memory store, with `FW` set as described under Discovery. The `store_contract.py` lines apply to memory stores only, not to the standalone kit. Data paths are never typed: the tools resolve them through `memory.config.json`.

### 1. Health check (no personal data emitted)

```bash
cd $PERSONAL_MEMORY_REPO_PATH
python3 -m unittest discover -s $FW/tests -v          # all tests must pass
python3 $FW/tools/graphlib.py check                   # graph and deadlines validate
sha256sum -c MANIFEST.sha256                          # all checksums must match
python3 $FW/tools/store_contract.py check --root . --probe example   # memory-store.yml meets the contract
```

### 2. Import memory from another provider

```bash
# Input:  <provider>-export-YYYY-MM.jsonl  (normalized to the fact-store schema)
# Output: fact store updated in place; conflicts appended to the conflicts file (durable, tracked)
#         AND written to conflicts-pending.json (machine-readable, also tracked)
python3 $FW/tools/memlib.py merge <provider>-export-YYYY-MM.jsonl <origin-label>
python3 $FW/tools/update_manifest.py
python3 -m unittest discover -s $FW/tests
# Then commit the fact store, the conflicts files and MANIFEST.sha256 on a branch and open a pull request
```

### 3. Regenerate integrity manifest

```bash
python3 $FW/tools/update_manifest.py     # leaves out the pinned kit (.kit/) and submodule entries
sha256sum -c MANIFEST.sha256
```

### 4. Tombstone a record (owner-directed deletion)

```bash
python3 $FW/tools/memlib.py tombstone <pm-id> '<reason>' <YYYY-MM-DD>
python3 $FW/tools/update_manifest.py
```

### 5. Revoke all records from a source origin

```bash
python3 $FW/tools/memlib.py revoke <origin-label> <YYYY-MM-DD>
python3 $FW/tools/update_manifest.py
```

### 6. Supersede a record (a newer fact replaces an older one)

```bash
python3 $FW/tools/memlib.py supersede <old pm-id> <new pm-id>     # old: status superseded, valid_to closed
python3 $FW/tools/update_manifest.py
```

### 7. Look facts up (instead of loading the fact store whole)

```bash
python3 $FW/tools/search.py query "<words>" [--as-of YYYY-MM-DD] [--max-tier N] [--json]
```

This is the command that `memory-store.yml` declares as `search`; a harness should run the declared command rather than assume this one. `python3 $FW/tools/memory.py search "<words>" ...` is an equivalent thin wrapper (same flags and exit codes).

### 8. Weekly and per-PR quality checks

```bash
python3 $FW/tools/stale_report.py              # data/reports/STALE.md: ids and counts only
python3 $FW/tools/memeval.py --max-leaks 0     # recall eval on the private question set
python3 $FW/tools/sensitive_policy.py check    # the sensitive-category policy table
python3 $FW/tools/store_contract.py check --root . [--probe "<query>"]   # the memory-store contract
```

---

## Merging into the memory store

Every change to the store is a pull request, and a harness never pushes to the default branch. The merge policy is the `merge` key of `memory-store.yml`, and the full rules are in `MEMORY_STORE_CONTRACT.md`.

The public default is `cautious`. A pull request merges only with the owner's approval, a green `privacy-review` on the exact head commit, and a green `ci`.

An owner may set `merge: auto_on_green` in their own store. GitHub auto-merge, together with a ruleset that requires `ci` and `privacy-review`, then merges record changes. The ruleset also requires review from code owners, and `.github/CODEOWNERS` gives the owner the gate paths, so a change to `.kit/**`, `.github/**` or `memory-store.yml` still needs the owner's approval.

The harness or agent that built a pull request never merges its own pull request, under either policy.

---

## Invariants (all harness integrations must enforce)

| # | Invariant | Enforcement |
|---|-----------|------------|
| I1 | `grants_authority` is **always `false`** on every imported record | `memlib.merge()` hard-sets this |
| I2 | Tombstoned records are **never resurrected** | `merge()` skips reimport of tombstoned ids |
| I3 | Same `subject_key` + different `text` → `conflict-pending` + decision card; **existing record never silently overwritten** | `merge()` sets status, caller must escalate |
| I4 | `excerpt-nonauthoritative` records are **never promoted** to authoritative status by merge | `merge()` preserves incoming status; `factcheck.py` rejects a truncated record with any other status |
| I4a | Every imported record passes the shared fact checks (values, id, rule 5 secrets; while `privacy_filter` is on, also the privacy-filter identifiers, rule 6 estate and tier 3 contents, for new records only) | `merge()` and `intake.py apply` call `tools/factcheck.py`; one failure rejects the batch |
| I5 | No personal data (names, birthdates, financials, contact refs) is embedded in this contract, in any file under `framework/`, or in generic harness/template repos | Architectural: harness reads only paths/commands; `tests/test_framework_guard.py` |
| I6 | `MANIFEST.sha256` is regenerated after every content change | `update_manifest.py` must be run before commit |
| I7 | All tests pass before any PR merge | CI or manual: `python3 -m unittest discover -s $FW/tests` |
| I8 | The search index is derived and **never committed**; tombstoned and revoked records are never indexed | `search.py` writes a self-ignoring index directory and skips dead records; `FACTS.jsonl` stays the source of truth |
| I9 | Supersession closes, never deletes: the old record keeps its text, gets `status: superseded`, `superseded_by` and a closed `valid_to` | `memlib.supersede()`; `factcheck.py` allows `superseded_by` only on superseded records |

---

## File paths contract (stable; do not rename without bumping contract version)

`<data>` is the `data_dir` of `memory.config.json`. Paths that start with `framework/` are under `.kit/memory/` in a data repository.

| Path | Role | Contains personal data? |
|------|------|------------------------|
| `memory-store.yml` | Discovery root: the memory-store contract file | No |
| `.memory-manifest.json` | Machine-readable paths and commands of the layout | No |
| `framework/MEMORY_STORE_CONTRACT.md` | The memory-store contract | No |
| `framework/tools/store_contract.py` | Checks `memory-store.yml` against the contract | No |
| `memory.config.json` | Data location and file names; guard extras | Minimal (names the guard must block) |
| `AGENTS.md` | Thin pointer: rules by number, load order | No |
| `CLAUDE.md` | Claude adapter | No |
| `MANIFEST.sha256` | Integrity checksums | No |
| `framework/HARNESS_CONTRACT.md` | This file | No |
| `framework/AGENTS-BASE.md` | Agent rules & schema ref | No |
| `framework/SCHEMA.md` | Full field schema | No |
| `framework/IMPORT_MERGE.md` | Human-readable merge guide | No |
| `framework/checklists/PRIVACY-REVIEW.md` | Reviewer checklist for every PR | No |
| `framework/tools/config.py` | Resolves data paths | No |
| `framework/tools/memlib.py` | Merge library and CLI | No |
| `framework/tools/factcheck.py` | Shared fact-record validation | No |
| `framework/tools/graphlib.py`, `framework/tools/intake.py` | Graph validation; candidate intake | No |
| `framework/tools/update_manifest.py` | Manifest regeneration | No |
| `framework/tools/search.py`, `framework/tools/memeval.py` | Fact search over a derived index; recall eval | No |
| `framework/tools/classify.py`, `framework/tools/backfill.py`, `framework/tools/stale_report.py`, `framework/tools/sensitive_policy.py` | Memory class and tier defaults; backfill proposals; stale report; policy validator | No |
| `.memory-index/` | Derived search index (never committed; rebuildable) | **Yes, derived: never commit or copy** |
| `<data>/SENSITIVE_POLICY.json` | The owner's sensitive-category policy | **Yes** |
| `<data>/eval/QUESTIONS.jsonl` | The owner's private eval questions | **Yes** |
| `framework/tests/` | Regression suite, framework guard, data checks | No |
| `framework/adapters/openai.md`, `framework/adapters/grok.md` | Provider adapters | No |
| `<data>/OWNER.md` | Owner-specific rules and dated records | **Yes** |
| `<data>/FACTS.jsonl` | Machine-readable records | **Yes — load in authorized session only** |
| `<data>/PROFILE.md` | Curated profile | **Yes** |
| `<data>/FAMILY.md` | Family/household facts | **Yes** |
| `<data>/HEALTH_INDEX.md` | Health, insurance and benefits index (load only for those tasks) | **Yes** |
| `<data>/PROCESSES.md` | Delegation/routing rules | **Yes** |
| `<data>/CONFLICTS.md` | Conflict register | **Yes** |
| `<data>/COVERAGE.md` | Export gaps inventory | **Yes** |
| `<data>/graph/`, `<data>/DEADLINES.jsonl`, `<data>/decisions/`, `<data>/DOCUMENT_INDEX.*`, `<data>/reports/`, `<data>/docs/` | Graph, deadlines, decision journal, document index, reports, deployment notes | **Yes** |

---

## Decision card protocol (conflict escalation)

When `merge()` returns a non-empty `conflicts` list, the harness must NOT resolve conflicts automatically. Each conflict must be presented to the owner as a decision card using the format in `framework/AGENTS-BASE.md`. Format summary:

```
**[subject_key]: conflict between two sources**
✅ Option A: <existing text> (id: <pm-id>, source: <origin>, date: <date>)
📝 Option B: <incoming text> (id: <pm-id>, source: <origin>)
🟡 Recommendation: keep newer / keep older / merge manually
🔎 Context: <one line>
```

The owner's response updates the record status from `conflict-pending` to the chosen value and tombstones the rejected record.

---

## Schema version

`schema_version: "1.1"` (1.1 added optional fact fields: valid time, `superseded_by`, `confidence`, `review_by`, `gap`, `memory_class`) — see `framework/SCHEMA.md` for the full field definitions. The field name `memory_class` is stable since v0.3.0 and will not be renamed. Increment the minor version for additive field changes; increment the major version for breaking changes to `id` derivation, status values, or merge invariants.

---

## What the generic harness must NOT do

- Read or cache the family file, the fact store, or the profile into a generic template or product repo.
- Resolve `conflict-pending` records without owner input.
- Assume `authority-claim-historical` records grant any current permission.
- Perform dependency installs, external fetches, or service enrollments on behalf of the repository.

---

## The harness side

How a harness discovers and clones a store, presents decision cards to the owner and handles the authorized-session boundary is documented in the agent-harness repository, in `docs/owner-memory-contract.md` at the harness release that matches this contract (v0.5.0 or later).

---

## Known gaps / TODOs (generic; owner-specific gaps are in the data layer)

<!-- TODO: Per-provider export normalization scripts. Adapters in adapters/ describe the manual steps; automation is not built. -->
<!-- TODO: Conflict UI — the conflicts-pending.json format is defined here but the card renderer lives in the generic harness. -->
