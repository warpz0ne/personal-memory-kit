#!/usr/bin/env python3
"""Render the starter with copier (tasks skipped) into a temp dir and run the kit's tools against it (stdlib only).

  python3 scripts/starter_check.py [--vcs-ref REF]

Needs `copier` on PATH. Checks the files the starter must produce and what they contain, then links this checkout in
as .kit/memory (what the submodule would be) and runs the tools from the rendered repository root: the config lookup
must find the rendered repository, the manifest must regenerate and verify, the memory-store contract check (with a
search probe) must pass, and the framework tests and data checks must pass on the empty skeleton.
"""
import argparse, json, os, re, subprocess, sys, tempfile

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(KIT, "framework"))
import tools.store_contract as store_contract

OWNER = "@example-org"
MUST_EXIST = ["memory.config.json", "AGENTS.md", "CLAUDE.md", ".gitignore", ".gemini/settings.json", "README.md",
              ".github/dependabot.yml", ".github/workflows/privacy-gate.yml", ".github/workflows/ci.yml", ".github/CODEOWNERS",
              "memory-store.yml", ".memory-manifest.json", ".copier-answers.yml",
              "data/OWNER.md", "data/PROCESSES.md", "data/PROFILE.md", "data/FACTS.jsonl", "data/SENSITIVE_POLICY.json"]
GATE_OWNED = ["/.kit/", "/.github/", "/memory-store.yml"]

def run(cmd, cwd, env=None):
    r = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True)
    print("$", " ".join(cmd), "->", r.returncode)
    if r.returncode: print(r.stdout, r.stderr, sep="\n")
    return r

def read(dest, rel):
    with open(os.path.join(dest, rel), encoding="utf-8") as f: return f.read()

def check_rendered(dest, bad):
    bad += [f"missing {p}" for p in MUST_EXIST if not os.path.isfile(os.path.join(dest, p))]
    if bad: return
    if os.path.getsize(os.path.join(dest, "data", "FACTS.jsonl")): bad.append("data/FACTS.jsonl is not empty")
    if json.loads(read(dest, "memory.config.json")).get("owner_label") != "Test Person": bad.append("owner_label not rendered")
    # the refs render as the release tag
    gate = read(dest, ".github/workflows/privacy-gate.yml")
    if "personal-memory-kit/.github/workflows/privacy-gate.yml@v1.1.0" not in gate: bad.append("privacy-gate.yml ref not rendered")
    for trig in ("pull_request_target:", "issue_comment:", "issues: read", "statuses: write"):
        if trig not in gate: bad.append(f"privacy-gate.yml lacks {trig}")
    if re.search(r"^\s+pull_request:", gate, re.M): bad.append("privacy-gate.yml must not use pull_request")
    ci = read(dest, ".github/workflows/ci.yml")
    if "personal-memory-kit/.github/workflows/data-checks.yml@v1.1.0" not in ci: bad.append("ci.yml ref not rendered")
    if not re.search(r"^  ci:", ci, re.M): bad.append("ci.yml job id is not ci")
    # CODEOWNERS owns the gate paths and nothing else
    lines = [l.split() for l in read(dest, ".github/CODEOWNERS").splitlines() if l.strip() and not l.lstrip().startswith("#")]
    if sorted(l[0] for l in lines) != sorted(GATE_OWNED) or any(l[1:] != [OWNER] for l in lines):
        bad.append(f"CODEOWNERS lines are not exactly the gate paths owned by {OWNER}: {lines}")
    # memory-store.yml
    cfg = store_contract.parse(read(dest, "memory-store.yml"))
    errors, _ = store_contract.validate(cfg)
    bad += [f"memory-store.yml: {e}" for e in errors]
    if cfg.get("merge") != "cautious": bad.append("memory-store.yml merge is not the default cautious")
    if cfg.get("search") != "python3 .kit/memory/framework/tools/search.py query": bad.append("memory-store.yml search differs")
    # .memory-manifest.json
    mm = json.loads(read(dest, ".memory-manifest.json"))
    if mm.get("contract_version") != "3.0.0": bad.append(".memory-manifest.json contract_version is not 3.0.0")
    if mm.get("layout", {}).get("framework_dir") != ".kit/memory/framework": bad.append(".memory-manifest.json framework_dir wrong")
    for k, v in mm.get("entrypoints", {}).items():
        if "framework" in v and ".kit/memory/framework" not in v: bad.append(f".memory-manifest.json entrypoint {k} lacks the .kit/memory path")
    if mm.get("repo") != "": bad.append(".memory-manifest.json repo should render empty by default")
    if "Test Person" in read(dest, ".memory-manifest.json"): bad.append(".memory-manifest.json carries personal data")

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--vcs-ref"); a = ap.parse_args()
    bad = []
    with tempfile.TemporaryDirectory() as t:
        dest = os.path.join(t, "my-memory")
        cmd = ["copier", "copy", "--trust", "--skip-tasks", "--defaults", "--data", "owner_label=Test Person",
               "--data", f"owner_handle={OWNER}"]
        if a.vcs_ref: cmd += ["--vcs-ref", a.vcs_ref]
        if run(cmd + [KIT, dest], t).returncode: return 1
        check_rendered(dest, bad)
        if bad:
            for b in bad: print("FAIL:", b)
            print("starter_check: FAILED"); return 1
        os.makedirs(os.path.join(dest, ".kit"))
        os.symlink(KIT, os.path.join(dest, ".kit", "memory"))
        env = {k: v for k, v in os.environ.items() if k != "MEMORY_ROOT"}
        tools = os.path.join(".kit", "memory", "framework", "tools")
        r = run([sys.executable, os.path.join(tools, "config.py")], dest, env)
        words = r.stdout.split()                              # "root <path> data_dir ..."
        if r.returncode or len(words) < 2 or os.path.realpath(words[1]) != os.path.realpath(dest):
            bad.append("config lookup did not find the rendered repository")
        for tool in ("graphlib.py", "sensitive_policy.py"):
            if run([sys.executable, os.path.join(tools, tool), "check"], dest, env).returncode: bad.append(f"{tool} check failed")
        # manifest: regenerate from the rendered root, then verify (the kit link must not be listed)
        if run([sys.executable, os.path.join(tools, "update_manifest.py")], dest, env).returncode: bad.append("update_manifest failed")
        else:
            manifest = read(dest, "MANIFEST.sha256")
            if ".kit/" in manifest: bad.append("MANIFEST.sha256 lists files under .kit/")
            if "./memory-store.yml" not in manifest: bad.append("MANIFEST.sha256 lacks memory-store.yml")
            for line in manifest.splitlines():
                digest, _, rel = line.partition("  ")
                import hashlib
                with open(os.path.join(dest, rel[2:]), "rb") as f:
                    if hashlib.sha256(f.read()).hexdigest() != digest: bad.append(f"MANIFEST.sha256 mismatch for {rel}")
        # the memory-store contract, with a search probe
        if run([sys.executable, os.path.join(tools, "store_contract.py"), "check", "--root", dest, "--probe", "example"], dest, env).returncode:
            bad.append("store_contract check failed on the rendered store")
        probe = run([sys.executable, os.path.join(tools, "store_contract.py"), "check", "--root", dest, "--probe", "example"], dest, env)
        if "probe: exit code 0" not in probe.stdout: bad.append("the search probe did not report exit code 0")
        # the framework tests, discovered from the rendered root with MEMORY_ROOT set
        env2 = dict(env, MEMORY_ROOT=dest)
        if run([sys.executable, "-m", "unittest", "discover", "-s", os.path.join(".kit", "memory", "framework", "tests")], dest, env2).returncode:
            bad.append("framework tests failed from the rendered root")
        if run([sys.executable, os.path.join(tools, "memeval.py"), "--max-leaks", "0"], dest, env2).returncode:
            bad.append("memeval failed on the rendered store")
    for b in bad: print("FAIL:", b)
    print("starter_check:", "FAILED" if bad else "ok")
    return 1 if bad else 0

if __name__ == "__main__":
    sys.exit(main())
