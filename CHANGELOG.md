# Changelog

## v1.2.0
The privacy filter becomes opt-in. A store keeps what its owner chooses to save; only secrets are refused always.

- Contract change: none (`memory_store` stays 1.0; `memory-store.yml` is unchanged).
- Default change: new setting `privacy_filter` in `memory.config.json`, `"off"` (the default, also when absent) or `"on"`; any other value is an error. Single source: `framework/docs/PRIVACY-FILTER.md`.
- Secrets are refused always, filter on or off: passwords, PINs, one-time and recovery codes, full card numbers and card security codes, full account and routing numbers named as such, SSN-shaped national identity numbers, API keys and tokens (keyword values, well-known vendor shapes, signed web tokens), URLs carrying a token, and private keys. New labels in `graphlib.FORBIDDEN`: `private-key`, `access-token`, `account-number`; the PIN rule also covers card security, verification, one-time, recovery and backup codes. `graphlib.SECRET_LABELS` names the secret labels.
- With the filter off, intake and merge store emails, phone numbers, addresses, other identifier shapes, estate content and the contents of health and children's records as given. Nothing is masked by any tool. With it on, new writes through `intake.py` and `memlib.py merge` are refused for that content, as before.
- Not retroactive: the store-wide checks (`graphlib.py check`, the data tests and the graph files) scan for secrets only in both modes, so turning the filter on never fails or rewrites a record stored while it was off. Scan acknowledgements are still validated but are no longer reported as unused by the secrets-only scan. `backfill.py` no longer refuses a tier for what a stored text says.
- `sensitive_policy.py check` applies its floors (estate never extracted; health and children index-only, tier 3) only while the filter is on; the tier 3 proactive-use rule and the secret scan of the table apply always.
- Node ids may not hold a run of 5 or more digits (a schema rule now checked directly, since the store-wide scan no longer runs the long-number shape on graph files).
- API: `scan_forbidden`, `scan_record`, `scan_fact` take `privacy=True` (full scan, the default for the framework and export guards); `scan_facts` takes `privacy=False` (store-wide default); `factcheck.validate_fact[s]`, `memlib.merge`/`merge_file`, `intake.validate_candidates`/`apply` and `sensitive_policy.validate` take `privacy=None` (read the config).
- The data test `test_bundle_has_no_raw_emails` is removed; `allowed_email_literals` is no longer read and stays valid in a config.
- Rules and docs: `AGENTS-BASE.md` rules 5, 6 and 11, `SCHEMA.md`, `IMPORT_MERGE.md`, `HARNESS_CONTRACT.md` (I4a), `docs/EXTRACTION-SPEC.md`, `docs/GRAPH-DESIGN.md` (4.1), `docs/SENSITIVE-CATEGORIES.md`, `checklists/ACCOUNT-SIGNUP.md` and `checklists/PRIVACY-REVIEW.md`, whose privacy sections are marked "(filter on)" and apply then to added and changed lines only. Rule 4 (no personal values outside the private repository) and the framework guard are unchanged.
- The privacy-review gate is unchanged: it still needs an independent agent's verdict on the exact head; with the filter off the reviewer checks secrets, authority, evidence, ids, consistency and the framework.
- Starter and examples: `memory.config.json` carries `"privacy_filter": "off"`. Pins move to `v1.2.0`.

Migration notes for an existing data repository: bump the `.kit/memory` submodule to `v1.2.0`, move the workflow pins in `.github/workflows/ci.yml` and `privacy-gate.yml` to `@v1.2.0`, add `"privacy_filter": "off"` (or `"on"` to keep refusing that content on new writes) to `memory.config.json`, and regenerate `MANIFEST.sha256`. No record changes. A store that set `"on"` keeps the old write-time behaviour, but its store-wide check is now secrets-only.

## v1.1.2

- `framework/tools/memory.py`: a thin `memory search` CLI wrapper over `search.py query`.
- The privacy gate reads only `Privacy-verdict` and `Privacy-reviewed-by-agent` fields; other review or test verdict comments neither approve nor block.
- Contract change: none. (This release was tagged without a CHANGELOG entry; recorded here.)

## v1.1.1
A patch for stores that use the kit as a submodule.

- Contract change: none (`memory_store` stays 1.0).
- The framework text no longer names the kit's own GitHub owner. The reusable-workflow example uses `<kit-owner>/personal-memory-kit`, and the harness contract points at the agent-harness document by name. A store whose private-name list includes that owner's handle no longer fails the framework guard and the export test.
- `test_standalone_kit_uses_example_data` skips when the kit sits inside a memory store at `.kit/memory`, where it is not standalone.
- The starter README no longer links the kit by its GitHub owner (the address is in `.gitmodules`), so a store that lists README.md among its generic root files passes the guard.
- Pins move to `v1.1.1`.

Migration: bump the `.kit/memory` submodule to `v1.1.1` and regenerate `MANIFEST.sha256`; nothing else changes.

## v1.1.0

- Contract change: `memory_store` 1.0 is introduced in the new root file `contracts.json`. The contract text is `framework/MEMORY_STORE_CONTRACT.md`. `framework/HARNESS_CONTRACT.md` moves to version 3.0.0.
- New `memory-store.yml` at the root of a memory store. It is the discovery root: contract version, search command, write mode, required checks (`ci` and `privacy-review`), merge policy (`cautious` or `auto_on_green`) and gate paths. New tool `framework/tools/store_contract.py check [--root DIR] [--probe QUERY]` validates it and can probe the search command. It prints only an exit code and a line count for the probe.
- `framework/HARNESS_CONTRACT.md` 3.0.0 is organised around `memory-store.yml`, works in both layouts (a starter data repository with the kit at `.kit/memory`, and the standalone kit), has one section on merging into the memory store, and links to the harness side of the contract.
- Security fix: the privacy gate is now judged from the default branch. The reusable `privacy-gate.yml` checks out the repository's default branch, so a pull request can no longer change the gate or the policy that judges it. Callers must trigger it on `pull_request_target` and `issue_comment`, never `pull_request`. The starter's caller does this and never checks out or runs pull-request code.
- New reusable workflows: `store-contract.yml` (for a bring-your-own store to prove it meets the contract) and `data-checks.yml` (the `ci` job of a data repository: tests, graph, sensitive policy, recall eval, store contract and manifest).
- Starter: new questions `owner_handle` (required, one GitHub user or team and nothing else), `merge_policy` (default `cautious`) and `repo_url`. New rendered files `memory-store.yml`, `.github/CODEOWNERS` (owns the gate paths, and under `cautious` also every path with `* <owner>`), `.memory-manifest.json` and `.github/workflows/ci.yml`. The submodule is added with `git submodule add -b stable`, then checked out at `kit_ref` (default `v1.1.0`), and `MANIFEST.sha256` is generated by a last task. Dependabot also bumps workflow tags.
- The required check is literally named `ci`. A job that calls a reusable workflow is reported as `data-checks / data-checks`, so a ruleset that required `ci` could never be satisfied. The starter's `ci.yml` now has a `data-checks` job that calls the reusable workflow and a final job named `ci` that needs it and fails unless it succeeded (it runs even when `data-checks` fails, because a skipped job would count as passing). `scripts/starter_check.py` asserts this.
- The data repository's CI now runs the declared search command: `data-checks.yml` calls `store_contract.py check --root . --probe example`, as `store-contract.yml` already did.
- The `kit_ref` default of `store-contract.yml` stays equal to the release tag. New test `framework/tests/test_release_consistency.py` fails when that default, the Copier default, the README pins or any workflow pin differs from the version in the newest CHANGELOG heading.
- `framework/HARNESS_CONTRACT.md` links to the harness contract document at the `v1.1.0` tag, not at `main`.
- `framework/tools/update_manifest.py` leaves out submodule entries and everything under `.kit/`.
- The `stable` branch moves only to release tags. Consumers add the kit with `git submodule add -b stable <url> .kit/memory` so that Dependabot opens a bump pull request only when a release lands.

Migration notes for an existing data repository (made with v1.0.0):

1. Bump the submodule at `.kit/memory` to `v1.1.0`, and record `branch = stable` for it in `.gitmodules`.
2. Add `memory-store.yml` (copy the starter's file and choose `merge`), `.github/CODEOWNERS` that owns `/.kit/`, `/.github/` and `/memory-store.yml` (and, under `cautious`, starts with the line `* <owner>`), `.memory-manifest.json` and `.github/workflows/ci.yml` as the starter renders them (a `data-checks` job that calls the reusable workflow, and a final job named `ci` that needs it).
3. Change the privacy-gate caller to trigger on `pull_request_target` (types opened, synchronize, reopened, edited, ready_for_review) and `issue_comment` (created, edited, deleted), with `issues: read` added to its permissions, and point it at `@v1.1.0`.
4. In the repository ruleset for `main`, require the status checks `ci` and `privacy-review`, and turn on review from code owners.
5. Run `python3 .kit/memory/framework/tools/update_manifest.py` and commit `MANIFEST.sha256`. The new manifest no longer lists `.kit/` or `.github/` (workflow files are code-owner gated, and leaving them out lets Dependabot action bumps pass the manifest check).

## v1.0.0

- Split from personal-agent-harness v0.3.5 into its own repository, with the public history of the memory framework carried over.
- Submodule consumption: a private data repository pins this kit at `.kit/memory` and holds only its data, `memory.config.json` and thin pointer files. Tools run as `python3 .kit/memory/framework/tools/X.py`. Updating the kit means bumping the submodule.
- `framework/tools/config.py`: new root lookup step. Order is `MEMORY_ROOT`, then the nearest directory at or above the working directory that holds `memory.config.json` and is outside the kit, then the previous framework-dir and parent behaviour. Tests added.
- New Copier starter (`copier.yml`, `starter/`): creates a private data repository with an empty `data/` skeleton, thin `AGENTS.md`/`CLAUDE.md`, the kit as a submodule, a privacy-gate caller and Dependabot for the submodule.
- New reusable workflow `.github/workflows/privacy-gate.yml` (`workflow_call`) running the privacy-review gate and the sensitive-category policy check.
- CI (`scrub`, `tests`), including a starter render check (`scripts/starter_check.py`); README, AGENTS.md, CLAUDE.md, CONTRIBUTING.md and SECURITY.md rewritten for this repository.
- The synthetic example data stays at the root (`data/`, `memory.config.json`).
