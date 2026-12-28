"""Offline routing and source checks for the additional research methods."""
import re
import unittest

import kit


class ResearchRoutes(unittest.TestCase):
    def test_brief_and_followup_load_only_requested_specialist(self):
        names = ["genealogy-" + suffix for suffix in (
            "inventories", "property-claims", "address-history", "labor",
            "marriage-papers", "testimony", "patronymics",
        )]
        for name in names:
            for brief, task in ((name, "Start"), ("Fictional case", name)):
                with self.subTest(brief=brief, task=task):
                    packet = kit.packet(None, [], brief, task, {"until": kit.now()})
                    selected = re.findall(r"^name: (genealogy-[a-z-]+)$", packet, re.M)
                    self.assertEqual(set(names).intersection(selected), {name})
                    for option in names:
                        self.assertIn(f"| `{option}` |", packet)

    def test_source_directory(self):
        text = (kit.ROOT / "README.md").read_text(encoding="utf-8")
        paths = re.findall(
            r"anihakutin/genealogy-research-skill/blob/([a-f0-9]{40})/"
            r"genealogy-research/([a-zA-Z/-]+\.md)", text)
        self.assertEqual(len({rev for rev, _ in paths}), 1)
        self.assertEqual(len({path for _, path in paths if path.startswith("references/")}), 16)
        self.assertIn("SKILL.md", {path for _, path in paths})
        self.assertNotIn("anihakutin/genealogy-research-skill/blob/HEAD/", text)

    def test_guide_navigation(self):
        text = (kit.ROOT / "README.md").read_text(encoding="utf-8")
        anchors = re.findall(r'<a id="([\w-]+)"', text)
        self.assertEqual(len(anchors), len(set(anchors)))
        self.assertFalse(set(re.findall(r"\]\(#([\w-]+)\)", text)) - set(anchors))
