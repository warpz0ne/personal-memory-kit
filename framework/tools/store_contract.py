#!/usr/bin/env python3
"""Check a memory store against the memory-store contract (stdlib only).

  python3 framework/tools/store_contract.py check [--root DIR] [--probe QUERY]

Reads memory-store.yml at the root of a memory store and validates it against framework/MEMORY_STORE_CONTRACT.md.
With --probe the declared search command is run once (no shell, working directory = root, 60 second limit) with
the query appended; only the exit code and the number of output lines are printed, never the output text.
Exit codes: 0 ok, 1 contract failure, 2 usage error.

memory-store.yml uses a small YAML subset: top-level key: value lines, scalars (true, false, integers, bare or
quoted strings), one-line lists [a, b], and # comments.
"""
import argparse, json, os, shlex, subprocess, sys

STORE_FILE = "memory-store.yml"
KIT_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MERGE_POLICIES = ("cautious", "auto_on_green")
REQUIRED_CHECKS = ("ci", "privacy-review")
REQUIRED_GATE_PATHS = (".kit/**", ".github/**", "memory-store.yml")

class ParseError(ValueError):
    pass

def _strip_comment(line):
    quote = None
    for i, ch in enumerate(line):
        if quote:
            if ch == quote: quote = None
        elif ch in "\"'": quote = ch
        elif ch == "#" and (i == 0 or line[i - 1] in " \t"): return line[:i]
    return line

def _scalar(text):
    text = text.strip()
    if len(text) >= 2 and text[0] == text[-1] and text[0] in "\"'": return text[1:-1]
    if text == "true": return True
    if text == "false": return False
    if text.lstrip("-").isdigit(): return int(text)
    return text

def _split_items(inner):
    items, cur, quote = [], "", None
    for ch in inner:
        if quote:
            cur += ch
            if ch == quote: quote = None
        elif ch in "\"'": quote = ch; cur += ch
        elif ch == ",": items.append(cur); cur = ""
        else: cur += ch
    items.append(cur)
    return [_scalar(x) for x in items if x.strip()]

def parse(text):
    """Parse the restricted YAML subset into a dict. Raises ParseError with the line number."""
    out = {}
    for n, raw in enumerate(text.splitlines(), 1):
        line = _strip_comment(raw).rstrip()
        if not line.strip(): continue
        if line[0] in " \t": raise ParseError(f"line {n}: indentation is not supported")
        if ":" not in line: raise ParseError(f"line {n}: expected key: value")
        key, _, value = line.partition(":")
        key, value = key.strip(), value.strip()
        if not key: raise ParseError(f"line {n}: empty key")
        if key in out: raise ParseError(f"line {n}: duplicate key {key}")
        if value.startswith("["):
            if not value.endswith("]"): raise ParseError(f"line {n}: list must close on the same line")
            out[key] = _split_items(value[1:-1])
        else:
            out[key] = _scalar(value)
    return out

# The memory_store contract this framework implements. contracts.json at the kit
# root must say the same; tests/test_store_contract.py checks that when it exists.
MEMORY_STORE_CONTRACT = "1.0"

def kit_contract():
    """(major, minor) of this kit's memory_store contract."""
    major, _, minor = MEMORY_STORE_CONTRACT.partition(".")
    return int(major), int(minor or 0)

def validate(cfg):
    """Return (errors, warnings) for a parsed memory-store.yml."""
    errors, warnings = [], []
    major, minor = kit_contract()
    if cfg.get("contract") != major:
        errors.append(f"contract must be {major} (this kit provides memory_store {major}.{minor}), found {cfg.get('contract')!r}")
    seen = cfg.get("contract_minor_seen")
    if isinstance(seen, int) and not isinstance(seen, bool) and seen < minor:
        warnings.append(f"the kit provides memory_store {major}.{minor} but this store has seen minor {seen}; read the release notes")
    if cfg.get("write") != "pull_request": errors.append("write must be pull_request")
    checks = cfg.get("required_checks")
    if not isinstance(checks, list): errors.append("required_checks must be a list such as [ci, privacy-review]")
    else:
        errors += [f"required_checks must include {c}" for c in REQUIRED_CHECKS if c not in checks]
    if cfg.get("merge") not in MERGE_POLICIES: errors.append("merge must be cautious or auto_on_green")
    gates = cfg.get("gate_paths")
    if not isinstance(gates, list): errors.append("gate_paths must be a list")
    else:
        errors += [f"gate_paths must include {p}" for p in REQUIRED_GATE_PATHS if p not in gates]
    search = cfg.get("search")
    if not isinstance(search, str) or not search.strip(): errors.append("search must be a non-empty command")
    else:
        try: split = shlex.split(search)
        except ValueError as e: errors.append(f"search cannot be split into words: {e}"); split = ["x"]
        if not split: errors.append("search must be a non-empty command")
    return errors, warnings

def probe(root, search, query):
    """Run the search command once. Returns (exit_code, line_count); output text is never kept or shown."""
    r = subprocess.run(shlex.split(search) + [query], cwd=root, capture_output=True, timeout=60)
    return r.returncode, len(r.stdout.splitlines())

def cmd_check(args):
    root = os.path.abspath(args.root)
    path = os.path.join(root, STORE_FILE)
    if not os.path.isfile(path):
        print(f"FAIL: {STORE_FILE} not found in {root}"); return 1
    try:
        with open(path, encoding="utf-8") as f: cfg = parse(f.read())
    except (ParseError, UnicodeDecodeError) as e:
        print(f"FAIL: {STORE_FILE}: {e}"); return 1
    errors, warnings = validate(cfg)
    for w in warnings: print(f"::warning::{w}")
    for e in errors: print(f"FAIL: {e}")
    if errors: return 1
    if args.probe is not None:
        try: code, lines = probe(root, cfg["search"], args.probe)
        except subprocess.TimeoutExpired: print("FAIL: search probe timed out after 60 seconds"); return 1
        except OSError as e: print(f"FAIL: search probe could not start: {e.__class__.__name__}"); return 1
        print(f"probe: exit code {code}, {lines} lines")
        if code != 0: print("FAIL: search probe must exit 0"); return 1
    print("store_contract: ok")
    return 0

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd")
    c = sub.add_parser("check", help="validate memory-store.yml")
    c.add_argument("--root", default=".")
    c.add_argument("--probe", default=None, metavar="QUERY")
    try: args = ap.parse_args(argv)
    except SystemExit as e: return 2 if e.code else 0
    if args.cmd != "check": ap.print_usage(sys.stderr); return 2
    return cmd_check(args)

if __name__ == "__main__":
    sys.exit(main())
