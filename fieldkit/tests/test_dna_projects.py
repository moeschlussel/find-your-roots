"""Synthetic paths only. No biological data, account or network needed."""
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import kit
import strategy

ROOT = Path(__file__).resolve().parents[1]


class DNAPlanningTests(unittest.TestCase):
    def cli(self, *args, ok=True):
        result = subprocess.run([sys.executable, "-B", str(ROOT/"strategy.py"), *args],
                                text=True, capture_output=True)
        self.assertEqual(result.returncode, 0 if ok else 2, result.stderr)
        return result.stdout + result.stderr

    def test_every_paternal_step_matters(self):
        for path in ("daughter-son", "son-daughter-son", "son-daughter"):
            with self.subTest(path=path):
                out = self.cli("dna", "father", "son-son", path, "--community", "jewish-galicia")
                self.assertIn("breaks the Y-DNA path", out)
                self.assertNotIn("https://", out)
        self.assertIn("Both paths fit", self.cli("dna", "father", "son-son", "son"))

    def test_maternal_terminal_son(self):
        self.assertIn("Both paths fit", self.cli("dna", "mother", "daughter-son", "daughter-daughter"))
        out = self.cli("dna", "mother", "daughter-son-daughter", "son")
        self.assertIn("Branch A, step 2 breaks the mtDNA path", out)

    def test_no_referral_on_uncertainty(self):
        out = self.cli("dna", "father", "son-unknown-son", "son", "--community", "jewish")
        self.assertIn("step 2 needs verification", out)
        self.assertNotIn("https://", out)
        self.cli("dna", "father", "son--son", "son", ok=False)
        self.cli("dna", "mother", "example", "son", ok=False)

    def test_opt_in_and_local_only(self):
        with patch("socket.socket", side_effect=AssertionError("network")), \
             patch("builtins.open", side_effect=AssertionError("file access")):
            for community in ("general", "jewish", "jewish-galicia"):
                out = strategy.dna_plan("father", ["son"], ["son", "son"], community)
                self.assertEqual("Jewish Genetic Discovery" in out, community != "general")
                self.assertEqual("Avotaynu" in out, community == "jewish-galicia")
                self.assertIn("cannot identify", out)

    def test_optional_route(self):
        d = strategy.library()
        self.assertEqual(strategy.choose(d, "dna")[0], "genealogy-dna-projects")
        for key, row in d["routes"].items():
            if key != "dna":
                self.assertNotIn("genealogy-dna-projects", row["steps"])
        for query in ("Jewish Genetic Discovery", "Gesher Galicia", "FamilyTreeDNA", "mtDNA", "Avotaynu"):
            self.assertIn("genealogy-dna-projects", strategy.find(d, query))
        ordinary = kit.packet(None, [], "route=jewish", "Start", {"until":kit.now()})
        self.assertNotIn("name: genealogy-dna-projects\n", ordinary)
        self.assertNotIn("https://jewishgeneticdiscovery.org/", ordinary)
        opt_in = kit.packet(None, [], "route=dna", "Start", {"until":kit.now()})
        self.assertIn("name: genealogy-dna-projects\n", opt_in)
        self.assertIn("human review task only", opt_in)

    def test_standalone_guidance(self):
        guide = (ROOT/"README.md").read_text(encoding="utf-8")
        for k in ("jewish", "galicia", "cuth-dna", "dna-projects"):
            body = (ROOT/"skills"/("genealogy-"+k)/"SKILL.md").read_text(encoding="utf-8").split("\n\n",3)[3].strip()
            self.assertIn(body, guide)
            self.assertIn("genealogy-dna-projects" if k != "dna-projects" else "Avotaynu", body)
        self.assertTrue((ROOT/"templates/dna-comparison.md").is_file())
