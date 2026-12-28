"""Run with: python3 -m unittest discover -s documentary/studio. Needs Node, npm install and numpy. No voice download."""
import json, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import film
from say import spoken


class Words(unittest.TestCase):
    def test_numbers_sound_like_a_person(self):
        for said, want in {"1923": "nineteen twenty-three", "1905": "nineteen oh five", "1900": "nineteen hundred", "2026": "twenty twenty-six", "2003": "two thousand and three", "163": "one sixty-three", "26": "twenty-six", "June, 1923": "June nineteen twenty-three"}.items():
            self.assertEqual(spoken(said), want)

    def test_unclear_numbers_stop(self):
        for n in ["1,200", "4500", "1066"]:
            with self.assertRaises(SystemExit):
                spoken(n)

    def test_script_parts(self):
        rows = film.read_script(HERE.parent / "sample/film.txt")
        self.assertEqual([r["title"] for r in rows if "title" in r], ["One ferry north", "The mill", "The crossing"])
        self.assertEqual(rows[1]["gap"], 0.8)


class Checks(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.project = Path(self.temp.name) / "case"
        shutil.copytree(HERE.parent / "sample", self.project, ignore=shutil.ignore_patterns("build"))
        self.film = json.loads((self.project / "film.json").read_text(encoding="utf-8"))

    def tearDown(self):
        self.temp.cleanup()

    def check(self):
        (self.project / "film.json").write_text(json.dumps(self.film), encoding="utf-8")
        film.voice(self.project, self.film, True)
        r = subprocess.run(["node", str(HERE / "film.cjs"), str(self.project), "check"], capture_output=True, text=True)
        return r.returncode, r.stdout + r.stderr

    def test_sample_passes(self):
        code, said = self.check()
        self.assertEqual(code, 0, said)

    def test_common_mistakes_are_found(self):
        s = self.film["scenes"]
        del self.film["images"]["quay"]["credit"]
        del s["quay"]["caption"]
        s["arrival"]["highlight"][0]["box"] = [250, 1000, 1060, 72]
        s["household"]["highlight"][0]["box"] = [1500, 572, 900, 86]
        s["ledger"]["place"] = [160, 60, 1600, 900]
        s["crossing"]["places"][0]["where"] = [20, 39]
        s["tree"]["people"]["mira"]["place"] = [520, 230]
        code, said = self.check()
        self.assertEqual(code, 1)
        for want in ['"Mira Pine" is behind the caption', "has no credit", "no caption", "behind the subtitle", "outside the picture", "touches the subtitle", "touches the caption", "cut off"]:
            self.assertIn(want, said)

    def test_bad_time_is_explained(self):
        self.film["scenes"]["arrival"]["highlight"][0]["at"] = "5"
        code, said = self.check()
        self.assertEqual(code, 1)
        self.assertIn("asks for line 5", said)


if __name__ == "__main__":
    unittest.main()
