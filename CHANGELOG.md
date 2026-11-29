# Changelog

## v1.0.0

- Split from personal-agent-harness v0.3.5 into its own repository, with the public history of the memory framework carried over.
- Submodule consumption: a private data repository pins this kit at `.kit/memory` and holds only its data, `memory.config.json` and thin pointer files. Tools run as `python3 .kit/memory/framework/tools/X.py`. Updating the kit means bumping the submodule.
- `framework/tools/config.py`: new root lookup step. Order is `MEMORY_ROOT`, then the nearest directory at or above the working directory that holds `memory.config.json` and is outside the kit, then the previous framework-dir and parent behaviour. Tests added.
- New Copier starter (`copier.yml`, `starter/`): creates a private data repository with an empty `data/` skeleton, thin `AGENTS.md`/`CLAUDE.md`, the kit as a submodule, a privacy-gate caller and Dependabot for the submodule.
- New reusable workflow `.github/workflows/privacy-gate.yml` (`workflow_call`) running the privacy-review gate and the sensitive-category policy check.
- CI (`scrub`, `tests`), including a starter render check (`scripts/starter_check.py`); README, AGENTS.md, CLAUDE.md, CONTRIBUTING.md and SECURITY.md rewritten for this repository.
- The synthetic example data stays at the root (`data/`, `memory.config.json`).
