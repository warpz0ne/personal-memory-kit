"""Tests for tools/update_manifest.py (synthetic only). Run: python3 -m unittest discover -s framework/tests"""
import os, subprocess, sys, tempfile, unittest
FRAMEWORK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, FRAMEWORK)
import tools.update_manifest as um

def git(root, *args):
    subprocess.run(["git", "-C", root, "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args],
                   check=True, capture_output=True)

class Manifest(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory(); self.addCleanup(d.cleanup); self.root = d.name
    def put(self, rel, text="x\n"):
        p = os.path.join(self.root, *rel.split("/")); os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w") as f: f.write(text)

    def test_gitlink_and_kit_paths_are_excluded_in_a_git_checkout(self):
        git(self.root, "init", "-q")
        self.put("data/a.txt"); self.put("memory.config.json", "{}")
        self.put(".kit/memory/inner.txt")                       # untracked file under .kit
        git(self.root, "add", "data/a.txt", "memory.config.json")
        git(self.root, "update-index", "--add", "--cacheinfo", "160000," + "1" * 40 + ",.kit/memory")
        self.assertEqual(um.gitlinks(self.root), [".kit/memory"])
        self.assertEqual(um.tracked_files(self.root), ["data/a.txt", "memory.config.json"])

    def test_github_workflows_are_left_out(self):
        git(self.root, "init", "-q")
        self.put("data/a.txt"); self.put(".github/workflows/ci.yml"); self.put(".github/CODEOWNERS")
        git(self.root, "add", "-A")
        self.assertEqual(um.tracked_files(self.root), ["data/a.txt"])

    def test_standalone_behaviour_without_git(self):
        self.put("data/a.txt"); self.put("b.txt"); self.put(".hidden/c.txt"); self.put(".kit/memory/d.txt")
        self.assertEqual(um.gitlinks(self.root), [])
        self.assertEqual(um.tracked_files(self.root), ["b.txt", "data/a.txt"])

    def test_standalone_git_checkout_lists_tracked_and_new_files(self):
        git(self.root, "init", "-q"); self.put("a.txt"); self.put("b.txt"); git(self.root, "add", "a.txt")
        self.assertEqual(um.tracked_files(self.root), ["a.txt", "b.txt"])

if __name__ == "__main__":
    unittest.main()
