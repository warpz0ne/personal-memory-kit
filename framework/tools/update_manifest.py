"""Regenerate the checksum manifest (MANIFEST.sha256) for the whole repository.

Run from the repository root:
    python3 framework/tools/update_manifest.py
    sha256sum -c MANIFEST.sha256

Tracked set: every file version control knows about or would add (tracked files plus new files that are
not ignored), framework and data alike, except the manifest itself. Nothing needs editing here when a
file is added. Gitlinks (submodule entries such as .kit/memory) and anything under .kit/ are left out: a pinned
kit is verified by its commit, not by this file. Anything under .github/ is left out too: workflow files are gate
files that only change with the owner's code-owner approval, and leaving them out lets an automated action-version
bump (Dependabot) pass the manifest check without a hand-regenerated manifest. Outside a version-controlled checkout, every file under the root is used instead
(hidden directories and __pycache__ skipped). The root and the manifest name come from tools/config.py.
"""
import hashlib, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import tools.config as config

def sha256_file(path):
    """Hex sha256 of a file's bytes, read in chunks."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()

GITLINK_MODE = 14 << 12          # git's octal mode 16 followed by four zeros: a submodule entry

def gitlinks(root):
    """Root-relative paths of submodule entries (git gitlink mode); empty outside a git checkout."""
    try:
        out = subprocess.run(["git", "-C", root, "ls-files", "-s", "-z"], capture_output=True, check=True).stdout.decode("utf-8")
    except (OSError, subprocess.CalledProcessError):
        return []
    links = []
    for rec in out.split("\0"):
        info, _, rel = rec.partition("\t")
        if rel and int(info.split()[0], 8) == GITLINK_MODE: links.append(rel)
    return links

def _skipped(rel, links):
    return (rel in (".kit", ".github") or rel.startswith((".kit/", ".github/")) or any(rel == g or rel.startswith(g + "/") for g in links))

def tracked_files(root):
    """Root-relative paths (forward slashes), sorted."""
    try:
        out = subprocess.run(["git", "-C", root, "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
                             capture_output=True, check=True).stdout.decode("utf-8")
        files = [f for f in out.split("\0") if f]
    except (OSError, subprocess.CalledProcessError):
        files = []
        for d, dirs, names in os.walk(root):
            dirs[:] = [x for x in dirs if not x.startswith(".") and x != "__pycache__"]
            files += [os.path.relpath(os.path.join(d, n), root).replace(os.sep, "/") for n in names]
    links = gitlinks(root)
    return sorted(f for f in files if not _skipped(f, links) and os.path.isfile(os.path.join(root, f)))

def main():
    """CLI entry point: write one "<sha256>  ./<path>" line per tracked file to the manifest at the repository root."""
    root = config.root()
    manifest = config.load_config()["manifest"]
    lines = [f"{sha256_file(os.path.join(root, rel))}  ./{rel}" for rel in tracked_files(root) if rel != manifest]
    with open(os.path.join(root, manifest), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"Wrote {len(lines)} entries to {manifest}")

if __name__ == "__main__":
    main()
