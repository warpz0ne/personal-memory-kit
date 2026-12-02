"""tools/memory.py: the thin `memory search` wrapper. Delegation only; the engine is tested in test_search.py."""
import contextlib, io, json, os, shutil, sys, tempfile, unittest
FRAMEWORK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, FRAMEWORK)
import tools.memory as memory
import tools.search as search

EXAMPLE = os.path.join(FRAMEWORK, "templates", "eval", "FACTS.example.jsonl")


class Wrapper(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.mkdtemp(); self.addCleanup(shutil.rmtree, self.t, True)
        os.makedirs(os.path.join(self.t, "data"))
        shutil.copy(EXAMPLE, os.path.join(self.t, "data", "FACTS.jsonl"))
        with open(os.path.join(self.t, "memory.config.json"), "w") as f: json.dump({"data_dir": "data"}, f)
        env = os.environ.get("MEMORY_ROOT"); os.environ["MEMORY_ROOT"] = self.t
        def restore():
            if env is None: os.environ.pop("MEMORY_ROOT", None)
            else: os.environ["MEMORY_ROOT"] = env
        self.addCleanup(restore)

    def run_main(self, fn, argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err): rc = fn(argv)
        return rc, out.getvalue()

    def test_search_matches_search_query(self):
        a = self.run_main(memory.main, ["memory.py", "search", "aisle seat", "--json", "--limit", "3"])
        b = self.run_main(search.main, ["search.py", "query", "aisle seat", "--json", "--limit", "3"])
        self.assertEqual(a[0], 0); self.assertEqual(a, b); self.assertTrue(json.loads(a[1]))

    def test_as_of_is_applied(self):
        q = "Corp Labs analyst engineer"
        def ids(d): return [h["id"] for h in json.loads(self.run_main(memory.main, ["m", "search", q, "--as-of", d, "--json"])[1])]
        old, new = ids("2020-05-01"), ids("2026-11-27")
        self.assertEqual(len(old), 1); self.assertEqual(len(new), 1); self.assertNotEqual(old, new)
        self.assertEqual(ids("2010-01-01"), [])

    def test_bad_value_exits_2(self):
        self.assertEqual(self.run_main(memory.main, ["m", "search", "seat", "--as-of", "bad"])[0], 2)

    def test_fail_closed_on_bad_arguments(self):
        called = []
        real = search.open_index; search.open_index = lambda *a, **k: called.append(1)
        self.addCleanup(setattr, search, "open_index", real)
        for argv in (["m"], ["m", "bogus"], ["m", "search"], ["m", "search", "x", "--nope"],
                     ["m", "search", "x", "--max-tier", "9"], ["m", "search", "x", "--limit", "z"]):
            self.assertEqual(self.run_main(memory.main, argv)[0], 2, argv)
        self.assertEqual(called, [], "no search starts on a bad argument")

    def test_build_and_status(self):
        rc, out = self.run_main(memory.main, ["m", "build"]); self.assertEqual(rc, 0); self.assertIn("indexed", out)
        rc, out = self.run_main(memory.main, ["m", "status"]); self.assertEqual(rc, 0); self.assertIn("current", out)


if __name__ == "__main__":
    unittest.main()
