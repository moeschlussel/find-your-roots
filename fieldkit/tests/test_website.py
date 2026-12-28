import json
import tempfile
import unittest
from pathlib import Path
import website
import kit

class SiteTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder=Path(temp.name)
        self.file=self.folder/"family.json"
        self.out=self.folder/"family.html"
        self.d=json.loads((website.ROOT/"examples/family.json").read_text(encoding="utf-8"))

    def build(self):
        self.file.write_text(json.dumps(self.d),encoding="utf-8")
        website.build(self.file,self.out)
        return self.out.read_text(encoding="utf-8")

    def test_sample(self):
        self.assertEqual(self.build(),(website.ROOT/"examples/family.html").read_text(encoding="utf-8"))
        with self.assertRaises(FileExistsError): self.build()

    def test_one_page_example(self):
        s=(website.ROOT/"README.md").read_text(encoding="utf-8")
        self.d=json.loads(s.split("```json",1)[1].split("```",1)[0])
        self.build()

    def test_no_unapproved(self):
        for row in ("people","links","sources"):
            self.d[row][0]["approved"]=False
            with self.assertRaises(ValueError): self.build()
            self.d[row][0]["approved"]=True
        self.d["people"][1]["deceased"]=False
        with self.assertRaises(ValueError): self.build()

    def test_private_fields(self):
        self.d["people"][0]["internalNote"]="HIDDEN"
        with self.assertRaises(ValueError): self.build()

    def test_escape_and_exclude(self):
        (self.folder/"adjacent.txt").write_text("WITHHELD_CANARY")
        self.d["title"]="</script><script>bad()</script>"
        output=self.build()
        self.assertNotIn("WITHHELD_CANARY",output)
        self.assertNotIn(self.d["title"],output)

    def test_inconsistent_tree(self):
        self.d["links"].append(dict(self.d["links"][0],parent="P1",child="P3"))
        with self.assertRaises(ValueError): self.build()
        self.d["links"].pop()
        self.d["people"].append(self.d["people"][0])
        with self.assertRaises(ValueError): self.build()

    def test_missing_record(self):
        self.d["people"][0]["events"][0]["source"]="S77"
        with self.assertRaises(ValueError): self.build()

    def test_image_boundary(self):
        self.d["sources"][0].update(image="../other.jpg",alt="sample")
        with self.assertRaises(ValueError): self.build()
        self.d["sources"][0]["image"]="other.jpg"
        (self.folder/"other.jpg").write_text("not a photo")
        with self.assertRaises(ValueError): self.build()

    def test_manual_lookup(self):
        case=self.folder/"case"
        kit.init(case)
        blocked=dict(id="S1",origin="Mill papers",locator="Book 4",query="Mill",coverage="Catalog only",
                     reading="Login needed",result="blocked",kind="unavailable",control="untested",test="No test possible")
        row=dict(searches=[blocked],summary="Access held",next=[],action="stop",claims=[],holds=["Check the owner, page 4"])
        kit.validate(row)
        kit.report(case,[dict(row,round=1,time="Today",task="Which mill?")],"stop")
        note=(case/"lookups.txt").read_text(encoding="utf-8")
        for item in ["Book 4","Login needed","Check the owner, page 4"]:
            self.assertIn(item,note)

if __name__=="__main__": unittest.main()
