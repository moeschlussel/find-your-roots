"""Offline coverage and runner checks. All case input here is fictional."""
import hashlib
from pathlib import Path
import re
import subprocess
import sys
import unittest

import kit
import strategy

ROOT = Path(__file__).resolve().parents[1]


class StrategyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = strategy.library()
        cls.skills = cls.data["skills"]

    def cli(self, *args, code=0):
        p = subprocess.run([sys.executable, "-B", str(ROOT / "strategy.py"), *args],
                           capture_output=True, text=True)
        self.assertEqual(p.returncode, code, p.stderr)
        return p.stdout + p.stderr

    def test_inventory(self):
        self.assertEqual(len(self.skills), 150)
        self.assertEqual(set(self.skills), {p.parent.name for p in (ROOT/"skills").glob("*/SKILL.md")})
        guide = (ROOT/"README.md").read_text(encoding="utf-8")
        for name, s in self.skills.items():
            with self.subTest(name=name):
                self.assertIn(f'id="{name}"', guide)
                self.assertTrue((ROOT/"skills"/name/"agents/openai.yaml").is_file())
                self.assertIn(s["project"], self.data["projects"])
                if "alternate" in s:
                    self.assertIn(s["alternate"], self.skills)
                    self.assertNotEqual(name, s["alternate"])

    def test_pinned_sources(self):
        sources = list(self.skills.values())
        repo = [s for s in sources if s["source"].startswith("https://github.com/")]
        self.assertEqual(len({s["project"] for s in repo}), 17)
        self.assertEqual(len({s["source"] for s in sources if "gist.github.com/" in s["source"]}), 2)
        files = [s for s in repo if s["path"].endswith("SKILL.md")]
        self.assertEqual(len({s["source"] for s in files}), 82)
        self.assertEqual(len({s["project"] for s in files}), 9)
        for s in repo:
            version = self.data["projects"][s["project"]]["version"]
            self.assertRegex(version, r"^[0-9a-f]{40}$")
            self.assertIn("/blob/" + version + "/", s["source"])
        refs = {s["reference"]:s["sha256"] for s in sources if "reference" in s}
        self.assertEqual(len(refs), 81)
        for rel, digest in refs.items():
            p = ROOT / rel
            self.assertTrue((p.parent/"LICENSE").is_file())
            self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(), digest, rel)

    def test_plans(self):
        self.assertEqual(len(self.data["routes"]), 19)
        for key, row in self.data["routes"].items():
            steps = row["steps"]
            self.assertGreater(len(steps), 1)
            self.assertEqual(len(steps), len(set(steps)))
            self.assertFalse(set(steps) - self.skills.keys())
            self.assertEqual(strategy.choose(self.data, key, steps[:2]), steps[2:])
            self.assertEqual(strategy.choose(self.data, key, steps), [])

    def test_load_individually(self):
        base = {"genealogy-run", "genealogy-search", "genealogy-access", "genealogy-proof"}
        for name in self.skills:
            with self.subTest(name=name):
                prompt = kit.packet(None, [], "Fictional case", name, {"until":kit.now()})
                loaded = set(re.findall(r"^name: (genealogy-[a-z0-9-]+)$", prompt, re.M))
                self.assertEqual(loaded, base | {name})
                self.assertNotIn("Third-party text for manual reference", prompt)
                if "reference" in self.skills[name]:
                    ref = ROOT / self.skills[name]["reference"]
                    self.assertNotIn(ref.read_text(encoding="utf-8"), prompt)

    def test_round_progress(self):
        brief = "Fictional case route=parents"
        row = dict(round=1, task=brief, summary="genealogy-kin", searches=[], claims=[],
                   holds=[], next=["route=parents"])
        def loaded(task):
            prompt = kit.packet(None, [row], brief, task, {"until":kit.now()})
            return set(re.findall(r"^name: (genealogy-[a-z0-9-]+)$", prompt, re.M))
        self.assertIn("genealogy-marriage-papers", loaded("route=parents"))
        self.assertNotIn("genealogy-identities", loaded("route=parents"))
        self.assertNotIn("genealogy-kin", loaded("genealogy-kinship"))
        self.assertNotIn("genealogy-marriage-papers", loaded("read more"))
        self.assertIn("genealogy-witness-chain", loaded("genealogy-witness-chain"))

    def test_selection(self):
        select = lambda q: strategy.selection(self.data, q, q, set())[0]
        self.assertEqual(select("route=parents"), ["genealogy-identities"])
        self.assertEqual(select("My family search stalled"), ["genealogy-breakthroughs"])
        self.assertEqual(select("route=stalled"), ["genealogy-breakthroughs"])
        self.assertEqual(select("https://example.org/?route=example"), [])
        self.assertEqual(select("route=parents genealogy-siblings"), ["genealogy-siblings"])
        with self.assertRaises(ValueError):
            select("route=unknown")

    def test_skip_tried_cli(self):
        steps = self.data["routes"]["parents"]["steps"]
        out = self.cli("plan", "parents", "--tried", *steps[:2])
        self.assertTrue(out.splitlines()[1].startswith("genealogy-siblings "))
        self.assertNotIn(steps[0], out)
        self.assertIn("All steps", self.cli("plan", "parents", "--tried", *steps))
        self.cli("plan", "parents", "--tried", "unknown", code=2)

    def test_lookup(self):
        self.assertIn("genealogy-galicia", self.cli("find", "Galicia"))
        self.assertIn("genealogy-cuth-ashkenazi", self.cli("find", "--deep", "JRI", "Poland"))
        self.assertEqual(strategy.normalize("Łódź שלום"), "łodz שלום")
        self.assertIn("No local upstream", self.cli("show", "genealogy-brody", "--original"))
        self.assertIn("manual reference", self.cli("show", "genealogy-cuth-italy", "--original"))
        self.cli("show", "../other", code=2)

    def test_disputed_case_and_companion_methods(self):
        steps = self.data["routes"]["disputed"]["steps"]
        self.assertEqual(steps[0], "genealogy-genesearch")
        brief = "Fictional event route=disputed"
        prompt = kit.packet(None, [], brief, brief, {"until":kit.now()})
        self.assertIn("name: genealogy-genesearch\n", prompt)
        self.assertNotIn("name: recherche-genealogique\n", prompt)
        self.assertIn("B−", prompt)
        for route, name in (("story", "paper-film"), ("archive", "estate-branches"),
                            ("review", "genesearch"), ("household", "host-household")):
            self.assertIn("genealogy-" + name, self.data["routes"][route]["steps"])
        self.assertTrue((ROOT / "templates/claim-comparison.md").is_file())
        self.assertEqual(len([s for s in self.skills.values() if s["project"] == "genesearch"]), 4)
