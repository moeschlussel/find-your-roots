import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from recall import select


class RecallTests(unittest.TestCase):
    def setUp(self):
        self.row = dict(round=1, searches=[dict(id=str(n), reading="entry " + str(n),
                        locator="book A, page " + str(n)) for n in range(100)],
                        claims=[dict(sources=["2", "5", "other"], challenge="Two families"),
                                dict(sources=["7"], challenge="Other issue")])

    def test_related_and_conflicting(self):
        packet = select(self.row, ["2"])
        self.assertEqual([s["id"] for s in packet["searches"]], ["2", "5"])
        self.assertEqual(packet["claims"][0]["challenge"], "Two families")
        self.assertEqual(packet["missing_sources"], ["other"])
        self.assertEqual(len(packet["claims"]), 1)

    def test_duplicate_and_unknown(self):
        with self.assertRaises(ValueError):
            select(self.row, ["unseen"])
        self.row["searches"].append(dict(id="2"))
        with self.assertRaises(ValueError):
            select(self.row, ["2"])

    def test_short_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "round.json"
            path.write_text(json.dumps(self.row))
            result = subprocess.check_output([sys.executable, str(ROOT/"recall.py"), str(path), "2"])
            self.assertEqual(json.loads(result), select(self.row, ["2"]))
            self.assertLess(len(result), path.stat().st_size / 5)
