"""Synthetic checks. No network, logins or family data required."""
import copy
import io
import os
from pathlib import Path
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch
import kit
import pedigree

MOCK=[sys.executable,str(kit.ROOT/"examples/mock.py")]
GED=kit.ROOT/"examples/mill.ged"

class FieldKit(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.case=Path(tmp.name)/"private"
        kit.init(self.case)
        kit.save(self.case/"question.md","Fictional, genealogy-identities. Who married Elin?")
    def rounds(self,limit=4,renew=False,command=MOCK):
        with redirect_stdout(io.StringIO()):
            kit.run(self.case,command,1,limit,1,0,renew)
        return kit.history(self.case)
    def answer(self):
        row=self.rounds(1)[0]
        return {k:v for k,v in row.items() if k not in ("round","task","time")}
    def test_demo_report(self):
        a,b=self.rounds()
        self.assertEqual(b["action"],"stop")
        page=(self.case/"report.html").read_text()
        self.assertIn('href="#r2-S1"',page)
        self.assertIn('id="r2-S1"',page)
        self.assertTrue((self.case/"handoff.md").is_file())
        self.assertEqual(len(self.rounds(renew=True)),2)
    def test_no_raw_inbox(self):
        kit.save(self.case/"inbox"/"secret","VERY_PRIVATE_MARKER")
        msg=kit.packet(self.case,[],"genealogy-jewish","look up a year",{"until":kit.now()})
        self.assertNotIn("VERY_PRIVATE_MARKER",msg)
        self.assertIn("name: genealogy-jewish",msg)
        self.assertNotIn("name: genealogy-galicia",msg)
    def test_no_case_inside_kit(self):
        with self.assertRaises(ValueError): kit.init(kit.ROOT/"invalid")
    def test_template_refused(self):
        kit.save(self.case/"question.md","REPLACE THIS BRIEF")
        with self.assertRaises(ValueError): self.rounds()
    def test_changed_scope(self):
        self.rounds(1)
        kit.save(self.case/"question.md","different question")
        with self.assertRaises(ValueError): self.rounds(renew=True)
    def test_persistent_window(self):
        self.assertEqual(len(self.rounds(1)),1)
        old=kit.read(self.case/"window.json")
        self.assertEqual(len(self.rounds(10)),1)
        self.assertEqual(kit.read(self.case/"window.json"),old)
        self.assertEqual(len(self.rounds(renew=True)),2)
    def test_timeout(self):
        with self.assertRaises(TimeoutError):
            kit.invoke(self.case,"test",[sys.executable,"-c","import time; time.sleep(5)"],kit.now()+0.1)
    def test_stop_and_deadline(self):
        f=self.case/"STOP"
        f.touch()
        self.assertFalse(self.rounds())
        f.unlink()
        with patch("kit.now",return_value=kit.now()+3700): self.assertFalse(self.rounds())
        self.assertEqual(kit.read(self.case/"window.json")["attempts"],0)
    def test_live_stop(self):
        code='from pathlib import Path; import time; Path('+repr(str(self.case/"STOP"))+').touch(); time.sleep(8)'
        with self.assertRaises(TimeoutError): self.rounds(command=[sys.executable,"-c",code])
        self.assertFalse(kit.history(self.case))
    def test_cap(self):
        with self.assertRaises(ValueError): kit.run(self.case,MOCK,25,1,1,0)
    def test_lock(self):
        with kit.lock(self.case):
            with self.assertRaises(FileExistsError):
                with kit.lock(self.case): self.fail()
    def test_repetition(self):
        r=self.rounds(1)[0]
        self.assertEqual(kit.progress([r]*4),3)
        s=copy.deepcopy(r)
        s["next"]=[" "+r["task"].upper()]
        self.assertIsNone(kit.next_task([s],""))
    def test_evidence(self):
        d=self.answer()
        kit.validate(d)
        s=d["searches"][0]
        s["kind"]="index"
        with self.assertRaises(ValueError): kit.validate(d)
        d["claims"][0]["grade"]="possible"
        kit.validate(d)
        d["claims"][0]["sources"]=["S4"]
        with self.assertRaises(ValueError): kit.validate(d)
        d["claims"]=[]
        s.update(result="miss",control="failed")
        with self.assertRaises(ValueError): kit.validate(d)
        s["control"]="untested"
        with self.assertRaises(ValueError): kit.validate(d)
        s["control"]="known-hit"
        kit.validate(d)
        s["result"]="inconclusive"
        s["control"]="failed"
        kit.validate(d)
    def test_invalid_output(self):
        with self.assertRaises(ValueError): self.rounds(command=[sys.executable,"-c","print('{}')"])
        self.assertEqual(kit.read(self.case/"window.json")["attempts"],1)
        self.assertFalse(kit.history(self.case))
    def test_escape(self):
        r=self.rounds(1)[0]
        r["summary"]='<script>x</script>![img](https://example.com)'
        kit.report(self.case,[r],"test")
        self.assertNotIn("<script>",(self.case/"report.html").read_text())
        self.assertNotIn("![img]",(self.case/"handoff.md").read_text())
    def test_pedigree(self):
        p,up,down,labels,counts,detached,flags=pedigree.audit(GED,"@I1@")
        self.assertEqual(counts["@I1@","@I2@"],2)
        self.assertEqual(detached,{"@I4@"})
        self.assertFalse(flags)
        out=self.case/"out.html"
        pedigree.build(GED,"@I1@",out)
        with self.assertRaises(FileExistsError): pedigree.build(GED,"@I1@",out)
    def test_alternate_path(self):
        extra="0 @F3@ FAM\n1 HUSB @I4@\n1 CHIL @I1@\n0 @F4@ FAM\n1 WIFE @I3@\n1 CHIL @I4@\n"
        ged=self.case/"test.ged"
        kit.save(ged,GED.read_text().replace("0 TRLR",extra+"0 TRLR"))
        self.assertEqual(pedigree.audit(ged,"@I1@")[4]["@I1@","@I2@"],1)
    def test_codex_interface_with_offline_stub(self):
        fake=self.case/"codex"
        kit.save(fake,'''#!/usr/bin/env python3
import subprocess,sys
from pathlib import Path
args=sys.argv
assert args[args.index("--sandbox")+1]=="read-only"
assert Path(args[args.index("--output-schema")+1]).exists()
Path(args[args.index("-o")+1]).write_bytes(subprocess.check_output([sys.executable,'''+repr(MOCK[1])+'''],input=sys.stdin.buffer.read()))
''')
        fake.chmod(0o700)
        with patch.dict(os.environ,{"PATH":str(self.case)+os.pathsep+os.environ["PATH"]}):
            self.assertEqual(len(self.rounds(command=["codex"])),2)

if __name__=="__main__": unittest.main()
