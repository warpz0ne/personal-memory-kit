#!/usr/bin/env python3
"""Render the starter with copier (tasks skipped) into a temp dir and run the kit's tools against it (stdlib only).

  python3 scripts/starter_check.py [--vcs-ref REF]

Needs `copier` on PATH. Checks the files the starter must produce, then links this checkout in as .kit/memory
(what the submodule would be) and runs the tools from the rendered repository root: the config lookup must find
the rendered repository, and the data checks must pass on the empty skeleton.
"""
import argparse, json, os, subprocess, sys, tempfile

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MUST_EXIST = ["memory.config.json", "AGENTS.md", "CLAUDE.md", ".gitignore", ".gemini/settings.json", "README.md",
              ".github/dependabot.yml", ".github/workflows/privacy-gate.yml", ".copier-answers.yml",
              "data/OWNER.md", "data/PROCESSES.md", "data/PROFILE.md", "data/FACTS.jsonl", "data/SENSITIVE_POLICY.json"]

def run(cmd, cwd, env=None):
    r = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True)
    print("$", " ".join(cmd), "->", r.returncode)
    if r.returncode: print(r.stdout, r.stderr, sep="\n")
    return r

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--vcs-ref"); a = ap.parse_args()
    bad = []
    with tempfile.TemporaryDirectory() as t:
        dest = os.path.join(t, "my-memory")
        cmd = ["copier", "copy", "--trust", "--skip-tasks", "--defaults", "--data", "owner_label=Test Person"]
        if a.vcs_ref: cmd += ["--vcs-ref", a.vcs_ref]
        if run(cmd + [KIT, dest], t).returncode: return 1
        bad += [f"missing {p}" for p in MUST_EXIST if not os.path.isfile(os.path.join(dest, p))]
        if os.path.getsize(os.path.join(dest, "data", "FACTS.jsonl")): bad.append("data/FACTS.jsonl is not empty")
        with open(os.path.join(dest, "memory.config.json"), encoding="utf-8") as f:
            if json.load(f).get("owner_label") != "Test Person": bad.append("owner_label not rendered")
        with open(os.path.join(dest, ".github", "workflows", "privacy-gate.yml"), encoding="utf-8") as f:
            if "personal-memory-kit/.github/workflows/privacy-gate.yml@v1.0.0" not in f.read(): bad.append("privacy-gate.yml ref not rendered")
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
    for b in bad: print("FAIL:", b)
    print("starter_check:", "FAILED" if bad else "ok")
    return 1 if bad else 0

if __name__ == "__main__":
    sys.exit(main())
