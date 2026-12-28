"""Offline checks for the fictional film example and related search routes."""
import base64
import re
import unittest
import kit


class StoryFilm(unittest.TestCase):
    def test_study_is_self_contained(self):
        html = (kit.ROOT / "examples/harbor-lights.html").read_text(encoding="utf-8")
        self.assertNotRegex(html, r"https?://|\bfetch\(|XMLHttpRequest")
        self.assertIn("Fictional example", html)
        self.assertIn('width="1080" height="1350"', html)
        track = re.search(r"data:audio/mpeg;base64,([^']+)", html)
        self.assertIsNotNone(track)
        self.assertTrue(base64.b64decode(track.group(1), validate=True).startswith(b"ID3"))

    def test_study_is_reachable(self):
        text = (kit.ROOT / "README.md").read_text(encoding="utf-8")
        style = kit.ROOT / "references/illustrated-timeline.md"
        self.assertIn("(references/illustrated-timeline.md)", text)
        self.assertIn("(examples/harbor-lights.html)", text)
        self.assertIn("(../examples/harbor-lights.html)", style.read_text(encoding="utf-8"))

    def test_routes(self):
        for key in ("yearbooks", "local-books", "story-film"):
            name = "genealogy-" + key
            rules = (kit.ROOT / "skills" / name / "SKILL.md").read_text(encoding="utf-8")
            self.assertIn(rules, kit.packet(None, [], name, "Start", {"until": kit.now()}))
            self.assertNotIn("data:audio", rules)
