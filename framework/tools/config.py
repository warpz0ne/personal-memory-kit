"""Where the data lives (stdlib only). The ONLY place the framework learns about the data layer.

The framework (tools, tests, schema, docs) holds no personal values. Everything owner-specific sits in a
data directory, and one small JSON file, memory.config.json, says where that directory is and what the
files in it are called. Every tool resolves its paths through this module; none hard-codes a data path.

Lookup order for the repository root (the directory that holds memory.config.json):
  1. the MEMORY_ROOT environment variable, if set;
  2. the nearest directory at or above the current working directory that holds memory.config.json and is not
     inside the kit itself (so `python3 .kit/memory/framework/tools/X.py`, run from the root of a data repository
     that pins this kit as a submodule, finds that data repository); the search stops at the filesystem root;
  3. the framework directory itself (standalone framework checkout);
  4. its parent (framework/ inside the kit: the kit's own synthetic example data);
  5. otherwise the framework directory, with the defaults below (an empty data directory is valid).

memory.config.json fields (all optional; defaults in DEFAULTS):
  data_dir               directory of the data layer, relative to the root
  owner_label            how documents and messages refer to the person the memory is about
  files                  names of the data files, relative to data_dir (keys in DEFAULTS["files"])
  pointer_files          root-relative files that must point at the ethos section and not copy it
  root_entry_points      false: the root AGENTS.md is not a memory entry point, so the guard test skips its checks
  generic_root_files    root-relative files outside the framework that the guard test scans as well
  privacy_filter         "off" (the default) or "on". Off: what the owner chooses to save is stored as given, and only
                         secrets are refused (docs/PRIVACY-FILTER.md). On: new writes through intake and merge also
                         refuse the privacy-filter content; records already stored are never rewritten or re-checked
  allowed_email_literals no longer read (the store-wide raw-email check is gone); kept so older configs stay valid
  private_tokens_extra   extra names the framework guard test must never find in a framework file
  manifest               name of the checksum file, relative to the root
  search_index           the derived search index, relative to the root (rebuildable; never committed)
  search                 {"embeddings": {"enabled": false, "module": null}}: optional local embeddings hook
                         (tools/search.py); off by default, and the framework never calls a network service
  stale_after_days       age limits by memory class for the stale report (tools/stale_report.py)

CLI:  python3 framework/tools/config.py        print the resolved root, data directory and file paths
"""
import json, os, sys

FRAMEWORK_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG_NAME = "memory.config.json"
DEFAULTS = {
    "data_dir": "data",
    "owner_label": "the owner",
    "files": {
        "facts": "FACTS.jsonl",
        "document_index": "DOCUMENT_INDEX.jsonl",
        "nodes": "graph/NODES.jsonl",
        "edges": "graph/EDGES.jsonl",
        "deadlines": "DEADLINES.jsonl",
        "journal": "decisions/JOURNAL.jsonl",
        "conflicts": "CONFLICTS.md",
        "conflicts_pending": "conflicts-pending.json",
        "family": "FAMILY.md",
        "owner_rules": "OWNER.md",
        "inbox_triage": "INBOX_TRIAGE.json",
        "scan_acknowledged": "SCAN-ACKNOWLEDGED.jsonl",
        "sensitive_policy": "SENSITIVE_POLICY.json",
        "eval_questions": "eval/QUESTIONS.jsonl",
    },
    "privacy_filter": "off",
    "pointer_files": [],
    "generic_root_files": [],
    "allowed_email_literals": [],
    "private_tokens_extra": [],
    "manifest": "MANIFEST.sha256",
    "search_index": ".memory-index/search.sqlite",
    "search": {"embeddings": {"enabled": False, "module": None}},
    "stale_after_days": {"semantic": 365, "rule": 365},
}

def _kit_dir():
    """The kit root: the parent of framework/ when it holds the example config, else the framework directory."""
    parent = os.path.dirname(FRAMEWORK_DIR)
    if os.path.basename(FRAMEWORK_DIR) == "framework" and os.path.isfile(os.path.join(parent, CONFIG_NAME)): return parent
    return FRAMEWORK_DIR

def _inside_kit(d):
    """True when directory d is the kit root or lies under it (symbolic links resolved)."""
    kit = os.path.realpath(_kit_dir())
    d = os.path.realpath(d)
    return d == kit or d.startswith(kit + os.sep)

def _from_cwd():
    """Nearest directory at or above the working directory with memory.config.json, outside the kit; else None."""
    try: d = os.path.abspath(os.getcwd())
    except OSError: return None
    while True:
        if os.path.isfile(os.path.join(d, CONFIG_NAME)) and not _inside_kit(d): return d
        up = os.path.dirname(d)
        if up == d: return None
        d = up

def root():
    """The repository root: where memory.config.json is, or the framework directory when there is none."""
    env = os.environ.get("MEMORY_ROOT")
    if env: return os.path.abspath(env)
    found = _from_cwd()
    if found: return found
    for cand in (FRAMEWORK_DIR, os.path.dirname(FRAMEWORK_DIR)):
        if os.path.isfile(os.path.join(cand, CONFIG_NAME)): return cand
    return FRAMEWORK_DIR

def load_config():
    """DEFAULTS overlaid with memory.config.json (if present). Unknown keys are kept; "files" merges key by key."""
    cfg = json.loads(json.dumps(DEFAULTS))
    p = os.path.join(root(), CONFIG_NAME)
    if os.path.isfile(p):
        with open(p, encoding="utf-8") as f: user = json.load(f)
        if not isinstance(user, dict): raise ValueError(f"{CONFIG_NAME} must hold a JSON object")
        for k, v in user.items():
            if k in ("files", "stale_after_days") and isinstance(v, dict): cfg[k].update(v)
            else: cfg[k] = v
    return cfg

PRIVACY_FILTER_VALUES = ("off", "on")

def privacy_filter(cfg=None):
    """True when the privacy filter is on for new writes (docs/PRIVACY-FILTER.md). Absent means "off". Any value other
    than "off" or "on" is an error, so a typo never silently picks a mode."""
    cfg = cfg or load_config()
    v = cfg.get("privacy_filter", "off")
    if v not in PRIVACY_FILTER_VALUES:
        raise ValueError(f'{CONFIG_NAME}: privacy_filter must be "off" or "on", not {v!r}')
    return v == "on"

def data_dir(cfg=None):
    """Absolute, normalised path of the configured data directory (data_dir resolved against the root)."""
    cfg = cfg or load_config()
    return os.path.normpath(os.path.join(root(), cfg["data_dir"]))

def has_data(cfg=None):
    """True when the configured data directory exists and holds at least one file."""
    d = data_dir(cfg)
    return os.path.isdir(d) and any(fs for _, _, fs in os.walk(d))

def path(key, cfg=None):
    """Absolute path of a named data file (a key of files)."""
    cfg = cfg or load_config()
    return os.path.join(data_dir(cfg), cfg["files"][key])

def rel(key, cfg=None):
    """The same path relative to the root, for messages."""
    return os.path.relpath(path(key, cfg), root())

def paths(cfg=None):
    """{key: absolute path} for every named data file in the config's "files" mapping."""
    cfg = cfg or load_config()
    return {k: path(k, cfg) for k in cfg["files"]}

if __name__ == "__main__":
    c = load_config()
    print("root      ", root())
    print("data_dir  ", data_dir(c), "" if has_data(c) else "(empty or absent)")
    print("privacy   ", "filter on (new writes)" if privacy_filter(c) else "filter off (secrets only)")
    for k in sorted(c["files"]): print(f"{k:<18}{rel(k, c)}")
    sys.exit(0)
