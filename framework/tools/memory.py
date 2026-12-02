#!/usr/bin/env python3
"""tools/memory.py: thin user-facing wrapper over tools/search.py.

  memory.py search "<words>" [--as-of YYYY-MM-DD] [--max-tier N] [--category C] [--entity E] [--expand]
                             [--class K] [--include-superseded] [--limit N] [--json]
  memory.py build | status

`search` is `search.py query`; `build` and `status` pass straight through. No index, ranking or filter logic lives here,
and the store is found the way search.py finds it (MEMORY_ROOT, else the nearest memory.config.json outside the kit).
Exit codes are search.py's: 0 ok, 2 on a usage or value error."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import tools.search as search

USAGE = 'usage: memory.py (search "<words>" [options] | build | status)'
ALIASES = {"search": "query", "build": "build", "status": "status"}


def main(argv):
    if len(argv) < 2 or argv[1] not in ALIASES:
        print(USAGE, file=sys.stderr); return 2
    try: return search.main(["memory.py", ALIASES[argv[1]]] + list(argv[2:]))
    except SystemExit as e:                       # argparse: unknown flag or missing query
        return e.code if isinstance(e.code, int) else 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
