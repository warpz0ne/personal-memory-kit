# Personal memory (private)

**Keep this repository PRIVATE.** It will hold personal data.

It holds only your data (`data/`) and `memory.config.json`. The framework (rules, schema, tools) is the pinned submodule `.kit/memory` ([personal-memory-kit](https://github.com/warpz0ne/personal-memory-kit)).

```bash
git submodule update --init                              # after cloning
python3 .kit/memory/framework/tools/graphlib.py check    # validate the data
python3 .kit/memory/framework/tools/search.py query "..."
```

Point your assistant at `AGENTS.md` (Claude Code reads `CLAUDE.md`, Gemini CLI uses `.gemini/settings.json`). To update the kit, bump the submodule to a newer tag (Dependabot opens the pull request weekly). What to capture and what never to: see the kit's README.
