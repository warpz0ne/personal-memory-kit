"""The release version must be the same everywhere it is written (synthetic checks on this repository's own files).
Run: python3 -m unittest discover -s framework/tests

The newest CHANGELOG heading is the one source. The kit_ref default of store-contract.yml, the copier kit_ref default,
and every pin of this kit's tag in the README, the workflows and the contract text must equal it. The kit-built
store's CI must probe the search command, and the starter's ci job must be named literally ci.
"""
import os, re, unittest
KIT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TAG = r"v\d+\.\d+\.\d+"

def read(rel):
    with open(os.path.join(KIT, rel), encoding="utf-8") as f: return f.read()

def newest_version():
    m = re.search(rf"^## ({TAG})\s*$", read("CHANGELOG.md"), re.M)
    assert m, "CHANGELOG.md has no '## vX.Y.Z' heading"
    return m.group(1)

@unittest.skipUnless(os.path.isfile(os.path.join(KIT, "copier.yml")) and os.path.isfile(os.path.join(KIT, "CHANGELOG.md")),
                     "framework exported without the kit root")
class ReleaseConsistency(unittest.TestCase):
    def test_kit_ref_default_is_newest_changelog_version(self):
        m = re.search(r'kit_ref:.*?default:\s*"?(' + TAG + r')"?', read(".github/workflows/store-contract.yml"), re.S)
        self.assertIsNotNone(m, "store-contract.yml has no kit_ref default of the form vX.Y.Z")
        self.assertEqual(m.group(1), newest_version())

    def test_copier_default_is_newest_changelog_version(self):
        m = re.search(r"^kit_ref:\n(?:  .*\n)*?  default:\s*(" + TAG + r")\s*$", read("copier.yml"), re.M)
        self.assertIsNotNone(m, "copier.yml has no kit_ref default of the form vX.Y.Z")
        self.assertEqual(m.group(1), newest_version())

    def test_readme_pins_are_newest_changelog_version(self):
        pins = re.findall(rf"--vcs-ref ({TAG})", read("README.md"))
        self.assertTrue(pins, "README.md pins no release tag with --vcs-ref")
        self.assertEqual(set(pins), {newest_version()})

    def test_every_pin_of_this_kit_is_newest_changelog_version(self):
        files = ["README.md", "copier.yml", "framework/MEMORY_STORE_CONTRACT.md", ".github/workflows/data-checks.yml",
                 ".github/workflows/privacy-gate.yml", ".github/workflows/store-contract.yml"]
        for rel in files:
            for pin in re.findall(rf"personal-memory-kit/\.github/workflows/[\w.-]+@({TAG})|--vcs-ref ({TAG})", read(rel)):
                self.assertEqual(next(p for p in pin if p), newest_version(), rel)

    def test_changelog_names_the_release_in_its_migration_note(self):
        top = read("CHANGELOG.md").split("\n## ")[1]          # the newest section only
        if "Migration notes" in top:
            self.assertIn(f"`{newest_version()}`", top)

    def test_data_checks_probes_the_search_command(self):
        run = re.search(r"run: (python3 \.kit/memory/framework/tools/store_contract\.py check .*)", read(".github/workflows/data-checks.yml"))
        self.assertIsNotNone(run, "data-checks.yml does not run the memory-store contract check")
        self.assertIn("--probe example", run.group(1))

    def test_starter_ci_has_a_job_named_ci_after_data_checks(self):
        ci = read("starter/.github/workflows/ci.yml.jinja")
        self.assertRegex(ci, r"(?m)^  ci:\n(?:    .*\n|\s*#.*\n)*?    name: ci$")
        self.assertRegex(ci, r"(?m)^    needs: data-checks$")
        self.assertRegex(ci, r'(?m)^    if: (\$\{\{ always\(\) \}\}|\{\{ "\$\{\{ always\(\) \}\}" \}\})$')

    def test_no_link_to_a_moving_branch_for_the_harness_doc(self):
        self.assertNotRegex(read("framework/HARNESS_CONTRACT.md"), r"agent-harness/blob/(main|master)/")

if __name__ == "__main__":
    unittest.main()
