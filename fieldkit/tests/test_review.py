"""Exercise the offline queue with fictional records only."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import kit
import review


class ReviewTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.case = Path(tmp.name) / "case"
        subprocess.run([sys.executable, "-B", str(kit.ROOT / "kit.py"), "demo", str(self.case)],
                       check=True, capture_output=True)
        self.first = self.case / "rounds" / "0001.json"
        self.next = self.case / "rounds" / "0003.json"
        self.uid = next(iter(review.proposals(self.case)))
        self.ledger = self.case / "review" / "decisions.json"

    def cli(self, *args, answer="", ok=True):
        result = subprocess.run([sys.executable, "-B", str(kit.ROOT / "review.py"), str(self.case), *args],
                                input=answer, capture_output=True, text=True)
        self.assertEqual(result.returncode == 0, ok, result.stderr)
        return result.stdout

    def test_scope_and_read_only_listing(self):
        text = self.cli()
        self.assertEqual(text.count("pending"), 2)
        self.assertIn("Book M, act 14", text.split("0001.json")[0])
        self.assertIn("Book B, acts 22", text.split("0001.json")[1])
        self.assertFalse(self.ledger.exists())

    def test_repeat_renumbered_then_new_reading(self):
        self.cli("--decide", self.uid[:12], answer="hold\nFaint line\nDuplicate arrives\n")
        row = kit.read(self.first)
        row["searches"][0]["id"] = "S4"
        row["claims"][0]["sources"] = ["S4"]
        kit.save(self.next, row)
        groups = review.load(self.case)[2]
        self.assertEqual(len(groups), 2)
        self.assertEqual(len(groups[self.uid]["occurrences"]), 2)
        self.assertIn("Faint line", self.cli())
        row["searches"][0]["reading"] = "Iris or Ida"
        kit.save(self.next, row)
        groups = review.load(self.case)[2]
        self.assertEqual(len(groups), 3)
        self.assertEqual(list(groups.values())[-1]["decisions"], [])

    def test_history_and_privacy(self):
        before = self.first.read_bytes()
        for action in ("withdraw", "reopen", "reject"):
            self.cli("--decide", self.uid, answer=action+"\nPrivate marker\nNew source\n")
        self.assertEqual([e["action"] for e in kit.read(self.ledger)], ["withdraw", "reopen", "reject"])
        self.assertEqual(self.first.read_bytes(), before)
        self.assertNotIn("Private marker", kit.packet(self.case, kit.history(self.case), "Q", "T", {"until": kit.now()}))
        self.assertNotIn("Private marker", (self.case / "report.html").read_text())

    def test_bad_inputs_leave_no_decision(self):
        for prefix, reply in [(self.uid[:5], "keep\na\nb\n"), (self.uid, "reject\n\na\n"),
                              (self.uid, "publish\n"), (self.uid, "hold\n")]:
            self.cli("--decide", prefix, answer=reply, ok=False)
            self.assertFalse(self.ledger.exists())
            self.assertFalse((self.case / ".running").exists())

    def test_refuse_symlinks_and_lost_proposals(self):
        self.ledger.symlink_to(self.case / "question.md")
        self.cli(ok=False)
        self.ledger.unlink()
        self.cli("--decide", self.uid, answer="keep\nclear\ncontradiction\n")
        self.first.unlink()
        self.cli(ok=False)
        self.assertTrue(self.ledger.exists())

    def test_no_control_sequences(self):
        row = kit.read(self.first)
        row["searches"][0]["reading"] = "test\x1b[2J\nforged line"
        kit.save(self.next, row)
        text = self.cli()
        self.assertNotIn("\x1b", text)
        self.assertNotIn("\nforged", text)
