# Personal memory (private)

**Keep this repository PRIVATE.** It will hold personal data.

It holds only your data (`data/`), `memory.config.json` and a few small files that describe the store. The framework (rules, schema, tools) is the pinned submodule `.kit/memory` ([personal-memory-kit](https://github.com/warpz0ne/personal-memory-kit)).

```bash
git submodule update --init                              # after cloning
python3 .kit/memory/framework/tools/graphlib.py check    # validate the data
python3 .kit/memory/framework/tools/search.py query "..."
python3 .kit/memory/framework/tools/store_contract.py check --root . --probe example
```

## The store file and how changes merge

`memory-store.yml` is the memory-store contract file. It names the search command, states that every change is a pull request, lists the required checks (`ci` and `privacy-review`), sets the merge policy and lists the gate files. A harness reads this file to learn how to use the store.

The merge policy is `cautious` (the owner approves every pull request) or `auto_on_green` (a pull request merges once `ci` and `privacy-review` are green). The gate files are `.kit/`, `.github/` and `memory-store.yml`. A change to any of them always needs the approval of the owner named in `.github/CODEOWNERS`, whatever the policy is. Under `cautious`, `.github/CODEOWNERS` also gives the owner every other path (the line `* <owner>`), so the ruleset makes the owner approve every pull request. Under `auto_on_green` it lists only the gate paths. If you change `merge` in `memory-store.yml`, change `.github/CODEOWNERS` to match (add or remove the `*` line). To enforce this on GitHub, create a ruleset on `main` that requires a pull request, the `ci` and `privacy-review` status checks, and review from code owners. For `auto_on_green`, also enable auto-merge on the repository.

Point your assistant at `AGENTS.md` (Claude Code reads `CLAUDE.md`, Gemini CLI uses `.gemini/settings.json`). To update the kit, bump the submodule to a newer tag (Dependabot opens the pull request weekly; it follows the kit's `stable` branch, which moves only to release tags). What to capture and what never to: see the kit's README.
