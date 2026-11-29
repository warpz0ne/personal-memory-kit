"""Tests for tools/config.py (synthetic only). Run: python3 -m unittest discover -s framework/tests"""
import json, os, shutil, subprocess, sys, tempfile, unittest
FRAMEWORK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, FRAMEWORK)
import tools.config as config
import tools.graphlib as g

class Config(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory(); self.old = os.environ.get("MEMORY_ROOT")
        os.environ["MEMORY_ROOT"] = self.dir.name
    def tearDown(self):
        if self.old is None: os.environ.pop("MEMORY_ROOT", None)
        else: os.environ["MEMORY_ROOT"] = self.old
        self.dir.cleanup()
    def write(self, obj):
        with open(os.path.join(self.dir.name, config.CONFIG_NAME), "w") as f: json.dump(obj, f)

    def test_defaults_without_a_config_file(self):
        cfg = config.load_config()
        self.assertEqual(cfg["data_dir"], "data"); self.assertEqual(cfg["owner_label"], "the owner")
        self.assertEqual(config.path("facts"), os.path.join(self.dir.name, "data", "FACTS.jsonl"))
        self.assertFalse(config.has_data())
    def test_config_overrides_and_merges_files(self):
        self.write({"data_dir": "elsewhere", "files": {"facts": "store.jsonl"}, "private_tokens_extra": ["X"]})
        cfg = config.load_config()
        self.assertEqual(config.path("facts", cfg), os.path.join(self.dir.name, "elsewhere", "store.jsonl"))
        self.assertEqual(config.rel("nodes", cfg), os.path.join("elsewhere", "graph", "NODES.jsonl"))   # default kept
        self.assertEqual(cfg["private_tokens_extra"], ["X"])
        self.assertEqual(config.DEFAULTS["files"]["facts"], "FACTS.jsonl")                              # defaults untouched
    def test_config_must_be_an_object(self):
        self.write(["not", "an", "object"])
        with self.assertRaises(ValueError): config.load_config()
    def test_empty_data_dir_validates(self):
        """The framework runs on an empty data directory: nothing to check is not an error."""
        self.write({"data_dir": "data"}); os.makedirs(os.path.join(self.dir.name, "data"))
        errs, (nodes, edges, dls, decs) = g.check_all()
        self.assertEqual((errs, nodes, edges, dls, decs), ([], [], [], [], []))
    def test_check_all_reads_the_configured_directory(self):
        self.write({"data_dir": "d", "files": {"nodes": "n.jsonl"}}); os.makedirs(os.path.join(self.dir.name, "d"))
        node = {"id": "per-test-person", "type": "person", "label": "Test Person", "attrs": {}, "tier": 1,
                "provenance": [{"src": "owner:test-session", "date": "2026-01-13"}], "confidence": "owner-statement",
                "last_verified": "2026-01-13", "review_by": "2027-01-13", "status": "active", "grants_authority": False}
        g.dump([node], config.path("nodes"))
        errs, (nodes, *_) = g.check_all()
        self.assertEqual(errs, []); self.assertEqual(len(nodes), 1)
        node["grants_authority"] = True; g.dump([node], config.path("nodes"))
        self.assertTrue(g.check_all()[0])

in_kit_layout = unittest.skipUnless(os.path.basename(config.FRAMEWORK_DIR) == "framework" and os.path.isfile(os.path.join(os.path.dirname(config.FRAMEWORK_DIR), config.CONFIG_NAME)), "framework exported alone: no kit layout")

class RootLookup(unittest.TestCase):
    """Root lookup order: MEMORY_ROOT, then cwd (outside the kit), then the kit's own example data."""
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.t = os.path.realpath(self.tmp.name)
        self.old_root = os.environ.pop("MEMORY_ROOT", None); self.old_cwd = os.getcwd()
        self.data = os.path.join(self.t, "data-repo"); os.makedirs(os.path.join(self.data, "sub", "deeper"))
        with open(os.path.join(self.data, config.CONFIG_NAME), "w") as f: json.dump({"owner_label": "Test Person"}, f)
        self.env = {k: v for k, v in os.environ.items() if k != "MEMORY_ROOT"}
    def tearDown(self):
        os.chdir(self.old_cwd)
        os.environ.pop("MEMORY_ROOT", None)
        if self.old_root is not None: os.environ["MEMORY_ROOT"] = self.old_root
        self.tmp.cleanup()
    def run_config(self, script, cwd):
        out = subprocess.run([sys.executable, script], cwd=cwd, env=self.env, capture_output=True, text=True, check=True)
        return out.stdout.splitlines()[0]
    def test_cwd_at_or_above_finds_the_data_repo(self):
        for sub in ("", "sub", os.path.join("sub", "deeper")):
            os.chdir(os.path.join(self.data, sub)); self.assertEqual(config.root(), self.data)
        self.assertEqual(config.load_config()["owner_label"], "Test Person")
    def test_memory_root_wins_over_cwd(self):
        other = os.path.join(self.t, "other"); os.makedirs(other)
        os.environ["MEMORY_ROOT"] = other; os.chdir(self.data)
        self.assertEqual(config.root(), other)
    @in_kit_layout
    def test_submodule_copy_finds_the_data_repo(self):
        """A copy of the kit at <data repo>/.kit/memory: tools run from the data repo (or inside the copy) use the data repo."""
        kit = os.path.join(self.data, ".kit", "memory")
        shutil.copytree(config.FRAMEWORK_DIR, os.path.join(kit, "framework"), ignore=shutil.ignore_patterns("__pycache__", "tests"))
        shutil.copy(os.path.join(os.path.dirname(config.FRAMEWORK_DIR), config.CONFIG_NAME), kit)   # the kit's own example config
        script = os.path.join(kit, "framework", "tools", "config.py")
        for cwd in (self.data, os.path.join(self.data, "sub"), os.path.join(kit, "framework")):
            self.assertIn(self.data, self.run_config(script, cwd))
    @in_kit_layout
    def test_symlinked_kit(self):
        kit = os.path.join(self.data, ".kit"); os.makedirs(kit)
        os.symlink(os.path.dirname(config.FRAMEWORK_DIR), os.path.join(kit, "memory"))
        self.assertIn(self.data, self.run_config(os.path.join(kit, "memory", "framework", "tools", "config.py"), self.data))
    @in_kit_layout
    def test_standalone_kit_uses_example_data(self):
        kit = os.path.dirname(config.FRAMEWORK_DIR)
        real = os.path.realpath(kit)
        if os.path.basename(real) == "memory" and os.path.basename(os.path.dirname(real)) == ".kit":
            self.skipTest("the kit sits inside a memory store at .kit/memory, so it is not standalone here")
        for cwd in (kit, config.FRAMEWORK_DIR, self.t):
            os.chdir(cwd); self.assertEqual(os.path.realpath(config.root()), os.path.realpath(kit))
        os.chdir(self.t); self.assertEqual(os.path.realpath(config.data_dir()), os.path.realpath(os.path.join(kit, config.load_config()["data_dir"])))

if __name__ == "__main__":
    unittest.main()
