"""Check that the offline guides stay separate from runnable kit instructions."""
import re
import unittest
import kit


class SpecialistTests(unittest.TestCase):
    def setUp(self):
        self.readme = (kit.ROOT / "README.md").read_text(encoding="utf-8")
        self.library = kit.ROOT / "references" / "cuth"

    def test_skill_directory(self):
        files = list((kit.ROOT / "skills").glob("*/SKILL.md"))
        self.assertIn(f"## The {len(files)} research skills", self.readme)
        for path in files:
            name = path.parent.name
            with self.subTest(name=name):
                self.assertIn(f"name: {name}\n", path.read_text(encoding="utf-8"))
                self.assertIn(f'<a id="{name}">', self.readme)
                self.assertIn(f"](#{name}) | `{name}` |", self.readme)
                config = path.parent / "agents" / "openai.yaml"
                self.assertIn(f"Use ${name} ", config.read_text(encoding="utf-8"))

    def test_specialist_routing_and_standalone_text(self):
        default = kit.packet(None, [], "Fictional case", "Start", {"until": kit.now()})
        names = re.findall(r'^\| [^|]+ \| `(genealogy-[a-z-]+)` \|$', default, re.M)
        self.assertGreaterEqual(len(set(names)), 10)
        for name in names:
            with self.subTest(name=name):
                content = (kit.ROOT / "skills" / name / "SKILL.md").read_text(encoding="utf-8")
                self.assertNotIn(content, default)
                self.assertIn(content, kit.packet(None, [], "Fictional case", name, {"until": kit.now()}))
                self.assertIn(content.split("\n\n", 3)[3].strip(), self.readme)

    def test_upstream_snapshot(self):
        links = re.findall(r'ItIsCuthNotCup/genealogy-agent-skills/blob/([a-f0-9]{40})/([^/]+)/SKILL.md', self.readme)
        self.assertEqual(len({rev for rev, _ in links}), 1)
        guides = {p.stem for p in self.library.glob("*.txt")}
        self.assertEqual({name for _, name in links}, guides)
        self.assertEqual(len(guides), 62)
        self.assertIn("Jacob Cuthbertson", (self.library / "NOTICE").read_text(encoding="utf-8"))
        self.assertIn("Apache License", (self.library / "LICENSE").read_text(encoding="utf-8"))
        self.assertFalse(list(self.library.rglob("*.py")))
        self.assertFalse(list(self.library.rglob("SKILL.md")))
        for name in guides:
            self.assertIn(f"({name}.txt)", (self.library / "README.md").read_text(encoding="utf-8"))
        packet = kit.packet(None, [], "Fictional case", "genealogy-gps-research", {"until": kit.now()})
        self.assertNotIn("name: genealogy-gps-research", packet)
