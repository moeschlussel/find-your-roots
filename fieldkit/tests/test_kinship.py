from pathlib import Path
import unittest
import kinship

class KinshipTests(unittest.TestCase):
    def setUp(self):
        self.data = kinship.load_edition(Path(__file__).resolve().parents[1]/"examples/family.json")

    def edge(self, parent, child, status="supported"):
        self.data["links"].append(dict(parent=parent, child=child, status=status, source="S1", approved=True))

    def test_direct_both_directions_and_sources(self):
        up = kinship.describe(self.data, "P4", "P3")
        self.assertIn("weakest link possible", up)
        self.assertLess(up.index("S3"), up.index("S1"))
        self.assertLess(up.index("S1"), up.index("S4"))
        self.assertEqual(up.count("→ parent"), 3)
        self.assertEqual(kinship.describe(self.data, "P3", "P4").count("→ child"), 3)
        self.assertIsNone(kinship.trace(self.data, "P4", "P3", True))

    def test_supported_route_beats_tentative_shortcut(self):
        self.edge("P2", "P4", "possible")
        grade, top, up, down = kinship.trace(self.data, "P4", "P2")
        self.assertEqual((grade, top, len(up), len(down)), ("supported", "P2", 2, 0))

    def test_shared_child_does_not_prove_common_ancestry(self):
        self.data["links"] = []
        self.edge("P1", "P4")
        self.edge("P2", "P4")
        self.assertIsNone(kinship.trace(self.data, "P1", "P2"))

    def test_shared_parent_and_unrelated_missing_ids(self):
        self.data["links"] = []
        self.edge("P3", "P1")
        self.edge("P3", "P2", "probable")
        grade, top, up, down = kinship.trace(self.data, "P1", "P2")
        self.assertEqual((grade, top, len(up), len(down)), ("probable", "P3", 1, 1))
        self.assertIsNone(kinship.trace(self.data, "P1", "P4"))
        for target in ("P1", "missing"):
            with self.assertRaises(ValueError):
                kinship.trace(self.data, "P1", target)
