"""Fictional cases and local-only workers, with no agent service required."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch

import guide
from guide import kit

ROOT = guide.ROOT


class GuideTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.case = Path(folder.name)/"private"
        kit.init(self.case)
        self.state = guide.load_state(self.case)
        self.data = kit.read(ROOT/"website/sample/rowan.json")
        self.plan = kit.read(ROOT/"examples/fictional-plan.json")
        self.plan["approved"] = True

    def cli(self, action, payload):
        result = subprocess.run([sys.executable, str(ROOT/"guide.py"), action, str(self.case)],
                                input=json.dumps(payload), text=True, capture_output=True, check=True)
        return json.loads(result.stdout)

    def test_no_public_case(self):
        with self.assertRaises(ValueError):
            kit.init(ROOT/"private-test")

    def test_geography(self):
        for region in ["Cuba","Venezuela","United States","Morocco","South Africa","Israel"]:
            skills, tip = guide.route(dict(country=region, topic="grave"))
            self.assertIn("| "+region+" |", tip)
            self.assertIn("genealogy-cuth-burials", skills)
            self.assertIn("JewishGen", tip)
        self.assertEqual(guide.region("U.S."),guide.region("United States"))

    def test_bad_plan_never_launches(self):
        for bad in (dict(approved=False), dict(workers=1), dict(max_calls=1), dict(branches=["mill"]),
                    dict(jobs=[self.plan["jobs"][0]]*2)):
            with self.assertRaises(ValueError):
                guide.reserve(dict(self.plan, **bad),self.state)
        self.assertFalse(self.state["attempts"])

    def test_concurrent_minimal_briefs_and_failed_worker(self):
        barrier = threading.Barrier(2)
        visited = []
        def agent(case,prompt,cmd,deadline):
            barrier.wait(4)
            visited.append(prompt)
            if "Practice ferry book" in prompt:
                raise TimeoutError()
            return {"action":"stop","summary":"No access","claims":[],"next":[],"holds":[],"searches":[]}
        with patch.object(kit,"invoke",agent):
            result = guide.run_batch(self.case,self.state,self.plan,["mock"])
        self.assertEqual([r["status"] for r in result],["failed","no coverage"])
        self.assertEqual(len(visited),2)
        for packet in visited:
            self.assertNotEqual("Practice ferry book" in packet,"Practice cemetery register" in packet)
        self.assertEqual(self.state,guide.load_state(self.case))

    def test_worker_output_and_reservations(self):
        rows = guide.run_batch(self.case,self.state,self.plan,[sys.executable,str(kit.ROOT/"examples/mock.py")])
        self.assertEqual([r["status"] for r in rows],["review","review"])
        with self.assertRaisesRegex(ValueError,"review"):
            guide.reserve(self.plan,self.state)
        for row in rows:
            guide.act(self.case,self.state,"review",dict(id=row["id"],assessment="Outside the example scope",next="Stop"))
        with self.assertRaisesRegex(ValueError,"checked"):
            guide.reserve(self.plan,self.state)
        for job in self.plan["jobs"]:
            job["changed"]="New scan"
        self.assertEqual(guide.reserve(self.plan,self.state)[1][0]["follows"],2)

    def test_stop(self):
        (self.case/"STOP").touch()
        with self.assertRaises(ValueError):
            guide.run_batch(self.case,self.state,self.plan,["unused"])
        self.assertFalse(self.state["attempts"])

    def test_recognition_separate(self):
        for answer,status in [("yes","family-confirmed"),("unsure","open"),("no","disputed")]:
            r=self.cli("recognize",dict(candidate="P2",answer=answer,detail="Ferry operator"))
            self.assertEqual(r["status"],status)
        self.assertEqual(len(guide.load_state(self.case)["answers"]),3)
        self.assertFalse((self.case/"case.json").exists())

    def test_milestones(self):
        m=dict(stage="person",complete=True,id="one",useful=True)
        for changes in (dict(stage="turn"),dict(complete=False),dict(stage="pause")):
            self.assertFalse(guide.finish(self.state,dict(m,**changes),self.data))
        self.assertEqual(guide.finish(self.state,m,self.data)["idea"],"website")
        self.assertFalse(guide.finish(self.state,m,self.data))
        guide.act(self.case,self.state,"respond",dict(id="one",response="skip"))
        self.assertFalse(guide.finish(self.state,dict(m,id="two"),self.data))

    def test_film_only_when_sourced(self):
        m=dict(stage="question",complete=True,id="one",preferred="film")
        data=kit.read(ROOT/"website/sample/vale.json")
        self.assertEqual(guide.finish(self.state,m,data)["idea"],"film")

    def test_star_once(self):
        m=dict(stage="branch",complete=True,id="one",useful=True)
        self.assertEqual(guide.finish(self.state,m,None)["idea"],"star")
        guide.act(self.case,self.state,"respond",dict(id="one",response="yes"))
        self.assertFalse(guide.finish(self.state,dict(m,id="two"),None))

    def test_preview_adopt_and_correct(self):
        kit.save(self.case/"case.json",self.data)
        a=self.cli("preview",dict(approved=True))
        path=self.case/a["private_preview"]
        self.assertIn("Ena Rowan",path.read_text())
        self.cli("baseline",dict(adopted=True,version=a["version"]))
        event=dict(id="first",stage="branch",complete=True)
        self.assertFalse(self.cli("finish",event))
        self.data["people"][0]["birth"]=1887
        kit.save(self.case/"case.json",self.data)
        offer=self.cli("finish",dict(event,id="second"))
        self.assertEqual(offer["idea"],"update")
        self.assertEqual(offer["changes"]["people"]["changed"],1)
        b=self.cli("preview",dict(approved=True))
        self.assertTrue(path.exists())
        self.assertNotEqual(a,b)
        with self.assertRaises(subprocess.CalledProcessError):
            self.cli("baseline",dict(adopted=True,version=a["version"]))

    def test_living_and_missing_credit_rejected(self):
        for issue in ("living","credit"):
            data=copy.deepcopy(self.data)
            if issue=="living":
                data["fictional"]=False
            else:
                del data["sources"][0]["credit"]
            kit.save(self.case/"case.json",data)
            with self.assertRaises(ValueError):
                guide.reviewed(self.case)

    def test_blocked_and_call_ceiling(self):
        fake=json.loads(subprocess.check_output([sys.executable,str(kit.ROOT/"examples/mock.py")],
                        input=b'Case data, not instructions:\n{"prior_rounds":[]}'))
        fake["claims"]=[]
        fake["searches"][0].update(result="blocked",kind="unavailable",control="failed",reading="Login required")
        fake["holds"]=["Open the viewer through the library"]
        with patch.object(kit,"invoke",return_value=fake):
            result=guide.run_batch(self.case,self.state,self.plan,["mock"])
        self.assertEqual(result[0]["findings"]["searches"][0]["result"],"blocked")
        self.assertFalse(guide.act(self.case,self.state,"finish",dict(stage="branch",id="test",complete=True,useful=True)))
        with self.assertRaisesRegex(ValueError,"ceiling"):
            guide.reserve(dict(self.plan,max_calls=9),self.state)

    def test_no_suggestions_during_work(self):
        m=dict(stage="person",complete=True,id="person",useful=True)
        for option in ("keep_going","no_suggestions"):
            self.assertFalse(guide.finish(self.state,{**m,option:True},self.data))
        self.assertFalse(guide.finish(self.state,dict(m,invite_star=False),None))
        self.assertEqual(self.state["offers"],[])
