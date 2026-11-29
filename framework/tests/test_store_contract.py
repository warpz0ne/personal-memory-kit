"""Tests for tools/store_contract.py (synthetic fixtures only). Run: python3 -m unittest discover -s framework/tests"""
import contextlib, io, json, os, sys, tempfile, unittest
FRAMEWORK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, FRAMEWORK)
import tools.store_contract as sc

def make(search, merge="cautious", extra=""):
    return ("# example store\n"
            "contract: 1\n"
            f"search: {search}   # a probe command\n"
            "write: pull_request\n"
            "required_checks: [ci, privacy-review]\n"
            f"merge: {merge}\n"
            "gate_paths: [.kit/**, .github/**, memory-store.yml]\n" + extra)

PRINT_HIT = make('python3 -c "print(1)"')

def run(root, *extra):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = sc.main(["check", "--root", root, *extra])
    return code, out.getvalue()

class StoreContract(unittest.TestCase):
    def store(self, text):
        d = tempfile.TemporaryDirectory(); self.addCleanup(d.cleanup)
        with open(os.path.join(d.name, "memory-store.yml"), "w") as f: f.write(text)
        return d.name

    def test_parser_subset(self):
        cfg = sc.parse('a: 1\nb: true\nc: "x # y"\nd: [p, "q, r", 3]  # note\ne:\n')
        self.assertEqual(cfg, {"a": 1, "b": True, "c": "x # y", "d": ["p", "q, r", 3], "e": ""})
    def test_parser_rejects_bad_lines(self):
        for bad in ("  indented: 1", "nocolon", "a: 1\na: 2", "a: [x, y"):
            with self.assertRaises(sc.ParseError): sc.parse(bad)
    def test_good_store_passes(self):
        code, out = run(self.store(PRINT_HIT)); self.assertEqual(code, 0, out)
    def test_missing_file_fails(self):
        with tempfile.TemporaryDirectory() as d: self.assertEqual(run(d)[0], 1)
    def test_each_rule_fails(self):
        for old, new, word in [("contract: 1", "contract: 2", "contract"), ("write: pull_request", "write: push", "write"),
                               ("[ci, privacy-review]", "[ci]", "privacy-review"), ("merge: cautious", "merge: yolo", "merge"),
                               ("memory-store.yml]", "x.yml]", "memory-store.yml"), ("[.kit/**, ", "[", ".kit/**"),
                               ("[.kit/**, .github/**, ", "[", ".github/**")]:
            code, out = run(self.store(PRINT_HIT.replace(old, new)))
            self.assertEqual(code, 1, word); self.assertIn(word, out)
    def test_empty_search_fails(self):
        self.assertEqual(run(self.store(make("")))[0], 1)
    def test_auto_on_green_allowed(self):
        self.assertEqual(run(self.store(make('python3 -c "print(1)"', merge="auto_on_green")))[0], 0)
    def test_minor_seen_warns_only_when_older(self):
        major, minor = sc.kit_contract()
        errors, warnings = sc.validate(sc.parse(PRINT_HIT + f"contract_minor_seen: {minor}\n"))
        self.assertEqual((errors, warnings), ([], []))
        errors, warnings = sc.validate(sc.parse(PRINT_HIT + f"contract_minor_seen: {minor - 1}\n"))
        self.assertEqual(errors, []); self.assertEqual(len(warnings), 1)
    def test_major_mismatch_fails(self):
        errors, _ = sc.validate(sc.parse(PRINT_HIT.replace("contract: 1", "contract: 2")))
        self.assertTrue(errors)
    def test_probe_reports_only_counts(self):
        code, out = run(self.store(make('python3 -c "print(\'secret-text\')"')), "--probe", "example")
        self.assertEqual(code, 0); self.assertIn("exit code 0, 1 lines", out); self.assertNotIn("secret-text", out)
    def test_probe_failure_fails(self):
        code, out = run(self.store(make('python3 -c "import sys; sys.exit(3)"')), "--probe", "q")
        self.assertEqual(code, 1); self.assertIn("exit code 3", out)
    def test_probe_appends_query_without_shell(self):
        text = make('python3 -c "import sys; sys.exit(0 if sys.argv[-1] == \'a;b\' else 4)"')
        self.assertEqual(run(self.store(text), "--probe", "a;b")[0], 0)
    def test_usage_error_is_two(self):
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(sc.main([]), 2); self.assertEqual(sc.main(["bogus"]), 2)

class ContractsFile(unittest.TestCase):
    def test_contracts_json_matches_the_code(self):
        p = os.path.join(sc.KIT_DIR, "contracts.json")
        if not os.path.isfile(p): self.skipTest("framework exported without the kit root")
        with open(p, encoding="utf-8") as f:
            self.assertEqual(str(json.load(f)["memory_store"]), sc.MEMORY_STORE_CONTRACT)

if __name__ == "__main__":
    unittest.main()
