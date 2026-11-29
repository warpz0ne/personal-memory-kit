# MEMORY_STORE_CONTRACT.md: the memory-store contract

**Version:** 1.0 (recorded in `contracts.json` at the root of this kit as `memory_store`)

This document says what a repository must provide to be a memory store that a harness can use. It holds no personal data. The kit's own starter produces a repository that meets it. A repository that does not use the starter can still be a memory store by meeting the same rules and proving it with the kit's check.

## What is and is not a memory store

The standalone kit repository, which holds the framework, the synthetic example data and the starter, is not a memory store. It has no `memory-store.yml` and no `.memory-manifest.json`, and it does not need them. Discovery and the health check apply only to data repositories rendered from the starter and to bring-your-own stores that meet this contract.

## What a store must provide

A store has a file named `memory-store.yml` at its root. A harness reads this file first and needs nothing else to learn how the store works. The file uses a small subset of YAML: top-level `key: value` lines, scalar values, one-line lists written as `[a, b]`, and `#` comments. It must contain these keys.

- `contract` is the contract major version the store supports. In this version it must be `1`.
- `search` is a command that takes a query as its last argument, prints results, and exits with code 0. The harness runs it from the root of the store, without a shell, and appends the query as one final argument.
- `write` must be `pull_request`. This is the only value allowed in contract 1. It means that every change to the store arrives as a pull request and nothing is pushed directly to the default branch.
- `required_checks` is the list of checks that must be green before a change merges. It must include both `ci` and `privacy-review`.
- `merge` is the merge policy, either `cautious` or `auto_on_green`.
- `gate_paths` is the list of paths whose changes always need the owner's approval. It must include `.kit/**`, `.github/**` and `memory-store.yml`.

A store may add other keys, such as `contract_minor_seen`. The check ignores keys it does not know.

Here is an example.

```yaml
contract: 1
search: python3 .kit/memory/framework/tools/search.py query
write: pull_request
required_checks: [ci, privacy-review]
merge: cautious
gate_paths: [.kit/**, .github/**, memory-store.yml]
```

## Merge policies

The policy `cautious` is the public default. A change merges only with the owner's approval, a green `privacy-review` on the exact head commit, and a green `ci`.

The policy `auto_on_green` is an option that an owner sets in their own store. A change then merges by GitHub auto-merge as soon as `ci` and `privacy-review` are green, and a ruleset on the default branch requires both checks. The owner's approval is no longer needed for record changes.

The kit never merges its own pull requests under either policy. The party that wrote a change must not approve or merge it.

## The gate-paths floor

The three paths `.kit/**`, `.github/**` and `memory-store.yml` are the floor of `gate_paths`. A store may list more paths but never fewer. A change to a gate path always needs the owner's approval, even under `auto_on_green`. The owner is named in `.github/CODEOWNERS`, and the default branch ruleset must turn on the requirement for code owner review. Under `auto_on_green` that file owns exactly the gate paths. Under `cautious` it also owns every path with a line `* <owner>` placed before the gate paths, so that the owner approves every pull request. This keeps the owner in control of the rules, the workflows and the pinned kit, which are the files that decide what can merge.

## Proving compliance for a bring-your-own store

A store that does not use the kit's starter proves compliance in its own repository. It calls the reusable workflow in this kit.

```yaml
jobs:
  store-contract:
    uses: <kit-owner>/personal-memory-kit/.github/workflows/store-contract.yml@v1.1.1
```

The workflow checks out the store and this kit, and runs `python3 framework/tools/store_contract.py check --root . --probe example`. The check fails when `memory-store.yml` is missing or breaks any rule above, and when the search command, run with the probe query, does not exit with code 0. The probe prints only the exit code and the number of output lines, never the output itself. The check exits with 0 when the store complies, 1 when it does not, and 2 on a usage error. A harness may run the same command locally before it trusts a store.

## Versioning

The contract has a major and a minor version, written `1.0` in `contracts.json`. A consumer, such as a store or a harness, declares the major version it supports with `contract: 1` and may record the minor version it has read with `contract_minor_seen: 0`.

The check fails when the major version of the store differs from the major version of the kit. It prints a GitHub warning line that starts with `::warning::` when the kit's minor version is newer than `contract_minor_seen`. A minor change only adds optional things. A major change may break existing stores.

Every release whose `contracts.json` changed carries a line that starts with "Contract change" in its entry in `CHANGELOG.md`.
