"""Check private worksheet handling and specialist routing on fictional cases."""
from pathlib import Path
import tempfile
import unittest

import kit


class FamilyAccountsTests(unittest.TestCase):
    def test_worksheet_is_private_to_each_case(self):
        with tempfile.TemporaryDirectory() as folder:
            first, second = (Path(folder).resolve() / n for n in ("a", "b"))
            kit.init(first)
            worksheet = first / "family-accounts.md"
            blank = (kit.ROOT / "templates" / worksheet.name).read_text(encoding="utf-8")
            self.assertEqual(worksheet.read_text(encoding="utf-8"), blank)
            self.assertIn(blank, (kit.ROOT / "README.md").read_text(encoding="utf-8"))
            worksheet.write_text(blank + "FICTIONAL_PRIVATE_REPLY", encoding="utf-8")
            kit.init(second)
            self.assertEqual((second / worksheet.name).read_text(encoding="utf-8"), blank)
            packet = kit.packet(first, [], "genealogy-branch-interviews", "Start", {"until": kit.now()})
            self.assertNotIn("FICTIONAL_PRIVATE_REPLY", packet)

    def test_interviews_and_chart_review_can_run_separately(self):
        names = ("genealogy-branch-interviews", "genealogy-chart-origins")
        for name in names:
            for brief, task in [(name, "Start"), ("Fictional case", name)]:
                packet = kit.packet(None, [], brief, task, {"until": kit.now()})
                for other in names:
                    self.assertEqual("name: " + other + "\n" in packet, other == name)
