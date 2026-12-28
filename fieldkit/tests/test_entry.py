"""Portable entry points and offline suggestions, using fictional questions."""
import re
import subprocess
import sys
import unittest
import build_picker
import kit
import strategy


class EntryTests(unittest.TestCase):
    def setUp(self):
        self.data = strategy.library()

    def test_reachability(self):
        known = set()
        for key, row in self.data["routes"].items():
            self.assertEqual(strategy.suggest(self.data, row["question"])[0][0], key)
            options = row["steps"] + row["specialists"]
            self.assertEqual(len(options), len(set(options)))
            known.update(options)
        self.assertEqual(known, self.data["skills"].keys())

    def test_routes_are_suggestions(self):
        def suggest(question):
            return [r for r, _ in strategy.suggest(self.data, question)]
        self.assertEqual(suggest("Who were her parents in Galicia?"), ["parents", "jewish", "poland"])
        self.assertEqual(suggest("Please avoid DNA. Find a missing record"), ["missing"])
        self.assertEqual(suggest("https://example.org/france/document"), [])
        self.assertEqual(suggest("grandfatherly"), [])

    def test_running_and_switching(self):
        question = "Who were her parents in Galicia?"
        row = dict(round=1, task=question, summary="genealogy-dna-projects", searches=[], claims=[], holds=[], next=[])
        def loaded(task,rows):
            msg = kit.packet(None, rows, question, task, {"until":kit.now()})
            return set(re.findall(r"^name: (genealogy-[a-z0-9-]+)$", msg, re.M))
        self.assertIn("genealogy-identities", loaded(question, []))
        self.assertIn("genealogy-marriage-papers", loaded("route=parents", [row]))
        self.assertIn("genealogy-jewish", loaded("route=jewish", [row]))
        self.assertNotIn("genealogy-dna-projects", loaded("route=jewish", [row]))
        self.assertNotIn("genealogy-identities", loaded("genealogy-witness-chain", []))
        self.assertIn("genealogy-witness-chain", loaded("genealogy-witness-chain", []))

    def test_cli(self):
        def run(*args):
            return subprocess.check_output([sys.executable, "-B", str(kit.ROOT / "strategy.py"), *args],
                                           cwd=kit.ROOT.parent, text=True)
        self.assertIn("genealogy-dna-projects", run("suggest", "Could DNA help?"))
        self.assertIn("No clear match", run("suggest", "unspecified"))
        self.assertIn("genealogy-cuth-italy", run("plan", "origin", "--more"))
        self.assertNotIn("genealogy-cuth-italy", run("plan", "origin", "--more", "--tried", "genealogy-cuth-italy"))

    def test_picker_is_current(self):
        text = (kit.ROOT / "Start Here.html").read_text(encoding="utf-8")
        self.assertEqual(build_picker.render(), text)
        self.assertNotIn("/*CATALOG*/null",text)
        self.assertIn("default-src 'none'",text)
        self.assertNotIn("<script src=", text)
        self.assertIn("navigator.clipboard.writeText", text)
        self.assertIn("AGENTS.md", (kit.ROOT/"CLAUDE.md").read_text())
